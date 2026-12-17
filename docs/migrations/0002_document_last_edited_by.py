from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def backfill(apps, schema_editor):
    Document = apps.get_model("docs", "Document")
    for doc in Document.objects.filter(last_edited_by__isnull=True):
        doc.last_edited_by_id = doc.owner_id
        doc.save(update_fields=["last_edited_by"])


class Migration(migrations.Migration):

    dependencies = [
        ("docs", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="document",
            name="last_edited_by",
            field=models.ForeignKey(
                blank=True,
                help_text="Whoever saved the content most recently.",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(backfill, migrations.RunPython.noop),
    ]
