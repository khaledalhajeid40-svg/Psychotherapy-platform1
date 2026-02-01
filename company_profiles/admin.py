from django.contrib import admin
from .models import Company

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['company_name', 'user', 'industry', 'employees_count', 'is_verified', 'created_at']
    list_filter = ['industry', 'is_verified', 'employees_count']
    search_fields = ['company_name', 'user__username', 'license_number']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'company_name', 'industry', 'employees_count')
        }),
        ('Legal Information', {
            'fields': ('license_number', 'is_verified')
        }),
        ('Contact Information', {
            'fields': ('address', 'phone', 'website')
        }),
        ('Additional Information', {
            'fields': ('description', 'logo')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

