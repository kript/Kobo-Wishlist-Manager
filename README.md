# Kobo Library Checker

Check your Kobo wishlist against UK library OverDrive/Libby catalogs and Anna's Archive.

## Features

- Fetches your Kobo wishlist automatically via `kobodl`
- Checks availability in Cambridgeshire and Suffolk library OverDrive catalogs
- Searches [Anna's Archive](https://annas-archive.pk) for free downloads (epub preferred, torrents included)
- Local wishlist file for books not yet on Kobo
- Shows real-time availability status with copy counts and wait times
- Clickable links to borrow or download books directly
- Multiple output formats: rich table, CSV, JSON
- Filter to show only available books or check a specific library

## Installation

```bash
git clone https://github.com/yourusername/kobo-library-checker.git
cd kobo-library-checker
poetry install
```

This installs all dependencies including [kobodl](https://github.com/subdavis/kobo-book-downloader), which is used to access your Kobo wishlist.

## Setup

### 1. Configure kobodl

Set up your Kobo account by running kobodl through poetry:

```bash
poetry run kobodl user add
```

Follow the prompts to log in with your Kobo credentials.

### 2. Verify Setup

Test that kobodl can access your account:

```bash
poetry run kobodl book wishlist
```

## Usage

### Basic Check

Check all wishlist books against all configured libraries and Anna's Archive:

```bash
poetry run kobo-library-checker check
```

### Skip Anna's Archive

Check OverDrive libraries only:

```bash
poetry run kobo-library-checker check --no-annas-archive
```

### Output Formats

```bash
# Rich table (default)
poetry run kobo-library-checker check

# CSV output
poetry run kobo-library-checker check --output csv > wishlist.csv

# JSON output
poetry run kobo-library-checker check --output json > wishlist.json
```

### Filter Results

Show only books currently available:

```bash
poetry run kobo-library-checker check --available-only
```

### Specific Library

Check only a specific library:

```bash
poetry run kobo-library-checker check --library cambridgeshire
poetry run kobo-library-checker check --library suffolk
```

### Common Usage

Show only available books from Suffolk library:

```bash
poetry run kobo-library-checker check --available-only --library suffolk
```

### List Available Libraries

```bash
poetry run kobo-library-checker libraries
```

### Debug Mode

Enable verbose logging:

```bash
poetry run kobo-library-checker --debug check
```

## Available Libraries

| Library        | OverDrive URL                                                            |
| -------------- | ------------------------------------------------------------------------ |
| Cambridgeshire | [cambridgeshire.overdrive.com](https://cambridgeshire.overdrive.com)     |
| Suffolk        | [suffolklibraries.overdrive.com](https://suffolklibraries.overdrive.com) |

## Local Wishlist

For books not yet available on Kobo, maintain a local `local-wishlist.json` file. These books are included automatically in every `check` run alongside your Kobo wishlist.

Copy the example to get started:

```bash
cp local-wishlist.example.json local-wishlist.json
```

### Manage the local wishlist

```bash
# List current books
poetry run kobo-library-checker wishlist list

# Add a book
poetry run kobo-library-checker wishlist add "Book Title" "Author Name"

# Remove a book
poetry run kobo-library-checker wishlist remove "Book Title"
```

The file is gitignored — it stays local to your machine. Set `LOCAL_WISHLIST_FILE` in `.env` to use a different path.

## Anna's Archive

Anna's Archive is searched automatically on every `check` run. It tries multiple mirror domains in order and falls back if one is unreachable:

- `annas-archive.pk`
- `annas-archive.gd`
- `annas-archive.gl`

To add your own mirrors (tried first), set `ANNAS_ARCHIVE_MIRRORS` in your `.env`:

```bash
ANNAS_ARCHIVE_MIRRORS=annas-archive.xyz,annas-archive.foo
```

The **Annas Archive** column in the results links to the book's detail page, which lists all download options including epub and torrent.

## Output Example

```text
┏━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━┓
┃ Title               ┃ Author           ┃ Cambridgeshire ┃  Suffolk   ┃ Annas Archive┃ Link ┃
┡━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━┩
│ Project Hail Mary   │ Andy Weir        │   ✅ 2 avail   │ ⏳ 14 days │      ✅      │ Camb │
│ The Martian         │ Andy Weir        │   ✅ Available │ ✅ 1 avail │      ✅      │ Camb │
│ Artemis             │ Andy Weir        │       ❌       │ ⏳ Waitlist│      ❌      │ Suff │
└─────────────────────┴──────────────────┴────────────────┴────────────┴──────────────┴──────┘

Summary: 3 books checked
  ✅ Available: 2
  ⏳ Waitlist only: 1
  ❌ Not found: 0
```

The **Link** column contains a clickable hyperlink for every source where the book is available or on waitlist.

## Status Icons

| Icon | Meaning               |
| ---- | --------------------- |
| ✅   | Available now         |
| ⏳   | On waitlist           |
| ❌   | Not found             |
| ⚠️   | Error checking        |

## Optional: OverDrive API Credentials

The tool works without API credentials by using OverDrive's public web search. For enhanced search capabilities, you can optionally configure OverDrive API credentials:

1. Copy the example environment file:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` with your credentials:

   ```bash
   OVERDRIVE_CLIENT_ID=your_client_id
   OVERDRIVE_CLIENT_SECRET=your_client_secret
   ```

## Development

### Dev Setup

```bash
git clone https://github.com/yourusername/kobo-library-checker.git
cd kobo-library-checker
poetry install
poetry run pre-commit install
```

### Running Tests

```bash
poetry run pytest
```

### Type Checking

```bash
poetry run mypy kobo_library_checker/
```

### Linting

```bash
poetry run ruff check kobo_library_checker/
poetry run ruff format kobo_library_checker/
```

### Pre-commit Hooks

```bash
poetry run pre-commit run --all-files
```

## License

MIT License
