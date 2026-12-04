from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import UserProfile
from places.models import AccessibilityFeature, Place, PlaceAccessibility


User = get_user_model()


@override_settings(SECURE_SSL_REDIRECT=False)
class DaananAdminPortalTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser(
            username='owner', password='Valid-Password-827!x', email='owner@example.com'
        )
        self.staff = User.objects.create_user(
            username='faculty', password='Valid-Password-827!x', is_staff=True
        )
        UserProfile.objects.create(user=self.staff, role='user')
        self.regular = User.objects.create_user(
            username='regular', password='Valid-Password-827!x'
        )
        UserProfile.objects.create(user=self.regular, role='user')

    def grant_model_permissions(self, model, actions):
        content_type = ContentType.objects.get_for_model(model)
        permissions = Permission.objects.filter(
            content_type=content_type,
            codename__in=[f'{action}_{model._meta.model_name}' for action in actions],
        )
        self.staff.user_permissions.add(*permissions)

    def grant_faculty_permissions(self):
        self.grant_model_permissions(User, ('view',))
        self.grant_model_permissions(UserProfile, ('view',))
        for model in (Place, AccessibilityFeature, PlaceAccessibility):
            self.grant_model_permissions(model, ('view', 'add', 'change', 'delete'))

    def test_anonymous_and_regular_users_cannot_open_admin_dashboard(self):
        url = reverse('admin:index')
        anonymous_response = self.client.get(url)
        self.assertIn(anonymous_response.status_code, (302, 403))

        self.client.force_login(self.regular)
        regular_response = self.client.get(url)
        self.assertEqual(regular_response.status_code, 302)
        self.assertIn('admin/login', regular_response['Location'])

    def test_staff_with_model_permissions_can_open_branded_dashboard(self):
        self.grant_faculty_permissions()
        self.client.force_login(self.staff)

        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Daanan Administration')
        self.assertContains(response, 'Daanan overview')

    def test_faculty_can_manage_places_but_only_view_users_and_profiles(self):
        self.grant_faculty_permissions()
        self.client.force_login(self.staff)

        place_add = self.client.get(reverse('admin:places_place_add'))
        feature_add = self.client.get(
            reverse('admin:places_accessibilityfeature_add')
        )
        association_add = self.client.get(
            reverse('admin:places_placeaccessibility_add')
        )
        user_change = self.client.get(reverse('admin:auth_user_change', args=[self.regular.pk]))
        profile_change = self.client.get(
            reverse('admin:accounts_userprofile_change', args=[self.regular.userprofile.pk])
        )

        self.assertEqual(place_add.status_code, 200)
        self.assertEqual(feature_add.status_code, 200)
        self.assertEqual(association_add.status_code, 200)
        self.assertEqual(user_change.status_code, 200)
        self.assertEqual(profile_change.status_code, 200)
        self.assertNotContains(user_change, self.regular.password)
        self.assertNotContains(profile_change, 'value="admin"')

    def test_faculty_created_place_is_owned_by_the_authenticated_staff_user(self):
        self.grant_faculty_permissions()
        self.client.force_login(self.staff)

        response = self.client.post(reverse('admin:places_place_add'), {
            'name': 'Faculty Submitted Place',
            'address': '2 Campus Road',
            'latitude': '',
            'longitude': '',
            'description': 'Added through Django Admin.',
            'accessibility_records-TOTAL_FORMS': '0',
            'accessibility_records-INITIAL_FORMS': '0',
            'accessibility_records-MIN_NUM_FORMS': '0',
            'accessibility_records-MAX_NUM_FORMS': '1000',
        })

        self.assertEqual(
            response.status_code,
            302,
            msg=f"Unexpected response {response.status_code}: {response.content[:1000]!r}",
        )
        place = Place.objects.get(name='Faculty Submitted Place')
        self.assertEqual(place.created_by, self.staff)

    def test_faculty_cannot_manage_groups_even_if_user_has_group_permissions(self):
        self.grant_faculty_permissions()
        self.client.force_login(self.staff)

        response = self.client.get(reverse('admin:auth_group_changelist'))

        self.assertIn(response.status_code, (302, 403))

    def test_superuser_has_full_admin_access(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Daanan overview')
        self.assertEqual(self.client.get(reverse('admin:auth_user_add')).status_code, 200)

    def test_superuser_can_log_in_through_the_admin_login_page(self):
        response = self.client.post(reverse('admin:login'), {
            'username': 'owner',
            'password': 'Valid-Password-827!x',
            'next': reverse('admin:index'),
        }, follow=True)

        self.assertEqual(
            response.status_code, 200,
            f"status={response.status_code}; redirects={response.redirect_chain}; "
            f"content={response.content[:1000]!r}",
        )
        self.assertTrue(response.wsgi_request.user.is_superuser)
        self.assertContains(response, 'Daanan overview')

    def test_dashboard_counts_and_recent_places_use_live_records(self):
        place = Place.objects.create(
            name='Current Library', address='1 Main Street', created_by=self.regular
        )
        AccessibilityFeature.objects.create(name='Step-free entrance')
        self.grant_faculty_permissions()
        self.client.force_login(self.staff)

        response = self.client.get(reverse('admin:index'))

        stats = response.context['daanan_stats']
        self.assertEqual(stats['total_users'], 3)
        self.assertEqual(stats['total_places'], 1)
        self.assertEqual(stats['total_features'], 1)
        self.assertEqual(stats['recent_places_count'], 1)
        self.assertContains(response, 'Current Library')
        self.assertEqual(list(stats['recent_places']), [place])

    def test_dashboard_handles_empty_places_and_features(self):
        self.grant_faculty_permissions()
        self.client.force_login(self.staff)

        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No places have been submitted yet.')
        self.assertEqual(response.context['daanan_stats']['total_places'], 0)
        self.assertEqual(response.context['daanan_stats']['total_features'], 0)

    def test_application_admin_without_staff_can_log_in_to_admin_portal(self):
        app_admin = User.objects.create_user(
            username='app_admin', password='Valid-Password-827!x'
        )
        UserProfile.objects.create(user=app_admin, role='admin')

        response = self.client.post(reverse('admin:login'), {
            'username': 'app_admin',
            'password': 'Valid-Password-827!x',
            'next': reverse('admin:index'),
        }, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Daanan overview')
        app_admin.refresh_from_db()
        self.assertFalse(app_admin.is_staff)
        self.assertFalse(app_admin.is_superuser)
        self.assertEqual(app_admin.userprofile.role, 'admin')

    def test_application_admin_can_manage_places_but_not_users_or_roles(self):
        app_admin = User.objects.create_user(
            username='app_admin', password='Valid-Password-827!x'
        )
        UserProfile.objects.create(user=app_admin, role='admin')
        place = Place.objects.create(
            name='Owner Place', address='1 Main Street', created_by=self.regular
        )
        self.client.force_login(app_admin)

        place_change = self.client.get(
            reverse('admin:places_place_change', args=[place.pk])
        )
        user_view = self.client.get(
            reverse('admin:auth_user_change', args=[self.regular.pk])
        )
        user_edit = self.client.post(
            reverse('admin:auth_user_change', args=[self.regular.pk]),
            {'username': 'privilege_escalation'},
        )
        profile_edit = self.client.post(
            reverse('admin:accounts_userprofile_change', args=[self.regular.userprofile.pk]),
            {'role': 'admin'},
        )
        group_view = self.client.get(reverse('admin:auth_group_changelist'))

        self.assertEqual(place_change.status_code, 200)
        self.assertEqual(user_view.status_code, 200)
        self.assertEqual(user_edit.status_code, 403)
        self.assertEqual(profile_edit.status_code, 403)
        self.assertIn(group_view.status_code, (302, 403))
        self.regular.refresh_from_db()
        self.assertEqual(self.regular.username, 'regular')
        self.assertEqual(self.regular.userprofile.role, 'user')

    def test_application_admin_can_update_and_delete_another_users_place_in_admin(self):
        app_admin = User.objects.create_user(
            username='app_admin', password='Valid-Password-827!x'
        )
        UserProfile.objects.create(user=app_admin, role='admin')
        place = Place.objects.create(
            name='Creator Place', address='1 Main Street', created_by=self.regular
        )
        self.client.force_login(app_admin)

        response = self.client.post(
            reverse('admin:places_place_change', args=[place.pk]),
            {
                'name': 'Admin Updated Place',
                'address': '2 Main Street',
                'latitude': '',
                'longitude': '',
                'description': 'Updated by an application Admin.',
                'accessibility_records-TOTAL_FORMS': '0',
                'accessibility_records-INITIAL_FORMS': '0',
                'accessibility_records-MIN_NUM_FORMS': '0',
                'accessibility_records-MAX_NUM_FORMS': '1000',
            },
        )

        self.assertEqual(response.status_code, 302)
        place.refresh_from_db()
        self.assertEqual(place.name, 'Admin Updated Place')
        self.assertEqual(place.created_by, self.regular)

        response = self.client.post(
            reverse('admin:places_place_delete', args=[place.pk]),
            {'post': 'yes'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Place.objects.filter(pk=place.pk).exists())

    def test_staff_app_admin_is_redirected_to_unified_admin_portal(self):
        admin_staff = User.objects.create_user(
            username='admin_staff', password='Valid-Password-827!x', is_staff=True
        )
        UserProfile.objects.create(user=admin_staff, role='admin')
        self.client.force_login(admin_staff)

        response = self.client.get(reverse('admin_dashboard'))

        self.assertRedirects(response, reverse('admin:index'))

    def test_staff_login_opens_admin_and_regular_role_does_not_change(self):
        self.grant_faculty_permissions()
        response = self.client.post(reverse('login'), {
            'username': 'faculty',
            'password': 'Valid-Password-827!x',
        })

        self.assertRedirects(response, reverse('admin:index'))
        self.staff.refresh_from_db()
        self.assertEqual(self.staff.userprofile.role, 'user')
        self.assertTrue(self.staff.is_staff)
        self.assertFalse(self.staff.is_superuser)

    def test_staff_account_keeps_normal_application_navigation(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse('user_dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'href="{reverse("admin:index")}">Admin</a>')
        self.assertContains(response, f'href="{reverse("user_dashboard")}">Dashboard</a>')
        self.assertContains(response, 'Explore Places')
        self.assertContains(response, 'Profile')
