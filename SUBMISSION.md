# Submission

## What this is

Quire, a small document editor built on Django with a Quill rich-text editor. One deployable service.

- **Live app:** https://quire-docs.onrender.com
- **Repository:** https://github.com/rohanthakur0410-art/ajaia-docs
- **Walkthrough video:** [to be added by the candidate]

## Review accounts

Password for all three: `ajaia-demo`

| Username | Name | What to look at |
| --- | --- | --- |
| `rohan` | Rohan Thakur | Owns two documents; also has one shared by Priya (can edit) and one by Arjun (can view) |
| `priya` | Priya Menon | Owns one document; has edit access to Rohan's onboarding doc |
| `arjun` | Arjun Rao | Owns one document; has view access to Rohan's onboarding doc |

Fastest path through the sharing flow: sign in as `rohan`, open "Onboarding email rewrite", click **Share** to see the two people who already have access, change one level, add `arjun` again if you like. Then sign in as `arjun` in a second window and open the document from **Shared with me**.

## Fully working

**1. Document creation and editing**
- Create from the sidebar or the empty state; the new document opens immediately with the title in focus.
- Rename by editing the title in the document; saves on blur or Enter.
- Rich text: headings and subheadings, bold, italic, underline, bulleted list, numbered list, blockquote, link, clear formatting.
- Autosave 1.2 seconds after typing stops, plus `Ctrl/Cmd + S`. The header reports the real state: saved with a timestamp, saving, unsaved, or failed with a retry button.
- Reopen any document from the dashboard; formatting comes back exactly as saved.

**2. File upload / import**
- Import `.txt`, `.md` and `.docx` into a new editable document.
- Markdown keeps headings, lists, quotes, bold, italic, inline code, fenced code blocks.
- Word keeps heading styles, bullet and numbered lists, and bold/italic/underline runs.
- Supported types and the 5 MB limit are stated in the import dialog and in the README.
- Rejected inputs produce a specific message: unsupported type, empty file, oversized file, unreadable Word file.

**3. Sharing**
- Every document has one owner. The owner grants another account **Can view** or **Can edit**, changes the level, and revokes it.
- The dashboard separates **Owned by me** from **Shared with me**, and each shared row names the owner.
- View-only users get a read-only document and no Share control. Server-side checks return 403 for writes and for any share change attempted by a non-owner.
- You cannot share with the owner, share twice, share with yourself, or share with an unknown account; each case gets its own message.

**4. Persistence**
- Documents, formatting and shares are stored server-side. A refresh, a new browser window and a restart of the app all keep them.
- The deployed instance uses Postgres so data survives restarts.

**5. Product and engineering quality**
- 14 automated tests: `python manage.py test docs`.
- Validation and error handling on titles, saves, shares, and uploads, with messages a user can act on.
- Saved HTML passes an allowlist sanitiser, so stored markup is limited to what the editor can produce.
- Setup instructions in the README; this file and the two notes below cover the reasoning.

## Partial or deliberately not built

- **Import fidelity is a stated subset.** Word tables, images, colours and font sizes are dropped. The UI says which types are supported, not that fidelity is complete.
- **No real-time collaboration.** Two people editing the same document will overwrite each other; saves are last-write-wins with no conflict detection.
- **No share links and no anonymous access.** Access is granted to an account, by username or email.
- **No email invitation.** The owner needs the recipient's username or email.
- **No pagination** on the document list.
- **No comments, version history, or PDF export.**

## What I would build next with another 2-4 hours

1. **Conflict detection on save** (compare a version counter and warn rather than overwrite). The current autosave is the weakest part of the editing story.
2. **A share link with a stated expiry**, because it removes the need to know the other person's username.
3. **Attachment support alongside import**, so a document can carry its source file.
4. **Importer hardening**: Word tables and images, and a preview of what will be imported before it becomes a document.
5. **Pagination and search** on the dashboard, plus a "recently edited by" line on shared documents.

## Local setup

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Then open http://127.0.0.1:8000. Set `DJANGO_DEBUG=1` to see debug pages locally; production defaults are safe without it.

Tests: `python manage.py test docs`.

## Notes in this folder

- `README.md`: setup, run, configuration, review accounts.
- `ARCHITECTURE.md`: what was prioritised and why, the decisions behind it, known limits.
- `AI_WORKFLOW.md`: tools used, where AI helped, what was changed or rejected, how correctness was checked.
