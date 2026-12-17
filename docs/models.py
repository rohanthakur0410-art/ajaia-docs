import uuid

from django.conf import settings
from django.db import models


class Document(models.Model):
    """A single editable document. Content is stored as sanitised HTML."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    content = models.TextField(blank=True, default="")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_documents"
    )
    last_edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        help_text="Whoever saved the content most recently.",
    )
    imported_from = models.CharField(max_length=140, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title

    def permission_for(self, user):
        """Return 'owner', 'edit', 'view' or None for this user."""
        if not user.is_authenticated:
            return None
        if self.owner_id == user.id:
            return "owner"
        share = self.shares.filter(user=user).first()
        return share.permission if share else None

    def can_view(self, user):
        return self.permission_for(user) in ("owner", "edit", "view")

    def can_edit(self, user):
        return self.permission_for(user) in ("owner", "edit")

    def is_owner(self, user):
        return self.permission_for(user) == "owner"

    @property
    def preview(self):
        import re

        text = re.sub(r"<[^>]+>", " ", self.content or "")
        text = re.sub(r"&nbsp;", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:160] if text else "Empty document"


class Share(models.Model):
    """Grants one user access to one document."""

    VIEW = "view"
    EDIT = "edit"
    PERMISSIONS = [(VIEW, "Can view"), (EDIT, "Can edit")]

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="shares")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_shares"
    )
    permission = models.CharField(max_length=8, choices=PERMISSIONS, default=VIEW)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("document", "user")
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.user} on {self.document} ({self.permission})"
