from django.core.management.base import BaseCommand
from accounts.models import User


class Command(BaseCommand):
    help = 'Ensures a single default admin account (admin / admin123) exists without seeding mock data.'

    def handle(self, *args, **options):
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@infrabridge.local',
                password='admin123',
                first_name='System',
                last_name='Admin',
                role='ADMIN',
            )
            self.stdout.write(self.style.SUCCESS('Created default admin account (admin / admin123).'))
        else:
            self.stdout.write('Default admin account already exists.')
