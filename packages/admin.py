from django.contrib import admin
from .models import Package, UserPackage

@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):
    list_display = ['name', 'sessions_count', 'price_credits', 'is_active', 'is_popular', 'discount_percentage']
    list_filter = ['is_active', 'is_popular']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(UserPackage)
class UserPackageAdmin(admin.ModelAdmin):
    list_display = ['user', 'package', 'sessions_remaining', 'purchase_date', 'expiry_date', 'is_active']
    list_filter = ['is_active', 'purchase_date', 'expiry_date']
    search_fields = ['user__username', 'package__name']
    readonly_fields = ['purchase_date']

