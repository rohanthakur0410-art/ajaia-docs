import io

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Document, Share


class BaseCase(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="pw-test-123", email="owner@x.test")
        self.editor = User.objects.create_user("editor", password="pw-test-123", email="editor@x.test")
        self.viewer = User.objects.create_user("viewer", password="pw-test-123", email="viewer@x.test")
        self.outsider = User.objects.create_user("outsider", password="pw-test-123", email="o@x.test")
        self.doc = Document.objects.create(
            owner=self.owner, title="Roadmap", content="<p>first</p>"
        )


class DocumentLifecycleTests(BaseCase):
    def test_create_rename_and_reopen_preserves_content(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("document_create"), {"title": "New doc"})
        created = Document.objects.get(title="New doc")
        self.assertRedirects(response, reverse("document_detail", args=[created.id]))

        response = self.client.post(
            reverse("document_rename", args=[created.id]),
            data='{"title": "Renamed"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        created.refresh_from_db()
        self.assertEqual(created.title, "Renamed")

        response = self.client.post(
            reverse("document_save", args=[created.id]),
            data='{"html": "<h1>Plan</h1><p><strong>bold</strong></p>"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)

        page = self.client.get(reverse("document_detail", args=[created.id]))
        self.assertContains(page, "&lt;h1&gt;Plan&lt;/h1&gt;")
        created.refresh_from_db()
        self.assertIn("<h1>Plan</h1>", created.content)

    def test_empty_title_is_rejected(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("document_rename", args=[self.doc.id]),
            data='{"title": "   "}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.title, "Roadmap")

    def test_save_strips_script_and_event_handlers(self):
        self.client.force_login(self.owner)
        self.client.post(
            reverse("document_save", args=[self.doc.id]),
            data='{"html": "<p onclick=\\"steal()\\">ok</p><script>alert(1)</script>"}',
            content_type="application/json",
        )
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.content, "<p>ok</p>")

    def test_login_required(self):
        response = self.client.get(reverse("document_detail", args=[self.doc.id]))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])


class SharingTests(BaseCase):
    def test_owner_shares_and_recipient_sees_it_in_shared_list(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("share_add", args=[self.doc.id]),
            {"identifier": "editor", "permission": "edit"},
        )
        self.assertEqual(response.status_code, 200)
        share = Share.objects.get(document=self.doc, user=self.editor)
        self.assertEqual(share.permission, "edit")

        self.client.force_login(self.editor)
        page = self.client.get(reverse("dashboard") + "?view=shared")
        self.assertContains(page, "Roadmap")
        self.assertContains(page, "Shared by")

        # An editor can write.
        response = self.client.post(
            reverse("document_save", args=[self.doc.id]),
            data='{"html": "<p>edited</p>"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)

    def test_owner_editor_page_offers_document_actions_and_recipients_do_not(self):
        self.client.force_login(self.owner)
        page = self.client.get(reverse("document_detail", args=[self.doc.id]))
        self.assertContains(page, "data-delete-url")
        self.assertContains(page, "Document actions")

        Share.objects.create(document=self.doc, user=self.editor, permission="edit")
        self.client.force_login(self.editor)
        page = self.client.get(reverse("document_detail", args=[self.doc.id]))
        self.assertNotContains(page, "data-delete-url")
        self.assertNotContains(page, "Document actions")

    def test_last_edited_by_records_whoever_saved(self):
        Share.objects.create(document=self.doc, user=self.editor, permission="edit")
        self.client.force_login(self.editor)
        response = self.client.post(
            reverse("document_save", args=[self.doc.id]),
            data='{"html": "<p>edited by a recipient</p>"}',
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["editor_name"], "editor")
        self.doc.refresh_from_db()
        self.assertEqual(self.doc.last_edited_by, self.editor)
        page = self.client.get(reverse("document_detail", args=[self.doc.id]))
        self.assertContains(page, "last-editor")

    def test_empty_states_are_specific(self):
        lonely = User.objects.create_user("lonely", password="pw-test-123")
        self.client.force_login(lonely)
        page = self.client.get(reverse("dashboard"))
        self.assertContains(page, "No documents yet")
        page = self.client.get(reverse("dashboard") + "?view=shared")
        self.assertContains(page, "Nothing shared with you yet")
        page = self.client.get(reverse("dashboard") + "?view=owned")
        self.assertContains(page, "You don't own any documents yet")

    def test_editor_page_carries_a_csrf_token_for_a_non_owner_editor(self):
        # The share form is owner-only, so the page needs its own token or a
        # Can edit recipient posts without one and gets a 403.
        Share.objects.create(document=self.doc, user=self.editor, permission="edit")
        self.client.force_login(self.editor)
        page = self.client.get(reverse("document_detail", args=[self.doc.id]))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'name="csrfmiddlewaretoken"')
        self.assertNotContains(page, 'id="share-drawer"')

    def test_view_only_share_cannot_save_or_share(self):
        Share.objects.create(document=self.doc, user=self.viewer, permission="view")
        self.client.force_login(self.viewer)
        self.assertEqual(
            self.client.get(reverse("document_detail", args=[self.doc.id])).status_code, 200
        )
        save = self.client.post(
            reverse("document_save", args=[self.doc.id]),
            data='{"html": "<p>nope</p>"}',
            content_type="application/json",
        )
        self.assertEqual(save.status_code, 403)
        share = self.client.post(
            reverse("share_add", args=[self.doc.id]),
            {"identifier": "outsider", "permission": "view"},
        )
        self.assertEqual(share.status_code, 403)

    def test_dashboard_offers_row_actions_only_on_owned_documents(self):
        Share.objects.create(document=self.doc, user=self.viewer, permission="edit")
        self.client.force_login(self.owner)
        page = self.client.get(reverse("dashboard"))
        self.assertContains(page, "data-delete-url")
        self.assertContains(page, "data-rename-url")

        # A document shared with someone must not offer them rename or delete.
        self.client.force_login(self.viewer)
        page = self.client.get(reverse("dashboard"))
        self.assertContains(page, "Roadmap")
        self.assertNotContains(page, "data-delete-url")
        self.assertNotContains(page, "data-rename-url")

    def test_only_the_owner_can_delete(self):
        Share.objects.create(document=self.doc, user=self.editor, permission="edit")
        self.client.force_login(self.editor)
        response = self.client.post(reverse("document_delete", args=[self.doc.id]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Document.objects.filter(pk=self.doc.pk).exists())

        self.client.force_login(self.owner)
        response = self.client.post(reverse("document_delete", args=[self.doc.id]))
        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(Document.objects.filter(pk=self.doc.pk).exists())

    def test_outsider_is_refused(self):
        self.client.force_login(self.outsider)
        response = self.client.get(reverse("document_detail", args=[self.doc.id]))
        self.assertEqual(response.status_code, 403)

    def test_cannot_share_with_owner_or_twice(self):
        self.client.force_login(self.owner)
        first = self.client.post(
            reverse("share_add", args=[self.doc.id]),
            {"identifier": "viewer", "permission": "view"},
        )
        self.assertEqual(first.status_code, 200)
        again = self.client.post(
            reverse("share_add", args=[self.doc.id]),
            {"identifier": "viewer", "permission": "edit"},
        )
        self.assertEqual(again.status_code, 400)
        self.assertIn("already has access", again.json()["error"])

        owner = self.client.post(
            reverse("share_add", args=[self.doc.id]),
            {"identifier": "owner", "permission": "view"},
        )
        self.assertEqual(owner.status_code, 400)

    def test_unknown_person_is_reported(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("share_add", args=[self.doc.id]),
            {"identifier": "nobody@nowhere.test", "permission": "view"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("No account matches", response.json()["error"])


class UploadTests(BaseCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def test_markdown_upload_becomes_editable_document(self):
        body = b"# Heading\n\nSome **bold** text.\n\n- one\n- two\n"
        upload = io.BytesIO(body)
        upload.name = "meeting-notes.md"
        response = self.client.post(reverse("upload"), {"file": upload})
        self.assertEqual(response.status_code, 200)
        doc = Document.objects.get(title="Meeting notes")
        self.assertIn("<h1>Heading</h1>", doc.content)
        self.assertIn("<strong>bold</strong>", doc.content)
        self.assertIn("<ul><li>one</li><li>two</li></ul>", doc.content)
        self.assertEqual(doc.imported_from, "meeting-notes.md")

    def test_docx_upload_keeps_headings_and_lists(self):
        from docx import Document as Docx

        buffer = io.BytesIO()
        document = Docx()
        document.add_heading("Quarter plan", level=1)
        document.add_paragraph("Body copy for the plan.")
        document.add_paragraph("First bullet", style="List Bullet")
        document.save(buffer)
        buffer.seek(0)
        buffer.name = "quarter-plan.docx"

        response = self.client.post(reverse("upload"), {"file": buffer})
        self.assertEqual(response.status_code, 200)
        doc = Document.objects.get(title="Quarter plan")
        self.assertIn("<h1>Quarter plan</h1>", doc.content)
        self.assertIn("<ul><li>First bullet</li></ul>", doc.content)

    def test_dashboard_import_form_posts_to_the_upload_endpoint(self):
        # The dialog posts with fetch to the form's action; an empty action would
        # send the file to the dashboard instead of the import view.
        page = self.client.get(reverse("dashboard"))
        self.assertContains(page, f'action="{reverse("upload")}"')

    def test_unsupported_type_and_empty_file_are_rejected(self):
        bad = io.BytesIO(b"%PDF-1.4")
        bad.name = "deck.pdf"
        response = self.client.post(reverse("upload"), {"file": bad})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Unsupported file type", response.json()["error"])

        empty = io.BytesIO(b"")
        empty.name = "empty.txt"
        response = self.client.post(reverse("upload"), {"file": empty})
        self.assertEqual(response.status_code, 400)
        self.assertIn("empty", response.json()["error"])


class AuthTests(TestCase):
    def test_login_page_and_sign_in(self):
        User.objects.create_user("reviewer", password="ajaia-demo")
        page = self.client.get(reverse("login"))
        self.assertContains(page, "Sign in")
        response = self.client.post(
            reverse("login"), {"username": "reviewer", "password": "ajaia-demo"}
        )
        self.assertRedirects(response, reverse("dashboard"))

    def test_bad_password_is_reported(self):
        User.objects.create_user("reviewer", password="ajaia-demo")
        response = self.client.post(
            reverse("login"), {"username": "reviewer", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "don&#x27;t match an account")

    def test_failure_message_does_not_reveal_whether_the_account_exists(self):
        User.objects.create_user("reviewer", password="ajaia-demo")
        wrong_password = self.client.post(
            reverse("login"), {"username": "reviewer", "password": "wrong"}
        )
        unknown_user = self.client.post(
            reverse("login"), {"username": "ghost", "password": "wrong"}
        )
        self.assertEqual(wrong_password.status_code, 200)
        self.assertEqual(unknown_user.status_code, 200)
        message = "That username and password don&#x27;t match an account."
        self.assertContains(wrong_password, message)
        self.assertContains(unknown_user, message)
        self.assertNotContains(unknown_user, "No account")
        self.assertNotContains(unknown_user, "does not exist")

    def test_sign_in_page_labels_usernames_and_offers_copy_controls(self):
        page = self.client.get(reverse("login"))
        for handle in ("rohan", "priya", "arjun"):
            self.assertContains(page, f'data-username="{handle}"')
            # The copy control carries the username only, never the password too.
            self.assertContains(page, f'data-copy="{handle}"')
        self.assertContains(page, 'class="pw-toggle"')
        self.assertContains(page, "Copy username")
        self.assertContains(page, "Copy password")
        # Nothing may copy a combined "user / password" string into one field.
        self.assertNotContains(page, 'data-copy="rohan /')
