from rest_framework import serializers
from .models import BlogPost, FAQ, Testimonial, ImpactStory, PlatformStatistics

class BlogPostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.get_full_name', read_only=True)
    
    class Meta:
        model = BlogPost
        fields = [
            'id', 'title', 'slug', 'content', 'excerpt', 'author', 'author_name',
            'status', 'featured_image', 'tags', 'meta_description',
            'published_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['author', 'created_at', 'updated_at']

class BlogPostListSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.get_full_name', read_only=True)
    
    class Meta:
        model = BlogPost
        fields = [
            'id', 'title', 'slug', 'excerpt', 'author_name',
            'featured_image', 'tags', 'published_at'
        ]

class FAQSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    
    class Meta:
        model = FAQ
        fields = [
            'id', 'question', 'answer', 'category', 'category_display',
            'order', 'is_active', 'created_at', 'updated_at'
        ]

class TestimonialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Testimonial
        fields = [
            'id', 'name', 'content', 'rating', 'is_featured',
            'is_approved', 'created_at'
        ]

class ImpactStorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ImpactStory
        fields = [
            'id', 'title', 'story', 'outcome', 'is_anonymous',
            'is_published', 'created_at', 'updated_at'
        ]

class PlatformStatisticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformStatistics
        fields = [
            'total_sessions', 'total_users', 'total_specialists',
            'total_businesses', 'last_updated'
        ]

