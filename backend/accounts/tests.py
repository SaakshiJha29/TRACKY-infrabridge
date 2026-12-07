from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class UserModelTests(TestCase):
    def test_default_role_is_inspector(self):
        user = User.objects.create_user(
            username='field_user',
            email='field@example.com',
            password='password123',
        )
        self.assertEqual(user.role, User.Role.INSPECTOR)
        self.assertIn('Field Engineer / Site Inspector', str(user))

    def test_duplicate_username_raises_integrity_error(self):
        User.objects.create_user(
            username='same_user',
            email='first@example.com',
            password='password123',
        )
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                username='same_user',
                email='second@example.com',
                password='password123',
            )

    def test_duplicate_email_raises_integrity_error(self):
        User.objects.create_user(
            username='user_one',
            email='shared@example.com',
            password='password123',
        )
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                username='user_two',
                email='shared@example.com',
                password='password123',
            )


class UserAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.existing = User.objects.create_user(
            username='api_user',
            email='api_user@example.com',
            password='password123',
        )

    def test_api_registration_rejects_duplicate_username(self):
        response = self.client.post(
            '/api/users/',
            {
                'username': 'api_user',
                'email': 'another@example.com',
                'password': 'password123',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.data)


class EnsureAdminCommandTests(TestCase):
    def test_ensure_admin_is_idempotent(self):
        call_command('ensure_admin')
        initial_count = User.objects.count()
        self.assertTrue(User.objects.filter(username='admin').exists())

        call_command('ensure_admin')
        self.assertEqual(User.objects.count(), initial_count)
