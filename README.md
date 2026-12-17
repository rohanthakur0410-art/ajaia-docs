# Quire

A small document editor: create a document, write in it with real formatting, import files you already have, and share it with another person. Built as a single Django service with server-rendered templates and a thin layer of vanilla JavaScript.

**Live app:** https://quire-docs.onrender.com

## What it does

- Create, rename, edit, and reopen documents. Autosave runs as you type, from the first keystroke on a brand-new document; `Ctrl/Cmd + S` forces a save.
- Rename or delete any document you own straight from the dashboard list, through a small menu on the right of each row. Deleting asks for confirmation. Shared documents show no such menu. Inside a document, anyone with edit access can change the title in place; only the owner can delete.
- Rich text: headings, bold, italic, underline, bulleted and numbered lists, quotes, links, clear formatting.
- Import `.txt`, `.md` (`.markdown`) and `.docx` into a new editable document. Formatting the importer understands is kept: Markdown headings, lists, quotes, bold/italic, and Word heading styles, bullet and numbered lists, bold/italic/underline runs.
- Sharing: every document has one owner. The owner grants another account "Can view" or "Can edit", can change that level, and can revoke it. The dashboard separates **Owned by me** from **Shared with me**.
- Persistence: documents, formatting and shares are stored server-side and survive a refresh.

## Stack

| Layer | Choice |
| --- | --- |
| Backend | Django 5.2, server-rendered templates |
| Editor | Quill 2.0 from CDN |
| Database | SQLite by default, Postgres if `DATABASE_URL` is set |
| Frontend JS | ~300 lines of vanilla JS, no build step |
| Serving | Gunicorn + WhiteNoise static files |

## Review accounts

Seeded by `python manage.py seed`. All three use the password `ajaia-demo`.

| Account | Username | Sees |
| --- | --- | --- |
| Rohan Thakur | `rohan` | Owns three documents; has one shared by Priya (can edit) and one by Arjun (can view) |
| Priya Menon | `priya` | Owns one document; has edit access to two of Rohan's |
| Arjun Rao | `arjun` | Owns one document; has view access to one of Rohan's |

The sign-in page lists these accounts on cards that label **Username** and **Password** separately, each with a copy button, and tapping a card fills both fields. To check the sharing split, sign in as `rohan` and switch to `priya` in a second window.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Open http://127.0.0.1:8000 and sign in with one of the accounts above.

`python manage.py seed` is idempotent: it creates missing accounts and documents and leaves existing ones alone.

## Tests

```bash
python manage.py test docs
```

23 tests cover the document lifecycle, sanitising saved HTML, share permissions in both directions, import of Markdown and Word files, rejection of unsupported and empty uploads, sign-in and its labelled review-account cards, row-level rename and delete permissions, the last-edited-by attribution, the three empty states, the CSRF token a non-owner editor needs to save, and that the failure message never reveals whether an account exists.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | dev key | Set in production |
| `DJANGO_DEBUG` | `1` | Set to `0` in production |
| `DATABASE_URL` | unset | Postgres connection string. Unset means SQLite at `db.sqlite3` |
| `SQLITE_PATH` | `db.sqlite3` | SQLite file location |
| `CSRF_TRUSTED_ORIGINS` | unset | Comma-separated extra origins |

Uploads are capped at 5 MB. Allowed extensions are listed in `settings.ALLOWED_UPLOAD_EXTENSIONS` and shown in the import dialog.

## Deployment

`render.yaml` describes the service. The build step installs dependencies and collects static files; the start step migrates, seeds review data, and starts Gunicorn.

## Layout

```
ajaia/          settings, URLs, WSGI entry point
docs/           the app: models, views, forms, importer, sanitiser, tests
  importers.py  .txt/.md/.docx to editor HTML
  sanitize.py   allowlist sanitiser for saved HTML
templates/      server-rendered pages
static/         CSS and the two JavaScript files
```
