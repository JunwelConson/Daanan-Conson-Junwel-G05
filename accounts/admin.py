from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group, User

from Daanan.admin_site import daanan_admin_site, is_application_admin
from .models import UserProfile


@admin.register(User, site=daanan_admin_site)
class DaananUserAdmin(UserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'is_active', 'date_joined')
    list_filter = ('is_active', 'date_joined')
    search_fields = ('username', 'first_name', 'last_name')
    ordering = ('username',)
    fieldsets = (
        (None, {'fields': ('username',)}),
        ('Personal info', {'fields': ('first_name', 'last_name')}),
        ('Status', {'fields': ('is_active', 'date_joined', 'last_login')}),
    )
    readonly_fields = ('date_joined', 'last_login')

    def has_module_permission(self, request):
        return is_application_admin(request.user) or super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or is_application_admin(request.user)
            or request.user.has_perm('auth.view_user')
        )

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def get_fieldsets(self, request, obj=None):
        if request.user.is_superuser:
            return super().get_fieldsets(request, obj)
        return self.fieldsets


@admin.register(UserProfile, site=daanan_admin_site)
class DaananUserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    ordering = ('user__username',)
    autocomplete_fields = ('user',)

    def has_module_permission(self, request):
        return is_application_admin(request.user) or super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or is_application_admin(request.user)
            or request.user.has_perm('accounts.view_userprofile')
        )

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(Group, site=daanan_admin_site)
class OwnerOnlyGroupAdmin(GroupAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
