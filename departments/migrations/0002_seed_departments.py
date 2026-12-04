from django.db import migrations


DEFAULT_DEPARTMENTS = (
    'Human Resources',
    'Engineering',
    'Finance',
    'Sales',
    'Marketing',
    'Operations',
    'IT Support',
    'Administration',
)


def create_default_departments(apps, schema_editor):
    Department = apps.get_model('departments', 'Department')
    for name in DEFAULT_DEPARTMENTS:
        Department.objects.get_or_create(name=name)


class Migration(migrations.Migration):

    dependencies = [
        ('departments', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_default_departments, migrations.RunPython.noop),
    ]
