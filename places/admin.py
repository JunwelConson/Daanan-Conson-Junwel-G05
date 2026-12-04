from django.contrib import admin

from Daanan.admin_site import daanan_admin_site, is_application_admin
from .models import AccessibilityFeature, Place, PlaceAccessibility


class PlaceAccessibilityInline(admin.TabularInline):
    model = PlaceAccessibility
    extra = 0
    autocomplete_fields = ('feature',)
    show_change_link = True


class DaananRoleAdminMixin:
    def has_module_permission(self, request):
        return is_application_admin(request.user) or super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return is_application_admin(request.user) or super().has_view_permission(
            request, obj
        )

    def has_add_permission(self, request):
        return is_application_admin(request.user) or super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return is_application_admin(request.user) or super().has_change_permission(
            request, obj
        )

    def has_delete_permission(self, request, obj=None):
        return is_application_admin(request.user) or super().has_delete_permission(
            request, obj
        )


@admin.register(Place, site=daanan_admin_site)
class PlaceAdmin(DaananRoleAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'address', 'created_by', 'created_at')
    search_fields = ('name', 'address', 'description', 'created_by__username')
    list_filter = ('created_at',)
    ordering = ('-created_at', '-pk')
    date_hierarchy = 'created_at'
    list_select_related = ('created_by',)
    autocomplete_fields = ('created_by',)
    readonly_fields = ('created_at',)
    inlines = (PlaceAccessibilityInline,)

    def get_exclude(self, request, obj=None):
        fields = list(super().get_exclude(request, obj) or ())
        if not request.user.is_superuser and 'created_by' not in fields:
            fields.append('created_by')
        return fields

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser and obj is not None and 'created_by' not in fields:
            fields.append('created_by')
        return fields

    def save_model(self, request, obj, form, change):
        if not change and not request.user.is_superuser:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(AccessibilityFeature, site=daanan_admin_site)
class AccessibilityFeatureAdmin(DaananRoleAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name', 'description')
    ordering = ('name',)


@admin.register(PlaceAccessibility, site=daanan_admin_site)
class PlaceAccessibilityAdmin(DaananRoleAdminMixin, admin.ModelAdmin):
    list_display = ('place', 'feature', 'notes')
    search_fields = ('place__name', 'feature__name', 'notes')
    list_filter = ('feature',)
    ordering = ('place__name', 'feature__name')
    list_select_related = ('place', 'feature')
    autocomplete_fields = ('place', 'feature')
