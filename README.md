# Telegram Image Collector

## Overview
This repository provides a Telegram bot that collects user-submitted photos, stores metadata in SQLite, saves files to local storage, and includes a web interface for moderation.

## Runtime Requirements
- Python `3.11+`
- SQLite (bundled with Python standard library)
- Dependencies defined in `environment.yml` and `pyproject.toml`

## Environment Setup
This repository supports both Conda and pip-based environments.
In both paths, `pip install -e .` is required to install the local package and CLI entry points (`telegram-image-collector`, `telegram-image-review`, `telegram-image-reset`).

### Conda workflow (recommended)
```bash
conda env create -f environment.yml
conda activate telegram-image-collector
pip install -e .
```

### pip/venv alternative
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Configuration
Create `.env` in the repository root:

```env
BOT_TOKEN=your_telegram_bot_token_here
APP_TIMEZONE=Europe/Madrid
```

- `BOT_TOKEN` is required to run the bot.
- `APP_TIMEZONE` is optional and controls filename timestamp timezone.

## Execution
The application supports three runtime components:
- Telegram bot
- Review web interface
- Emergency reset utility

### Primary CLI
Use the installed command from repository root:

```bash
telegram-image-collector [COMMAND] [OPTIONS]
```

If `COMMAND` is omitted, default behavior is `bot`.

#### Commands

`bot`:
- Runs the Telegram polling bot.
- No command-specific options.

```bash
telegram-image-collector bot
```

`review`:
- Runs the moderation web interface.

```bash
telegram-image-collector review [OPTIONS]
```

Options:
- `--host HOST` (default: `127.0.0.1`)
- `--port PORT` (default: `8000`)
- `--per-page PER_PAGE` (default: `60`)
- `--oldest-first` (default: newest first)
- `--no-backup` (skip automatic DB backup at startup)

`reset`:
- Emergency reset, deletes DB and stored image files.

```bash
telegram-image-collector reset [OPTIONS]
```

Options:
- `--yes` (required to execute deletion)
- `--recreate-db` (recreate empty schema immediately after reset)

### Additional Installed Entry Points
After `pip install -e .`, these commands are also available:

```bash
telegram-image-review --host 127.0.0.1 --port 8000
telegram-image-reset --yes --recreate-db
```

### Script wrappers
These wrappers call the package modules and keep behavior consistent:

```bash
python scripts/build_gallery.py [--host HOST] [--port PORT] [--per-page N] [--oldest-first] [--no-backup]
python scripts/reset_storage.py [--yes] [--recreate-db]
```

### Module fallback (not the primary workflow)
If needed, module execution is still possible:

```bash
PYTHONPATH=src python -m telegram_image_collector [COMMAND] [OPTIONS]
```

## Review Interface (Headless/SSH)
For remote servers:

1. Start review server on remote host:
```bash
telegram-image-collector review --host 127.0.0.1 --port 8000
```

2. Open SSH tunnel from local machine:
```bash
ssh -L 8000:localhost:8000 <user>@<server>
```

3. Open in local browser:
- `http://localhost:8000`

## Data and Storage Behavior
- Image files are saved under `data/images/`.
- Filename format:
  - `<userfullname>_<timestamp>_photo_<file_id>.jpg`
- Bot metadata is stored in:
  - `data/bot_data.sqlite`
- Review interface deletion is DB-only:
  - Removes rows from `images` table
  - Preserves files on disk
- Emergency reset removes both DB and image files.

## Administrative Notes
- The review interface creates a DB backup at startup unless `--no-backup` is provided.
- Backups are written as `data/bot_data.backup_YYYYMMDD_HHMMSS.sqlite`.

## Quick Help Commands
```bash
telegram-image-collector --help
telegram-image-collector review --help
telegram-image-collector reset --help
telegram-image-review --help
telegram-image-reset --help
python scripts/build_gallery.py --help
python scripts/reset_storage.py --help
```
