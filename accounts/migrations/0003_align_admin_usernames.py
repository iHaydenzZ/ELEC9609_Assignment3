from django.contrib.auth.hashers import make_password
from django.db import migrations


ADMIN_USERS = [
    {
        "email": "admin_primary@example.com",
        "first_name": "Primary",
        "last_name": "Admin",
        "password": "AdminPrimary!234",
    },
    {
        "email": "admin_ops@example.com",
        "first_name": "Operations",
        "last_name": "Lead",
        "password": "AdminOps!567",
    },
    {
        "email": "admin_support@example.com",
        "first_name": "Support",
        "last_name": "Manager",
        "password": "AdminSupport!890",
    },
]


def align_admin_accounts(apps, schema_editor):
    User = apps.get_model("accounts", "User")

    for admin in ADMIN_USERS:
        user = User.objects.filter(email=admin["email"]).first()
        if user is None:
            user = User.objects.create_superuser(
                username=admin["email"],
                email=admin["email"],
                password=admin["password"],
                first_name=admin["first_name"],
                last_name=admin["last_name"],
            )
            if getattr(user, "role", None) != "Admin":
                user.role = "Admin"
                user.save(update_fields=["role"])
            continue
        else:
            # Ensure credentials and metadata conform to app expectations
            if user.username != admin["email"]:
                user.username = admin["email"]
            if user.first_name != admin["first_name"]:
                user.first_name = admin["first_name"]
            if user.last_name != admin["last_name"]:
                user.last_name = admin["last_name"]
            user.password = make_password(admin["password"])
            if not user.is_staff:
                user.is_staff = True
            if not user.is_superuser:
                user.is_superuser = True
            if not user.is_active:
                user.is_active = True
            if getattr(user, "role", None) != "Admin":
                user.role = "Admin"
            user.save()


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_default_admin_accounts"),
    ]

    operations = [
        migrations.RunPython(align_admin_accounts, noop),
    ]
