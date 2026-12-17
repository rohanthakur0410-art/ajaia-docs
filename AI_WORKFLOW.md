# AI workflow note

## Tools used

- **An AI coding agent with filesystem and shell access**, working directly in the repository: writing files, running the Django test suite, starting the development server and exercising the routes over HTTP.
- **The same agent driving a cloud browser** for the parts that live outside the repo: authorising the git push on the GitHub account and configuring the Render web service.
- **No AI code-completion inside an editor.** There was no IDE in the loop; the agent wrote whole files and verified them by running them.

## Where AI genuinely sped things up

- **Scaffolding.** Django project layout, settings, models, migrations and URL wiring in one pass. This is well-trodden code; typing it out would have cost 40 minutes for zero judgement.
- **The importer.** Mapping Markdown and Word styles onto the editor's tag set is fiddly and mechanical. The first version was generated, then I tightened the tag subset by hand to match exactly what Quill emits.
- **The CSS.** A full stylesheet in one pass, then three rounds of visual correction against real screenshots.
- **Test writing.** Generating the case list (permissions in both directions, unsupported uploads, sanitising) was faster than deriving it from scratch. The cases themselves are the ones that would actually break.
- **Deployment mechanics.** Remembering Render's form layout and Render's free-tier constraints is recall, not skill.

## What I changed or rejected

- **Rejected a React or Next.js frontend.** Suggested by default habit; it would have consumed the timebox on tooling the brief does not score. Kept server-rendered templates.
- **Rejected client-side-only saving (localStorage).** The brief requires server persistence and shared access, and localStorage cannot demonstrate either.
- **Rejected `bleach` for sanitising.** It is deprecated and would have added a dependency for 60 lines of `html.parser`. Wrote an allowlist sanitiser instead and covered it with a test that feeds it `<script>` and an `onclick` attribute.
- **Changed the generated debug default.** The first settings file defaulted `DEBUG` to on, which is wrong for a public URL. Flipped it so production is safe by default and local debugging is opt-in.
- **Changed the static-files backend.** The first version used Whitenoise's manifest storage, which made the test suite depend on `collectstatic` having run. Switched to compressed-but-unhashed storage so tests run from a clean checkout.
- **Changed the document list from cards to rows.** The first dashboard used cards; rows scan faster for a document list and look less like a template.
- **Rewrote the copy twice.** First drafts read like generated marketing ("seamlessly manage your documents"). Replaced with plain statements of what the product does, and removed every feature claim the app does not deliver.
- **Cut the AI's suggestion of an "activity feed" and a "recently viewed" strip.** Neither is required, and both would have implied a product that does not exist.

## How correctness and quality were verified

- **Automated tests, run on every change.** 23 Django tests: document create/rename/save/reopen, empty-title rejection, HTML sanitising, share creation and its effect on the recipient's dashboard, view-only users blocked from writing and from re-sharing, outsiders refused with 403, unknown recipients reported, Markdown and Word import, unsupported and empty uploads rejected, sign-in and bad password, the sign-in page's labelled cards and copy controls, last-edited-by attribution, the three empty states, and the CSRF token a non-owner editor needs in order to save. `python manage.py test docs` was the gate before every commit.
- **HTTP-level walkthrough, not just unit tests.** Started the real server and drove it with `curl` and a cookie jar: sign in, create, save HTML, share, reopen, and confirm the saved formatting came back. This caught the difference between "the view returns 200" and "the flow works".
- **Permission checks read from the outside.** Each access rule was confirmed twice: allowed user succeeds, disallowed user gets 403.
- **The written claims were checked against the running app.** Two defects survived the unit tests and were only found by driving the real page: autosave never fired because Quill's callback arguments were read in the wrong order, and the import dialog posted to the wrong URL because its form had no action. Both passed the test suite and both were caught by using the product the way a reviewer would. The lesson recorded here is that a passing suite is not evidence a browser flow works.
- **The deployed instance was used, not just built.** Signed in to the live URL as each seeded account, created and edited a document, imported a file, shared it, and reloaded the page to confirm persistence.
- **Visual check on real pixels.** Screenshots of the dashboard, the editor and the share panel were inspected for spacing, alignment and typography, and the layout was corrected where it looked generic.
