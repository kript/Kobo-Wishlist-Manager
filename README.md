# Kobo Library Checker

Check your Kobo wishlist availability in UK library OverDrive/Libby catalogs.

## Features

- Fetches your Kobo wishlist automatically via `kobodl`
- Checks availability in Cambridgeshire and Suffolk library OverDrive catalogs
- Shows real-time availability status with copy counts and wait times
- Clickable links to borrow books directly from the library catalog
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

Check all wishlist books against all configured libraries:

```bash
poetry run kobo-library-checker check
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

| Library | OverDrive URL |
|---------|---------------|
| Cambridgeshire | https://cambridgeshire.overdrive.com |
| Suffolk | https://suffolklibraries.overdrive.com |

## Output Example

```
┏━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━┓
┃ Title               ┃ Author           ┃ Cambridgeshire ┃  Suffolk   ┃ Link ┃
┡━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━┩
│ Project Hail Mary   │ Andy Weir        │   ✅ 2 avail   │ ⏳ 14 days │ Camb │
│ The Martian         │ Andy Weir        │   ✅ Available │ ✅ 1 avail │ Camb │
│ Artemis             │ Andy Weir        │       ❌       │ ⏳ Waitlist│ Suff │
└─────────────────────┴──────────────────┴────────────────┴────────────┴──────┘

Summary: 3 books checked
  ✅ Available: 2
  ⏳ Waitlist only: 1
  ❌ Not found: 0
```

The **Link** column contains clickable hyperlinks (in supported terminals) that open the book's page on OverDrive where you can borrow it.

## Status Icons

| Icon | Meaning |
|------|---------|
| ✅ | Available now |
| ⏳ | On waitlist |
| ❌ | Not found in library |
| ⚠️ | Error checking |

## Optional: OverDrive API Credentials

The tool works without API credentials by using OverDrive's public web search. For enhanced search capabilities, you can optionally configure OverDrive API credentials:

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` with your credentials:
   ```
   OVERDRIVE_CLIENT_ID=your_client_id
   OVERDRIVE_CLIENT_SECRET=your_client_secret
   ```

## Development

### Setup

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
