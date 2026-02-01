from rest_framework import generics, permissions, filters
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import BlogPost, FAQ, Testimonial, ImpactStory, PlatformStatistics
from .serializers import (
    BlogPostSerializer, BlogPostListSerializer, FAQSerializer,
    TestimonialSerializer, ImpactStorySerializer, PlatformStatisticsSerializer
)

class BlogPostListView(generics.ListAPIView):
    queryset = BlogPost.objects.filter(status='published').order_by('-published_at')
    serializer_class = BlogPostListSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['tags']
    search_fields = ['title', 'content', 'excerpt']
    ordering_fields = ['published_at', 'created_at']

class BlogPostDetailView(generics.RetrieveAPIView):
    queryset = BlogPost.objects.filter(status='published')
    serializer_class = BlogPostSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'slug'

class FAQListView(generics.ListAPIView):
    queryset = FAQ.objects.filter(is_active=True).order_by('category', 'order', 'question')
    serializer_class = FAQSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['category']
    search_fields = ['question', 'answer']

class TestimonialListView(generics.ListAPIView):
    queryset = Testimonial.objects.filter(is_approved=True).order_by('-created_at')
    serializer_class = TestimonialSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ['rating', 'created_at']

    def get_queryset(self):
        queryset = super().get_queryset()
        featured_only = self.request.query_params.get('featured')
        if featured_only and featured_only.lower() == 'true':
            queryset = queryset.filter(is_featured=True)
        return queryset

class ImpactStoryListView(generics.ListAPIView):
    queryset = ImpactStory.objects.filter(is_published=True).order_by('-created_at')
    serializer_class = ImpactStorySerializer
    permission_classes = [permissions.AllowAny]

class PlatformStatisticsView(generics.RetrieveAPIView):
    queryset = PlatformStatistics.objects.all()
    serializer_class = PlatformStatisticsSerializer
    permission_classes = [permissions.AllowAny]

    def get_object(self):
        # Get the latest statistics or create default ones
        stats, created = PlatformStatistics.objects.get_or_create(
            id=1,
            defaults={
                'total_sessions': 0,
                'total_users': 0,
                'total_specialists': 0,
                'total_businesses': 0
            }
        )
        return stats

class TestimonialCreateView(generics.CreateAPIView):
    serializer_class = TestimonialSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        # Set the user if they want to be identified
        user = self.request.user if not serializer.validated_data.get('is_anonymous', True) else None
        serializer.save(user=user, is_approved=False)  # Requires admin approval

