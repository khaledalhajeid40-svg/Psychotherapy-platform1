from django.contrib import admin
from .models import BlogPost, FAQ, Testimonial, ImpactStory, PlatformStatistics

@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'status', 'published_at', 'created_at']
    list_filter = ['status', 'published_at', 'tags']
    search_fields = ['title', 'content']
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'published_at'

@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ['question', 'category', 'order', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['question', 'answer']
    list_editable = ['order', 'is_active']

@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ['name', 'rating', 'is_featured', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_featured', 'is_approved', 'created_at']
    search_fields = ['name', 'content']
    list_editable = ['is_featured', 'is_approved']

@admin.register(ImpactStory)
class ImpactStoryAdmin(admin.ModelAdmin):
    list_display = ['title', 'is_anonymous', 'is_published', 'created_at']
    list_filter = ['is_anonymous', 'is_published', 'created_at']
    search_fields = ['title', 'story']
    list_editable = ['is_published']

@admin.register(PlatformStatistics)
class PlatformStatisticsAdmin(admin.ModelAdmin):
    list_display = ['total_sessions', 'total_users', 'total_specialists', 'total_businesses', 'last_updated']
    readonly_fields = ['last_updated']

