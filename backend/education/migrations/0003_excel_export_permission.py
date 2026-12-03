from django.db import migrations


def rename_permission(apps, schema_editor):
    permissions = apps.get_model("auth", "Permission").objects.using(schema_editor.connection.alias)
    permissions.filter(content_type__app_label="education", content_type__model="application",
                       codename="export_application").update(name="Can export applications to Excel")


class Migration(migrations.Migration):
    dependencies = [("education", "0002_application_submission_key_and_more")]
    operations = [
        migrations.AlterModelOptions(
            name="application",
            options={
                "ordering": ["-created_at", "-id"],
                "permissions": [("export_application", "Can export applications to Excel")],
                "verbose_name": "교육 신청", "verbose_name_plural": "교육 신청",
            },
        ),
        migrations.RunPython(rename_permission, migrations.RunPython.noop),
    ]
