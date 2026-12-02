from django.core.management.base import BaseCommand
from accounts.models import User


class Command(BaseCommand):
    help = 'Ensures the 3 ready-made accounts (admin, pm_rajesh, site_arun) exist without seeding mock projects.'

    def handle(self, *args, **options):
        accounts = [
            {
                'username': 'admin',
                'email': 'admin@infrabridge.local',
                'password': 'admin123',
                'first_name': 'System',
                'last_name': 'Admin',
                'role': 'ADMIN',
                'designation': 'Project Director',
                'superuser': True,
            },
            {
                'username': 'pm_rajesh',
                'email': 'rajesh.pm@infrabridge.local',
                'password': 'pm123',
                'first_name': 'Rajesh',
                'last_name': 'Sharma',
                'role': 'MANAGER',
                'designation': 'Senior Project Manager',
                'superuser': False,
            },
            {
                'username': 'site_arun',
                'email': 'arun.site@infrabridge.local',
                'password': 'site123',
                'first_name': 'Arun',
                'last_name': 'Verma',
                'role': 'INSPECTOR',
                'designation': 'Field Site Inspector',
                'superuser': False,
            },
        ]

        for acc in accounts:
            if not User.objects.filter(username=acc['username']).exists():
                if acc['superuser']:
                    User.objects.create_superuser(
                        username=acc['username'],
                        email=acc['email'],
                        password=acc['password'],
                        first_name=acc['first_name'],
                        last_name=acc['last_name'],
                        role=acc['role'],
                        designation=acc['designation'],
                    )
                else:
                    User.objects.create_user(
                        username=acc['username'],
                        email=acc['email'],
                        password=acc['password'],
                        first_name=acc['first_name'],
                        last_name=acc['last_name'],
                        role=acc['role'],
                        designation=acc['designation'],
                    )
                self.stdout.write(self.style.SUCCESS(f"Created account: {acc['username']} ({acc['role']})"))
            else:
                self.stdout.write(f"Account already exists: {acc['username']}")
