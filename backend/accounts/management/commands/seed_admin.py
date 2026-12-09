import os

from django.core.management.base import BaseCommand

from accounts.models import User, UserRole


class Command(BaseCommand):
    help = 'Create the initial Admin user from environment variables if none exists.'

    def handle(self, *args, **options):
        email = os.getenv('DEFAULT_ADMIN_EMAIL', 'admin@collegetracker.edu').strip().lower()
        password = os.getenv('DEFAULT_ADMIN_PASSWORD', 'ChangeMeAdmin123!')

        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(f'Admin user {email} already exists.'))
            return

        User.objects.create_superuser(
            email=email,
            password=password,
            first_name='System',
            last_name='Administrator',
            role=UserRole.ADMIN,
            department='Administration',
        )
        self.stdout.write(self.style.SUCCESS(f'Created initial Admin user: {email}'))
