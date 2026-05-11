"""Output formatters for displaying results."""

import csv
import io
import json
from typing import Any

from rich.console import Console
from rich.table import Table

from .models import AvailabilityStatus, BookResult, LibraryResult

STATUS_ICONS: dict[AvailabilityStatus, str] = {
    AvailabilityStatus.AVAILABLE: "\u2705",
    AvailabilityStatus.WAITLIST: "\u23f3",
    AvailabilityStatus.NOT_FOUND: "\u274c",
    AvailabilityStatus.ERROR: "\u26a0\ufe0f",
}

STATUS_COLORS: dict[AvailabilityStatus, str] = {
    AvailabilityStatus.AVAILABLE: "green",
    AvailabilityStatus.WAITLIST: "yellow",
    AvailabilityStatus.NOT_FOUND: "red",
    AvailabilityStatus.ERROR: "red",
}


def render_table(results: list[BookResult], console: Console | None = None) -> None:
    """
    Render results as a rich table.

    Args:
        results: List of BookResult objects to display.
        console: Rich Console instance (created if not provided).
    """
    if console is None:
        console = Console()

    if not results:
        console.print("[yellow]No books to display.[/yellow]")
        return

    library_names = _get_library_names(results)

    table = Table(title="Library Availability", show_header=True, header_style="bold")
    table.add_column("Title", style="cyan", no_wrap=False, max_width=40)
    table.add_column("Author", style="magenta", no_wrap=False, max_width=25)

    for lib_name in library_names:
        table.add_column(lib_name.replace("_", " ").title(), justify="center")

    table.add_column("Link", justify="center")

    for result in results:
        row = [result.book.title, result.book.author]

        lib_results = {r.library_name: r for r in result.library_results}
        for lib_name in library_names:
            lib_result = lib_results.get(lib_name)
            cell = _format_status_cell(lib_result) if lib_result else "-"
            row.append(cell)

        # Add link to best available library
        link_cell = _get_best_link(result)
        row.append(link_cell)

        table.add_row(*row)

    console.print(table)
    _print_summary(results, console)


def _get_library_names(results: list[BookResult]) -> list[str]:
    """Extract unique library names from results."""
    names: set[str] = set()
    for result in results:
        for lib_result in result.library_results:
            names.add(lib_result.library_name)
    return sorted(names)


def _format_status_cell(lib_result: LibraryResult) -> str:
    """Format a library result as a table cell."""
    icon = STATUS_ICONS.get(lib_result.status, "?")
    color = STATUS_COLORS.get(lib_result.status, "white")

    if lib_result.status == AvailabilityStatus.AVAILABLE:
        if lib_result.available_copies is not None:
            return f"[{color}]{icon} {lib_result.available_copies} avail[/{color}]"
        return f"[{color}]{icon} Available[/{color}]"

    if lib_result.status == AvailabilityStatus.WAITLIST:
        if lib_result.wait_time:
            return f"[{color}]{icon} {lib_result.wait_time}[/{color}]"
        return f"[{color}]{icon} Waitlist[/{color}]"

    if lib_result.status == AvailabilityStatus.ERROR:
        return f"[{color}]{icon} Error[/{color}]"

    return f"[{color}]{icon}[/{color}]"


def _get_best_link(result: BookResult) -> str:
    """Get a clickable link to the best available library."""
    # Prefer available, then waitlist
    best_result: LibraryResult | None = None

    for lib_result in result.library_results:
        if lib_result.status == AvailabilityStatus.AVAILABLE and lib_result.url:
            best_result = lib_result
            break
        if (
            lib_result.status == AvailabilityStatus.WAITLIST
            and lib_result.url
            and best_result is None
        ):
            best_result = lib_result

    if best_result and best_result.url:
        lib_name = best_result.library_name[:4].title()
        return f"[link={best_result.url}]{lib_name}[/link]"

    return "-"


def _print_summary(results: list[BookResult], console: Console) -> None:
    """Print a summary of results."""
    total = len(results)
    available = sum(1 for r in results if r.is_available_anywhere())
    waitlist = sum(
        1 for r in results if r.is_on_waitlist_anywhere() and not r.is_available_anywhere()
    )
    not_found = total - available - waitlist

    console.print()
    console.print(f"[bold]Summary:[/bold] {total} books checked")
    avail_icon = STATUS_ICONS[AvailabilityStatus.AVAILABLE]
    wait_icon = STATUS_ICONS[AvailabilityStatus.WAITLIST]
    notfound_icon = STATUS_ICONS[AvailabilityStatus.NOT_FOUND]
    console.print(f"  [green]{avail_icon} Available: {available}[/green]")
    console.print(f"  [yellow]{wait_icon} Waitlist only: {waitlist}[/yellow]")
    console.print(f"  [red]{notfound_icon} Not found: {not_found}[/red]")


def render_csv(results: list[BookResult]) -> str:
    """
    Render results as CSV.

    Args:
        results: List of BookResult objects.

    Returns:
        CSV formatted string.
    """
    output = io.StringIO()

    library_names = _get_library_names(results)

    fieldnames = ["title", "author", "isbn"]
    for lib_name in library_names:
        fieldnames.extend(
            [
                f"{lib_name}_status",
                f"{lib_name}_available",
                f"{lib_name}_total",
                f"{lib_name}_url",
            ]
        )

    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for result in results:
        row: dict[str, Any] = {
            "title": result.book.title,
            "author": result.book.author,
            "isbn": result.book.isbn or "",
        }

        lib_results = {r.library_name: r for r in result.library_results}
        for lib_name in library_names:
            lib_result = lib_results.get(lib_name)
            if lib_result:
                row[f"{lib_name}_status"] = lib_result.status.value
                row[f"{lib_name}_available"] = (
                    lib_result.available_copies if lib_result.available_copies is not None else ""
                )
                row[f"{lib_name}_total"] = (
                    lib_result.total_copies if lib_result.total_copies is not None else ""
                )
                row[f"{lib_name}_url"] = lib_result.url or ""
            else:
                row[f"{lib_name}_status"] = ""
                row[f"{lib_name}_available"] = ""
                row[f"{lib_name}_total"] = ""
                row[f"{lib_name}_url"] = ""

        writer.writerow(row)

    return output.getvalue()


def render_json(results: list[BookResult]) -> str:
    """
    Render results as JSON.

    Args:
        results: List of BookResult objects.

    Returns:
        JSON formatted string.
    """
    data: list[dict[str, Any]] = []

    for result in results:
        libraries_list: list[dict[str, Any]] = []

        for lib_result in result.library_results:
            lib_data: dict[str, Any] = {
                "name": lib_result.library_name,
                "status": lib_result.status.value,
                "available_copies": lib_result.available_copies,
                "total_copies": lib_result.total_copies,
                "wait_time": lib_result.wait_time,
                "url": lib_result.url,
            }
            if lib_result.error_message:
                lib_data["error"] = lib_result.error_message
            libraries_list.append(lib_data)

        book_data: dict[str, Any] = {
            "title": result.book.title,
            "author": result.book.author,
            "isbn": result.book.isbn,
            "kobo_id": result.book.kobo_id,
            "libraries": libraries_list,
        }
        data.append(book_data)

    return json.dumps(data, indent=2)
