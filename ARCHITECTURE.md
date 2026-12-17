# Architecture note

## The problem I optimised for

The brief is deliberately open: "lightweight collaborative document editor", 4-6 hours, five required capabilities, optional stretch. The trap is spending the budget on editor polish or real-time collaboration and arriving with nothing deployable. I inverted that: every hour had to end with something a reviewer could click.

Priority order, fixed before writing code:

1. A live URL that stays up.
2. All five required capabilities working end to end.
3. Sharing logic that is genuinely correct, not cosmetic.
4. Editor and import quality, in that order.
5. Stretch features: none.

## Shape of the system

One Django service, no separate frontend build, no API layer beyond three small JSON endpoints.

```
Browser
  server-rendered page + Quill (CDN) + ~300 lines of vanilla JS
        |
        |  POST /d/<id>/save      (JSON: sanitised HTML)
        |  POST /d/<id>/rename    (JSON)
        |  POST /d/<id>/share     (form-encoded)
        |  POST /upload/          (multipart)
        v
Django views  ->  models (Document, Share)  ->  SQLite or Postgres
```

Two models carry the whole product:

- `Document`: title, HTML content, owner, timestamps, and the name of the file it was imported from.
- `Share`: (document, user) unique pair with a permission of `view` or `edit`.

Access is answered in one place, `Document.permission_for(user)`, which returns `owner`, `edit`, `view`, or `None`. Every view calls it before doing anything. That single function is why the sharing rules are easy to test and hard to get subtly wrong.

## Decisions and why

**Server-rendered templates, not a SPA.** A React frontend would have spent the budget on build tooling, routing and state, none of which the reviewer scores. Django templates plus Quill give the same user-visible result in a fraction of the code.

**Quill from CDN.** The brief allows any editor library. Quill 2.0 produces clean, predictable HTML (`<h1>`, `<ul><li>`, `<strong>`), which matters because that HTML is what gets stored and re-rendered. A contenteditable built by hand would have produced inconsistent markup and eaten the afternoon.

**HTML in the database, sanitised on the way in.** Storing editor HTML keeps formatting on reopen with no transformation step. Because the browser is not a trust boundary, every save passes through an allowlist sanitiser (`docs/sanitize.py`) that keeps only the tags the toolbar can produce and drops attributes, scripts and `javascript:` links.

**Autosave with an explicit save path.** Quill's `text-change` event debounces to a save 1.2 seconds after typing stops, from the very first keystroke on a new document; `Ctrl/Cmd + S` saves immediately. The save state in the header is honest: "Saved 14:32:07", "Saving…", "Unsaved changes", "Not saved" with a retry. A failed save never pretends to have worked.

**Import produces a new document, not an attachment.** The brief allows either. Importing into a document makes the imported file immediately useful and testable in one step, and it exercises the editor's HTML path. Attachments would have added an upload store, a download route and permission checks around files for a weaker demo.

**Importer is a small deliberate subset.** Markdown: headings, lists, quotes, bold, italic, inline code, fenced code. Word: paragraph styles mapped to headings, bullet and numbered lists, and bold/italic/underline runs. The UI states the supported types and the 5 MB cap. Over-claiming fidelity would have been worse than a stated subset.

**List-level actions belong to the owner.** Rename and delete sit on each dashboard row behind a small menu, and only for documents you own; a shared row shows no menu at all. Rename edits the title in place and saves on Enter or blur; delete opens a confirmation that names the document. The server enforces the rules independently, so the hidden menu is convenience rather than the control: delete is refused to anyone but the owner, and rename is refused to anyone without edit access, which is why a shared editor can also retitle a document from inside it.

**Sharing is owner-granted, view or edit.** No link sharing, no anonymous access, no role hierarchy. Owner can grant, change level and revoke; only the owner can. Shared documents appear in a separate "Shared with me" list with the owner named, which is the visible distinction the brief asks for.

**SQLite by default, Postgres by one environment variable.** SQLite keeps local setup to two commands and needs no service. `DATABASE_URL` switches to Postgres via `dj-database-url`, which is what the deployed instance uses so documents survive a restart.

**Seeded accounts instead of a signup flow.** The brief explicitly allows it. Three accounts, one password, listed on the sign-in page so a reviewer does not have to hunt for credentials.

## What I deliberately did not build

- Real-time collaboration, cursors, presence. Highest cost, and the brief marks it optional.
- Comments and suggestions, version history, PDF export.
- A permissions matrix beyond view/edit, and share links.
- A WYSIWYG paste-anything pipeline: pasted HTML is sanitised, not reconstructed.

Each of these is a day, not an hour, and none is scored as required.

## Known limits

- The importer does not preserve Word tables, images, colours or font sizes.
- Rename and delete are reachable from the dashboard row menu and from the menu in the editor header, both owner-only; the title inside a document is editable by anyone with edit access.
- Autosave is last-write-wins. Two people editing the same document at once will overwrite each other; there is no conflict detection or locking.
- There is no email invitation: the owner must know the recipient's username or email.
- No pagination on the dashboard. Fine for tens of documents, not thousands.
