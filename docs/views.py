import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import LoginForm, ShareForm
from .importers import ImportError_, import_file
from .models import Document, Share
from .sanitize import clean_html

MAX_TITLE = 200


def _json_error(message, status=400, field=None):
    payload = {"ok": False, "error": message}
    if field:
        payload["field"] = field
    return JsonResponse(payload, status=status)


def _clean_title(raw, fallback="Untitled document"):
    title = (raw or "").strip()
    if not title:
        return None
    if len(title) > MAX_TITLE:
        title = title[:MAX_TITLE].strip()
    return title or fallback


# ---------------------------------------------------------------- auth


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = LoginForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data["username"].strip(),
                password=form.cleaned_data["password"],
            )
            if user is None:
                form.add_error(None, "That username and password don't match an account.")
            else:
                login(request, user)
                return redirect(request.GET.get("next") or "dashboard")
    return render(request, "docs/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


# ---------------------------------------------------------------- documents


@login_required
def dashboard(request):
    owned = Document.objects.filter(owner=request.user).order_by("-updated_at")
    shared = (
        Document.objects.filter(shares__user=request.user)
        .select_related("owner")
        .order_by("-updated_at")
        .distinct()
    )
    view = request.GET.get("view", "all")
    if view == "owned":
        rows = [("owned", d) for d in owned]
    elif view == "shared":
        rows = [("shared", d) for d in shared]
    else:
        rows = [("owned", d) for d in owned] + [("shared", d) for d in shared]
        rows.sort(key=lambda pair: pair[1].updated_at, reverse=True)

    return render(
        request,
        "docs/dashboard.html",
        {
            "rows": rows,
            "view": view,
            "owned_count": owned.count(),
            "shared_count": shared.count(),
            "total_count": owned.count() + shared.count(),
            "allowed_extensions": ", ".join(settings.ALLOWED_UPLOAD_EXTENSIONS),
            "max_upload_mb": settings.MAX_UPLOAD_BYTES // (1024 * 1024),
        },
    )


@login_required
@require_POST
def document_create(request):
    title = _clean_title(request.POST.get("title"), fallback="Untitled document") or "Untitled document"
    doc = Document.objects.create(
        title=title, owner=request.user, content="<p></p>", last_edited_by=request.user
    )
    return redirect("document_detail", doc_id=doc.id)


@login_required
def document_detail(request, doc_id):
    doc = get_object_or_404(Document.objects.select_related("owner"), pk=doc_id)
    permission = doc.permission_for(request.user)
    if permission is None:
        return render(request, "docs/forbidden.html", {"document": doc}, status=403)
    shares = doc.shares.select_related("user").order_by("created_at") if permission == "owner" else []
    return render(
        request,
        "docs/editor.html",
        {
            "document": doc,
            "permission": permission,
            "can_edit": doc.can_edit(request.user),
            "shares": shares,
            "share_form": ShareForm(document=doc, actor=request.user),
        },
    )


@login_required
@require_POST
def document_rename(request, doc_id):
    doc = get_object_or_404(Document, pk=doc_id)
    if not doc.can_edit(request.user):
        return _json_error("You don't have permission to rename this document.", 403)

    if request.content_type == "application/json":
        try:
            payload = json.loads(request.body or "{}")
        except json.JSONDecodeError:
            return _json_error("That request wasn't valid JSON.")
        raw = payload.get("title")
    else:
        raw = request.POST.get("title")

    if not (raw or "").strip():
        return _json_error("A document needs a title.", field="title")
    title = _clean_title(raw)
    doc.title = title
    doc.last_edited_by = request.user
    doc.save(update_fields=["title", "updated_at", "last_edited_by"])
    return JsonResponse({"ok": True, "title": doc.title, "updated_at": doc.updated_at.isoformat()})


@login_required
@require_POST
def document_save(request, doc_id):
    doc = get_object_or_404(Document, pk=doc_id)
    if not doc.can_edit(request.user):
        return _json_error("You have view-only access to this document.", 403)
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return _json_error("That request wasn't valid JSON.")
    if "html" not in payload:
        return _json_error("Nothing to save.", field="html")
    html = payload["html"]
    if not isinstance(html, str):
        return _json_error("Document content must be text.", field="html")
    if len(html) > 2_000_000:
        return _json_error("This document is larger than the 2 MB editor limit.", 413)
    doc.content = clean_html(html)
    doc.last_edited_by = request.user
    doc.save(update_fields=["content", "updated_at", "last_edited_by"])
    return JsonResponse(
        {
            "ok": True,
            "saved_at": doc.updated_at.isoformat(),
            "saved_label": timezone.localtime(doc.updated_at).strftime("%H:%M:%S"),
            "editor_name": request.user.get_full_name() or request.user.username,
        }
    )


@login_required
@require_POST
def document_delete(request, doc_id):
    doc = get_object_or_404(Document, pk=doc_id)
    if not doc.is_owner(request.user):
        return _json_error("Only the owner can delete this document.", 403)
    doc.delete()
    messages.success(request, "Document deleted.")
    return redirect("dashboard")


# ---------------------------------------------------------------- sharing


@login_required
@require_POST
def share_add(request, doc_id):
    doc = get_object_or_404(Document, pk=doc_id)
    if not doc.is_owner(request.user):
        return _json_error("Only the owner can change who has access.", 403)
    form = ShareForm(request.POST, document=doc, actor=request.user)
    if not form.is_valid():
        message = " ".join(
            str(err) for errors in form.errors.values() for err in errors
        )
        return _json_error(message or "That share couldn't be created.")
    share = Share.objects.create(
        document=doc,
        user=form.person,
        permission=form.cleaned_data["permission"],
    )
    return JsonResponse(
        {
            "ok": True,
            "share": {
                "id": share.id,
                "username": share.user.username,
                "name": share.user.get_full_name() or share.user.username,
                "permission": share.get_permission_display(),
            },
        }
    )


@login_required
@require_POST
def share_remove(request, doc_id, share_id):
    doc = get_object_or_404(Document, pk=doc_id)
    if not doc.is_owner(request.user):
        return _json_error("Only the owner can change who has access.", 403)
    share = get_object_or_404(Share, pk=share_id, document=doc)
    share.delete()
    return JsonResponse({"ok": True})


@login_required
@require_POST
def share_update(request, doc_id, share_id):
    doc = get_object_or_404(Document, pk=doc_id)
    if not doc.is_owner(request.user):
        return _json_error("Only the owner can change who has access.", 403)
    share = get_object_or_404(Share, pk=share_id, document=doc)
    permission = request.POST.get("permission")
    if permission not in dict(Share.PERMISSIONS):
        return _json_error("Pick a valid access level.")
    share.permission = permission
    share.save(update_fields=["permission"])
    return JsonResponse({"ok": True, "permission": share.get_permission_display()})


# ---------------------------------------------------------------- upload


@login_required
@require_POST
def upload(request):
    uploaded = request.FILES.get("file")
    if uploaded is None:
        return _json_error("Choose a file to import.")
    name = uploaded.name or ""
    ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        return _json_error(
            "Unsupported file type. Upload "
            + ", ".join(settings.ALLOWED_UPLOAD_EXTENSIONS)
            + ".",
            field="file",
        )
    if uploaded.size > settings.MAX_UPLOAD_BYTES:
        limit = settings.MAX_UPLOAD_BYTES // (1024 * 1024)
        return _json_error(f"That file is over the {limit} MB limit.", field="file")
    if uploaded.size == 0:
        return _json_error("That file is empty.", field="file")

    try:
        html, title, ext = import_file(uploaded)
    except ImportError_ as exc:
        return _json_error(str(exc), field="file")

    doc = Document.objects.create(
        title=title,
        owner=request.user,
        content=clean_html(html),
        imported_from=name[:140],
        last_edited_by=request.user,
    )
    return JsonResponse(
        {
            "ok": True,
            "redirect": reverse("document_detail", args=[doc.id]),
            "title": doc.title,
        }
    )


@require_GET
def health(request):
    return JsonResponse({"ok": True})
