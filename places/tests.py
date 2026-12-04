from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.db.models.deletion import ProtectedError
from django.urls import reverse

from accounts.models import UserProfile
from .models import AccessibilityFeature, Place, PlaceAccessibility


User = get_user_model()


class PlaceManagementModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='place_creator',
            password='test-password-123',
        )

    def create_place(self, **overrides):
        values = {
            'name': 'Central Library',
            'address': '10 Main Street',
            'latitude': Decimal('14.599500'),
            'longitude': Decimal('120.984200'),
            'description': 'A public library.',
            'created_by': self.user,
        }
        values.update(overrides)
        return Place.objects.create(**values)

    def test_place_can_be_created_with_valid_data(self):
        place = self.create_place()

        self.assertIsNotNone(place.pk)
        self.assertEqual(place.name, 'Central Library')
        self.assertEqual(place.address, '10 Main Street')
        self.assertEqual(place.created_by, self.user)
        self.assertIsNotNone(place.created_at)

    def test_place_can_be_created_without_coordinates(self):
        place = self.create_place(latitude=None, longitude=None)

        place.refresh_from_db()
        self.assertIsNone(place.latitude)
        self.assertIsNone(place.longitude)

    def test_latitude_database_constraint_rejects_out_of_range_values(self):
        for latitude in (Decimal('-90.000001'), Decimal('90.000001')):
            with self.subTest(latitude=latitude):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        self.create_place(latitude=latitude)

    def test_longitude_database_constraint_rejects_out_of_range_values(self):
        for longitude in (Decimal('-180.000001'), Decimal('180.000001')):
            with self.subTest(longitude=longitude):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        self.create_place(longitude=longitude)

    def test_duplicate_place_accessibility_pair_is_rejected(self):
        place = self.create_place()
        feature = AccessibilityFeature.objects.create(name='Step-free entrance')
        PlaceAccessibility.objects.create(place=place, feature=feature)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                PlaceAccessibility.objects.create(place=place, feature=feature)

    def test_different_features_can_be_associated_with_same_place(self):
        place = self.create_place()
        ramp = AccessibilityFeature.objects.create(name='Ramp')
        accessible_toilet = AccessibilityFeature.objects.create(
            name='Accessible toilet'
        )

        PlaceAccessibility.objects.create(place=place, feature=ramp)
        PlaceAccessibility.objects.create(place=place, feature=accessible_toilet)

        self.assertEqual(place.accessibility_records.count(), 2)
        self.assertEqual(place.accessibility_features.count(), 2)

    def test_deleting_place_creator_is_protected(self):
        self.create_place()

        with self.assertRaises(ProtectedError):
            self.user.delete()

        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_deleting_place_removes_associations(self):
        place = self.create_place()
        feature = AccessibilityFeature.objects.create(name='Ramp')
        association = PlaceAccessibility.objects.create(place=place, feature=feature)

        place.delete()

        self.assertFalse(PlaceAccessibility.objects.filter(pk=association.pk).exists())

    def test_deleting_feature_removes_associations(self):
        place = self.create_place()
        feature = AccessibilityFeature.objects.create(name='Ramp')
        association = PlaceAccessibility.objects.create(place=place, feature=feature)

        feature.delete()

        self.assertFalse(PlaceAccessibility.objects.filter(pk=association.pk).exists())

    def test_model_string_representations_are_useful(self):
        place = self.create_place()
        feature = AccessibilityFeature.objects.create(name='Ramp')
        association = PlaceAccessibility.objects.create(place=place, feature=feature)

        self.assertEqual(str(place), 'Central Library')
        self.assertEqual(str(feature), 'Ramp')
        self.assertEqual(str(association), 'Central Library - Ramp')


@override_settings(SECURE_SSL_REDIRECT=False)
class PlaceWorkflowPermissionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', password='Valid-Password-827!x')
        self.owner_profile = UserProfile.objects.create(user=self.owner, role='user')
        self.other_user = User.objects.create_user(username='other', password='Valid-Password-827!x')
        UserProfile.objects.create(user=self.other_user, role='user')
        self.place = Place.objects.create(
            name='Central Library',
            address='10 Main Street',
            created_by=self.owner,
        )

    def test_anonymous_visitors_can_browse_directory_and_place_detail(self):
        list_response = self.client.get(reverse('places:list'))
        detail_response = self.client.get(
            reverse('places:detail', kwargs={'pk': self.place.pk})
        )

        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, 'Central Library')
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, 'Central Library')

    def test_anonymous_users_are_redirected_from_protected_actions(self):
        targets = (
            reverse('places:create'),
            reverse('places:update', kwargs={'pk': self.place.pk}),
            reverse('places:delete', kwargs={'pk': self.place.pk}),
        )

        for target in targets:
            with self.subTest(target=target):
                response = self.client.get(target)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse('login'), response['Location'])

    def test_missing_profile_cannot_create_places(self):
        user = User.objects.create_user(username='no_profile', password='Valid-Password-827!x')
        self.client.force_login(user)

        response = self.client.get(reverse('places:create'))

        self.assertEqual(response.status_code, 403)
        self.assertFalse(UserProfile.objects.filter(user=user).exists())

    def test_owner_can_edit_own_place(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('places:update', kwargs={'pk': self.place.pk}),
            {
                'name': 'Updated Library',
                'address': '12 Main Street',
                'latitude': '',
                'longitude': '',
                'description': 'Updated details',
                'accessibility_records-TOTAL_FORMS': '1',
                'accessibility_records-INITIAL_FORMS': '0',
                'accessibility_records-MIN_NUM_FORMS': '0',
                'accessibility_records-MAX_NUM_FORMS': '1000',
            },
        )

        self.assertRedirects(
            response,
            reverse('places:detail', kwargs={'pk': self.place.pk}),
        )
        self.place.refresh_from_db()
        self.assertEqual(self.place.name, 'Updated Library')
        self.assertEqual(self.place.created_by, self.owner)

    def test_owner_can_delete_own_place(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse('places:delete', kwargs={'pk': self.place.pk})
        )

        self.assertRedirects(response, reverse('places:list'))
        self.assertFalse(Place.objects.filter(pk=self.place.pk).exists())

    def test_non_owner_receives_forbidden_for_edit_and_delete(self):
        self.client.force_login(self.other_user)

        edit_response = self.client.post(
            reverse('places:update', kwargs={'pk': self.place.pk}),
            {'name': 'Unauthorized Change'},
        )
        delete_response = self.client.post(
            reverse('places:delete', kwargs={'pk': self.place.pk})
        )

        self.assertEqual(edit_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 403)
        self.place.refresh_from_db()
        self.assertEqual(self.place.name, 'Central Library')
        self.assertTrue(Place.objects.filter(pk=self.place.pk).exists())

    def test_application_admin_can_manage_another_users_place(self):
        admin_user = User.objects.create_user(
            username='app_admin', password='Valid-Password-827!x'
        )
        UserProfile.objects.create(user=admin_user, role='admin')
        self.client.force_login(admin_user)

        edit_response = self.client.post(
            reverse('places:update', kwargs={'pk': self.place.pk}),
            {
                'name': 'Admin Updated Library',
                'address': '10 Main Street',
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
            edit_response,
            reverse('places:detail', kwargs={'pk': self.place.pk}),
        )
        self.place.refresh_from_db()
        self.assertEqual(self.place.name, 'Admin Updated Library')

        delete_response = self.client.post(
            reverse('places:delete', kwargs={'pk': self.place.pk})
        )
        self.assertRedirects(delete_response, reverse('places:list'))
        self.assertFalse(Place.objects.filter(pk=self.place.pk).exists())

    def test_delete_get_only_displays_confirmation_and_does_not_delete(self):
        self.client.force_login(self.owner)

        response = self.client.get(
            reverse('places:delete', kwargs={'pk': self.place.pk})
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Place.objects.filter(pk=self.place.pk).exists())
