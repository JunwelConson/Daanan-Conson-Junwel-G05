from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import UserProfile
from places.models import AccessibilityFeature, Place


User = get_user_model()


@override_settings(SECURE_SSL_REDIRECT=False)
class AdminDashboardTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='app_admin', password='Valid-Password-827!x'
        )
        UserProfile.objects.create(user=self.admin, role='admin')
        self.creator = User.objects.create_user(
            username='place_creator', password='Valid-Password-827!x'
        )
        UserProfile.objects.create(user=self.creator, role='user')

    def login_as_admin(self):
        self.client.force_login(self.admin)

    def create_place(self, name, **values):
        defaults = {
            'name': name,
            'address': '10 Main Street',
            'created_by': self.creator,
        }
        defaults.update(values)
        return Place.objects.create(**defaults)

    def test_application_admin_can_access_dashboard(self):
        self.login_as_admin()

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Platform Overview')

    def test_regular_user_receives_forbidden_from_admin_dashboard(self):
        self.client.force_login(self.creator)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])

    def test_dashboard_statistics_use_current_database_counts(self):
        self.create_place('First Place')
        self.create_place('Second Place')
        AccessibilityFeature.objects.create(name='Step-free entrance')
        AccessibilityFeature.objects.create(name='Accessible toilet')
        self.login_as_admin()

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.context['total_users'], 2)
        self.assertEqual(response.context['total_places'], 2)
        self.assertEqual(response.context['total_features'], 2)
        self.assertEqual(response.context['recent_places_count'], 2)

    def test_recent_places_include_only_the_last_seven_days(self):
        recent_place = self.create_place('Recent Place')
        old_place = self.create_place('Old Place')
        future_place = self.create_place('Future Place')
        now = timezone.now()
        Place.objects.filter(pk=recent_place.pk).update(
            created_at=now - timedelta(days=6)
        )
        Place.objects.filter(pk=old_place.pk).update(
            created_at=now - timedelta(days=8)
        )
        Place.objects.filter(pk=future_place.pk).update(
            created_at=now + timedelta(hours=1)
        )
        self.login_as_admin()

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.context['recent_places_count'], 1)

    def test_admin_dashboard_shows_empty_state_when_no_places_exist(self):
        self.login_as_admin()

        response = self.client.get(reverse('admin_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No places have been added yet')

    def test_admin_can_manage_place_created_by_another_user(self):
        place = self.create_place('Community Place')
        self.login_as_admin()

        dashboard_response = self.client.get(reverse('admin_dashboard'))
        self.assertContains(dashboard_response, 'Community Place')
        edit_response = self.client.get(
            reverse('places:update', kwargs={'pk': place.pk})
        )
        self.assertEqual(edit_response.status_code, 200)

        update_response = self.client.post(
            reverse('places:update', kwargs={'pk': place.pk}),
            {
                'name': 'Admin Updated Place',
                'address': '12 Main Street',
                'latitude': '',
                'longitude': '',
                'description': '',
                'accessibility_records-TOTAL_FORMS': '1',
                'accessibility_records-INITIAL_FORMS': '0',
                'accessibility_records-MIN_NUM_FORMS': '0',
                'accessibility_records-MAX_NUM_FORMS': '1000',
            },
        )
        self.assertRedirects(
            update_response,
            reverse('places:detail', kwargs={'pk': place.pk}),
        )
        place.refresh_from_db()
        self.assertEqual(place.name, 'Admin Updated Place')

        delete_response = self.client.post(
            reverse('places:delete', kwargs={'pk': place.pk})
        )
        self.assertRedirects(delete_response, reverse('places:list'))
        self.assertFalse(Place.objects.filter(pk=place.pk).exists())

    def test_admin_navigation_uses_admin_dashboard_link(self):
        self.login_as_admin()

        response = self.client.get(reverse('admin_dashboard'))

        self.assertContains(response, f'href="{reverse("admin_dashboard")}">Dashboard</a>')
        self.assertNotContains(response, f'href="{reverse("user_dashboard")}">Dashboard</a>')

    def test_regular_user_navigation_keeps_regular_dashboard_links(self):
        self.client.force_login(self.creator)

        response = self.client.get(reverse('user_dashboard'))

        self.assertContains(response, f'href="{reverse("user_dashboard")}">Dashboard</a>')
        self.assertContains(response, 'My Places')
        self.assertNotContains(response, f'href="{reverse("admin_dashboard")}">Dashboard</a>')
