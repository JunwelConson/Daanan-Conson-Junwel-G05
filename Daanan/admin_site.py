from datetime import timedelta

from django.contrib.admin import AdminSite
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


def is_application_admin(user):
    """Return whether an active account has the Daanan application Admin role."""
    if not user.is_authenticated or not user.is_active:
        return False

    cached_value = getattr(user, '_daanan_is_application_admin', None)
    if cached_value is None:
        from accounts.models import UserProfile

        cached_value = UserProfile.objects.filter(
            user_id=user.pk,
            role='admin',
        ).exists()
        user._daanan_is_application_admin = cached_value
    return cached_value


class DaananAdminAuthenticationForm(AdminAuthenticationForm):
    error_messages = {
        **AdminAuthenticationForm.error_messages,
        'invalid_login': _(
            'Enter the correct username and password for an authorized Daanan administrator.'
        ),
    }

    def confirm_login_allowed(self, user):
        AuthenticationForm.confirm_login_allowed(self, user)
        if user.is_staff or is_application_admin(user):
            return
        raise ValidationError(
            self.error_messages['invalid_login'],
            code='invalid_login',
            params={'username': self.username_field.verbose_name},
        )


class DaananAdminSite(AdminSite):
    site_header = 'Daanan Administration'
    site_title = 'Daanan Admin'
    index_title = 'Administration dashboard'
    index_template = 'admin/daanan_index.html'
    login_form = DaananAdminAuthenticationForm

    def has_permission(self, request):
        return super().has_permission(request) or is_application_admin(request.user)

    def index(self, request, extra_context=None):
        context = dict(extra_context or {})
        required_permissions = (
            'auth.view_user',
            'accounts.view_userprofile',
            'places.view_place',
            'places.view_accessibilityfeature',
        )
        if request.user.is_superuser or is_application_admin(request.user) or all(
            request.user.has_perm(permission)
            for permission in required_permissions
        ):
            from django.contrib.auth import get_user_model
            from accounts.models import UserProfile
            from places.models import AccessibilityFeature, Place

            now = timezone.now()
            context['daanan_stats'] = {
                'total_users': get_user_model().objects.count(),
                'total_profiles': UserProfile.objects.count(),
                'total_places': Place.objects.count(),
                'total_features': AccessibilityFeature.objects.count(),
                'recent_places_count': Place.objects.filter(
                    created_at__gte=now - timedelta(days=7),
                    created_at__lte=now,
                ).count(),
                'recent_places': Place.objects.select_related('created_by').order_by(
                    '-created_at', '-pk'
                )[:8],
            }
        return super().index(request, context)


daanan_admin_site = DaananAdminSite(name='admin')
