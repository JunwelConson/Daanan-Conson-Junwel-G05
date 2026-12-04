from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import UserProfile


User = get_user_model()


@override_settings(SECURE_SSL_REDIRECT=False)
class DashboardAccessTests(TestCase):
    def setUp(self):
        self.app_admin = User.objects.create_user(
            username='app_admin', password='Valid-Password-827!x'
        )
        UserProfile.objects.create(user=self.app_admin, role='admin')
        self.user = User.objects.create_user(
            username='regular_user', password='Valid-Password-827!x'
        )
        UserProfile.objects.create(user=self.user, role='user')

    def test_application_admin_route_redirects_to_unified_admin(self):
        self.client.force_login(self.app_admin)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertRedirects(response, reverse('admin:index'))

    def test_regular_user_cannot_access_retired_admin_route(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_is_redirected_from_retired_admin_route(self):
        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])

    def test_regular_user_dashboard_and_navigation_remain_available(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('user_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'href="{reverse("user_dashboard")}">Dashboard</a>')
        self.assertContains(response, 'My Places')
        self.assertNotContains(response, f'href="{reverse("admin:index")}">Administration</a>')
