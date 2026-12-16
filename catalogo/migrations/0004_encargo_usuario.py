import django.db.models.deletion
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import migrations, models


def asignar_encargos_existentes(apps, schema_editor):
    Encargo = apps.get_model('catalogo', 'Encargo')
    app_label, model_name = settings.AUTH_USER_MODEL.split('.')
    User = apps.get_model(app_label, model_name)
    db_alias = schema_editor.connection.alias

    encargos_sin_cuenta = Encargo.objects.using(db_alias).filter(usuario__isnull=True)
    if not encargos_sin_cuenta.exists():
        return

    usuario_prueba, _ = User.objects.using(db_alias).get_or_create(
        username='cliente1',
        defaults={
            'first_name': 'Cliente Uno',
            'email': 'cliente1@pasteleria.cl',
            'password': make_password('Inacap.2026'),
            'is_staff': False,
            'is_superuser': False,
        },
    )
    encargos_sin_cuenta.update(usuario=usuario_prueba)


class Migration(migrations.Migration):

    dependencies = [
        ('catalogo', '0003_grupo_cocina'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='encargo',
            name='usuario',
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='encargos',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(asignar_encargos_existentes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='encargo',
            name='usuario',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='encargos',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
