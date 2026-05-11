"""Command-line interface for Kobo Library Checker."""

import logging
import sys

import click
from dotenv import load_dotenv
from rich.console import Console

from . import __version__
from .annas_archive import search_annas_archive
from .kobo import KoboAuthError, get_wishlist
from .local_wishlist import add as local_add
from .local_wishlist import load as local_load
from .local_wishlist import remove as local_remove
from .models import BookResult
from .output import render_csv, render_json, render_table
from .overdrive import LIBRARIES, search_book

load_dotenv()

console = Console()
logger = logging.getLogger(__name__)


@click.group(invoke_without_command=True)
@click.option("--version", is_flag=True, help="Show version and exit.")
@click.option(
    "--debug",
    is_flag=True,
    help="Enable debug logging.",
)
@click.pass_context
def main(ctx: click.Context, version: bool, debug: bool) -> None:
    """Check Kobo wishlist availability in UK library OverDrive catalogs."""
    if debug:
        logging.basicConfig(level=logging.DEBUG, format="%(name)s: %(message)s")
    else:
        logging.basicConfig(level=logging.WARNING)

    if version:
        click.echo(f"kobo-library-checker {__version__}")
        return

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@main.command()
@click.option(
    "--output",
    "-o",
    type=click.Choice(["table", "csv", "json"]),
    default="table",
    help="Output format.",
)
@click.option(
    "--available-only",
    "-a",
    is_flag=True,
    help="Only show books available in at least one library.",
)
@click.option(
    "--library",
    "-l",
    type=click.Choice(list(LIBRARIES.keys())),
    help="Check only a specific library.",
)
@click.option(
    "--no-annas-archive",
    is_flag=True,
    default=False,
    help="Skip Anna's Archive search.",
)
def check(output: str, available_only: bool, library: str | None, no_annas_archive: bool) -> None:
    """Check your Kobo wishlist against library catalogs."""
    try:
        _run_check(output, available_only, library, annas_archive=not no_annas_archive)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
        sys.exit(130)
    except KoboAuthError as e:
        console.print(f"[red]Error:[/red] {e.message}")
        console.print("\nRun [bold]kobo-library-checker auth-setup[/bold] for setup instructions.")
        sys.exit(1)


def _run_check(output: str, available_only: bool, library: str | None, annas_archive: bool) -> None:
    """Execute the check command logic."""
    console.print("[bold]Fetching Kobo wishlist...[/bold]")
    books = get_wishlist()

    local_books = local_load()
    if local_books:
        console.print(f"Adding [bold]{len(local_books)}[/bold] book(s) from local wishlist.")
        books = books + local_books

    if not books:
        console.print("[yellow]Your wishlist is empty.[/yellow]")
        return

    console.print(f"Found [bold]{len(books)}[/bold] books in wishlist.")
    sources = "libraries" + (" + Anna's Archive" if annas_archive else "")
    console.print(f"[bold]Checking {sources}...[/bold]")

    results: list[BookResult] = []
    with console.status("[bold green]Searching...") as status:
        for i, book in enumerate(books, 1):
            status.update(f"[bold green]Checking {i}/{len(books)}: {book.title[:40]}...")
            library_results = search_book(book, library)
            if annas_archive:
                library_results.append(search_annas_archive(book))
            result = BookResult(book=book, library_results=library_results)
            results.append(result)

    if available_only:
        results = [r for r in results if r.is_available_anywhere()]
        if not results:
            console.print("[yellow]No books are currently available in any library.[/yellow]")
            return

    _output_results(results, output)


def _output_results(results: list[BookResult], output_format: str) -> None:
    """Output results in the specified format."""
    if output_format == "csv":
        click.echo(render_csv(results))
    elif output_format == "json":
        click.echo(render_json(results))
    else:
        render_table(results, console)


@main.command()
def auth_setup() -> None:
    """Show instructions for setting up kobodl authentication."""
    console.print("[bold]Kobo Library Checker - Authentication Setup[/bold]\n")

    console.print("[bold cyan]Step 1: Install and configure kobodl[/bold cyan]")
    console.print("kobodl is used to access your Kobo account and wishlist.\n")
    console.print("If you haven't already, add your Kobo account:")
    console.print("  [green]kobodl user add[/green]\n")
    console.print("Follow the prompts to log in with your Kobo credentials.\n")

    console.print("[bold cyan]Step 2: Verify your setup[/bold cyan]")
    console.print("Test that kobodl can access your account:")
    console.print("  [green]kobodl wishlist list[/green]\n")

    console.print("[bold cyan]Step 3: Run the checker[/bold cyan]")
    console.print("Once kobodl is configured, check your wishlist:")
    console.print("  [green]kobo-library-checker check[/green]\n")

    console.print("[bold cyan]Optional: OverDrive API credentials[/bold cyan]")
    console.print("For enhanced search, you can configure OverDrive API credentials.")
    console.print("Copy .env.example to .env and add your credentials:")
    console.print("  [green]cp .env.example .env[/green]")
    console.print("  [dim]# Edit .env with your credentials[/dim]\n")

    console.print("The tool works without API credentials using web search.\n")


@main.command()
def libraries() -> None:
    """List available library catalogs."""
    console.print("[bold]Available Libraries[/bold]\n")
    for key, subdomain in LIBRARIES.items():
        url = f"https://{subdomain}.overdrive.com"
        console.print(f"  [cyan]{key}[/cyan]: {url}")
    console.print()


@main.group()
def wishlist() -> None:
    """Manage the local wishlist of books not yet on Kobo."""


@wishlist.command("add")
@click.argument("title")
@click.argument("author")
def wishlist_add(title: str, author: str) -> None:
    """Add a book to the local wishlist."""
    book = local_add(title, author)
    console.print(f"Added [cyan]{book.title}[/cyan] by [magenta]{book.author}[/magenta].")


@wishlist.command("list")
def wishlist_list() -> None:
    """List all books in the local wishlist."""
    books = local_load()
    if not books:
        console.print("[yellow]Local wishlist is empty.[/yellow]")
        return
    console.print(f"[bold]Local wishlist[/bold] ({len(books)} books)\n")
    for book in books:
        console.print(f"  [cyan]{book.title}[/cyan] — [magenta]{book.author}[/magenta]")


@wishlist.command("remove")
@click.argument("title")
def wishlist_remove(title: str) -> None:
    """Remove a book from the local wishlist by title."""
    book = local_remove(title)
    if book:
        console.print(f"Removed [cyan]{book.title}[/cyan] by [magenta]{book.author}[/magenta].")
    else:
        console.print(f"[yellow]No book found with title:[/yellow] {title}")


if __name__ == "__main__":
    main()
