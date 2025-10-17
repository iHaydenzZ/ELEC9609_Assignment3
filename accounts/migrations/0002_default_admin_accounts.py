from django.contrib.auth.hashers import make_password
from django.db import migrations


ADMIN_USERS = [
    {
        "username": "admin_primary",
        "email": "admin_primary@example.com",
        "first_name": "Primary",
        "last_name": "Admin",
        "password": "AdminPrimary!234",
    },
    {
        "username": "admin_ops",
        "email": "admin_ops@example.com",
        "first_name": "Operations",
        "last_name": "Lead",
        "password": "AdminOps!567",
    },
    {
        "username": "admin_support",
        "email": "admin_support@example.com",
        "first_name": "Support",
        "last_name": "Manager",
        "password": "AdminSupport!890",
    },
]


def create_admin_accounts(apps, schema_editor):
    User = apps.get_model("accounts", "User")

    for admin in ADMIN_USERS:
        user = User.objects.filter(email=admin["email"]).first()
        if user is None:
            user = User.objects.create_superuser(
                username=admin["username"],
                email=admin["email"],
                password=admin["password"],
                first_name=admin["first_name"],
                last_name=admin["last_name"],
            )
            user.role = "Admin"
            user.save(update_fields=["role"])
            continue

        has_changes = False

        if user.username != admin["username"]:
            user.username = admin["username"]
            has_changes = True

        if user.first_name != admin["first_name"]:
            user.first_name = admin["first_name"]
            has_changes = True

        if user.last_name != admin["last_name"]:
            user.last_name = admin["last_name"]
            has_changes = True

        if user.role != "Admin":
            user.role = "Admin"
            has_changes = True

        if not user.is_staff or not user.is_superuser:
            user.is_staff = True
            user.is_superuser = True
            has_changes = True

        user.password = make_password(admin["password"])
        user.is_active = True
        has_changes = True

        if has_changes:
            user.save()


def remove_admin_accounts(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    emails = [admin["email"] for admin in ADMIN_USERS]
    User.objects.filter(email__in=emails).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_admin_accounts, remove_admin_accounts),
    ]
