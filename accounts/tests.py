from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import UserProfile


User = get_user_model()


@override_settings(SECURE_SSL_REDIRECT=False)
class AccountWorkflowTests(TestCase):
    def test_registration_creates_user_with_default_user_role(self):
        response = self.client.post(reverse('register'), {
            'username': 'new_student',
            'email': 'student@example.com',
            'password1': 'Safe-Password-827!x',
            'password2': 'Safe-Password-827!x',
            'role': 'admin',
        })

        self.assertRedirects(response, reverse('login'))
        user = User.objects.get(username='new_student')
        self.assertTrue(user.check_password('Safe-Password-827!x'))
        self.assertEqual(user.userprofile.role, 'user')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_application_admin_login_redirects_to_unified_admin(self):
        user = User.objects.create_user(username='app_admin', password='Valid-Password-827!x')
        UserProfile.objects.create(user=user, role='admin')

        response = self.client.post(reverse('login'), {
            'username': 'app_admin',
            'password': 'Valid-Password-827!x',
        })

        self.assertRedirects(response, reverse('admin:index'))

    def test_login_success_authenticates_and_redirects_to_dashboard(self):
        User.objects.create_user(username='student', password='Valid-Password-827!x')

        response = self.client.post(reverse('login'), {
            'username': 'student',
            'password': 'Valid-Password-827!x',
        })

        self.assertRedirects(response, reverse('user_dashboard'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertEqual(UserProfile.objects.get(user__username='student').role, 'user')

    def test_login_failure_does_not_authenticate(self):
        User.objects.create_user(username='student', password='Valid-Password-827!x')

        response = self.client.post(reverse('login'), {
            'username': 'student',
            'password': 'wrong-password',
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertTrue(response.context['form'].errors)

    def test_profile_can_be_edited_without_changing_application_role(self):
        user = User.objects.create_user(
            username='student', password='Valid-Password-827!x', email='old@example.com'
        )
        profile = UserProfile.objects.create(user=user, role='user')
        self.client.force_login(user)

        response = self.client.post(reverse('profile'), {
            'username': 'updated_student',
            'first_name': 'Updated',
            'last_name': 'Student',
            'email': 'new@example.com',
            'role': 'admin',
        })

        self.assertRedirects(response, reverse('profile'))
        user.refresh_from_db()
        profile.refresh_from_db()
        self.assertEqual(user.username, 'updated_student')
        self.assertEqual(user.first_name, 'Updated')
        self.assertEqual(user.email, 'new@example.com')
        self.assertEqual(profile.role, 'user')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_profile_view_handles_missing_profile_without_assigning_a_role(self):
        user = User.objects.create_user(username='orphan', password='Valid-Password-827!x')
        self.client.force_login(user)

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No application role is assigned')
        self.assertFalse(UserProfile.objects.filter(user=user).exists())

    def test_logout_requires_post_and_preserves_home_redirect(self):
        user = User.objects.create_user(username='student', password='Valid-Password-827!x')
        self.client.force_login(user)

        profile_response = self.client.get(reverse('profile'))
        self.assertContains(profile_response, f'action="{reverse("logout")}"')
        self.assertContains(profile_response, 'name="csrfmiddlewaretoken"')

        get_response = self.client.get(reverse('logout'))
        self.assertEqual(get_response.status_code, 405)
        self.assertTrue(get_response.wsgi_request.user.is_authenticated)

        post_response = self.client.post(reverse('logout'))
        self.assertRedirects(post_response, reverse('home'))
        self.assertFalse(post_response.wsgi_request.user.is_authenticated)
