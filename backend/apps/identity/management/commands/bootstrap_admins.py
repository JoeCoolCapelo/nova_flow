import os

from django.core.management.base import BaseCommand, CommandError

from apps.identity.models import Role, RoleCode, User


class Command(BaseCommand):
    help = "Initialise les 2 premiers comptes Administrateurs actifs depuis les variables d'environnement (RG-05)."

    def handle(self, *args, **options) -> None:
        admin_role = Role.objects.get(code=RoleCode.ADMIN)
        accounts = [
            (
                os.environ.get("BOOTSTRAP_ADMIN1_EMAIL", "").strip().lower(),
                os.environ.get("BOOTSTRAP_ADMIN1_PASSWORD", ""),
                "Admin",
                "Un",
            ),
            (
                os.environ.get("BOOTSTRAP_ADMIN2_EMAIL", "").strip().lower(),
                os.environ.get("BOOTSTRAP_ADMIN2_PASSWORD", ""),
                "Admin",
                "Deux",
            ),
        ]

        if not all(email and pwd for email, pwd, _, _ in accounts):
            raise CommandError(
                "Définissez BOOTSTRAP_ADMIN1_EMAIL/PASSWORD et BOOTSTRAP_ADMIN2_EMAIL/PASSWORD."
            )

        for email, password, first_name, last_name in accounts:
            if len(password) < 12:
                raise CommandError(f"Mot de passe trop court (< 12 car.) pour {email}.")
            if User.objects.filter(email=email).exists():
                self.stdout.write(f"Déjà existant : {email}")
                continue
            User.objects.create_user(
                email=email,
                password=password,
                role=admin_role,
                first_name=first_name,
                last_name=last_name,
                force_password_change=True,
            )
            self.stdout.write(self.style.SUCCESS(f"Administrateur créé : {email}"))
