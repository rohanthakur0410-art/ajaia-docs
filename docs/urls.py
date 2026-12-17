from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("documents/new/", views.document_create, name="document_create"),
    path("upload/", views.upload, name="upload"),
    path("health/", views.health, name="health"),
    path("d/<uuid:doc_id>/", views.document_detail, name="document_detail"),
    path("d/<uuid:doc_id>/rename/", views.document_rename, name="document_rename"),
    path("d/<uuid:doc_id>/save/", views.document_save, name="document_save"),
    path("d/<uuid:doc_id>/delete/", views.document_delete, name="document_delete"),
    path("d/<uuid:doc_id>/share/", views.share_add, name="share_add"),
    path("d/<uuid:doc_id>/share/<int:share_id>/remove/", views.share_remove, name="share_remove"),
    path("d/<uuid:doc_id>/share/<int:share_id>/update/", views.share_update, name="share_update"),
]
