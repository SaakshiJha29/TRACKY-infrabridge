from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from monitoring.services import BridgeCalculationService
from projects.models import Project
from schedules.models import Activity

User = get_user_model()


class SignupViewTests(TestCase):
    def setUp(self):
        User.objects.create_user(
            username='existing_user',
            email='existing@example.com',
            password='password123',
        )

    def test_signup_rejects_duplicate_username_case_insensitive(self):
        response = self.client.post(
            reverse('signup'),
            {
                'username': 'Existing_User',
                'email': 'new@example.com',
                'password': 'password123',
                'confirm_password': 'password123',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already taken')
        self.assertEqual(User.objects.count(), 1)

    def test_signup_rejects_password_mismatch(self):
        response = self.client.post(
            reverse('signup'),
            {
                'username': 'fresh_user',
                'email': 'fresh@example.com',
                'password': 'password123',
                'confirm_password': 'different_password',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Passwords do not match!')
        self.assertFalse(User.objects.filter(username='fresh_user').exists())

    def test_signup_creates_new_user_and_redirects(self):
        response = self.client.post(
            reverse('signup'),
            {
                'username': 'brand_new_user',
                'email': 'brandnew@example.com',
                'password': 'password123',
                'confirm_password': 'password123',
                'first_name': 'Brand',
                'last_name': 'New',
                'role': 'INSPECTOR',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='brand_new_user').exists())


class BridgeCalculationServiceTests(TestCase):
    def setUp(self):
        self.project = Project.objects.create(
            project_code='PRJ-TEST-01',
            name='Test Bridge',
            location='Mumbai',
            start_date=date(2026, 1, 1),
            expected_completion_date=date(2026, 1, 31),
        )
        self.activity = Activity.objects.create(
            project=self.project,
            activity_code='ACT-01',
            name='Foundation Excavation',
            planned_start_date=date(2026, 1, 1),
            planned_end_date=date(2026, 1, 11),
        )

    def test_planned_progress_before_midpoint_and_after(self):
        self.assertEqual(
            BridgeCalculationService.calculate_activity_planned_progress(self.activity, date(2025, 12, 31)),
            0.0,
        )
        self.assertEqual(
            BridgeCalculationService.calculate_activity_planned_progress(self.activity, date(2026, 1, 6)),
            50.0,
        )
        self.assertEqual(
            BridgeCalculationService.calculate_activity_planned_progress(self.activity, date(2026, 1, 15)),
            100.0,
        )

    def test_evaluate_activity_status_thresholds(self):
        as_of = date(2026, 1, 6)
        self.assertEqual(
            BridgeCalculationService.evaluate_activity_status(50.0, 100.0, self.activity, as_of)[0],
            'COMPLETED',
        )
        self.assertEqual(
            BridgeCalculationService.evaluate_activity_status(50.0, 60.0, self.activity, as_of)[0],
            'AHEAD',
        )
        self.assertEqual(
            BridgeCalculationService.evaluate_activity_status(50.0, 52.0, self.activity, as_of)[0],
            'ON_TRACK',
        )
        self.assertEqual(
            BridgeCalculationService.evaluate_activity_status(50.0, 40.0, self.activity, as_of)[0],
            'DELAYED',
        )
