from django.urls import path
from . import views

urlpatterns = [
    path('blog/', views.BlogPostListView.as_view(), name='blog-list'),
    path('blog/<slug:slug>/', views.BlogPostDetailView.as_view(), name='blog-detail'),
    path('faq/', views.FAQListView.as_view(), name='faq-list'),
    path('testimonials/', views.TestimonialListView.as_view(), name='testimonial-list'),
    path('testimonials/create/', views.TestimonialCreateView.as_view(), name='testimonial-create'),
    path('impact-stories/', views.ImpactStoryListView.as_view(), name='impact-story-list'),
    path('statistics/', views.PlatformStatisticsView.as_view(), name='platform-statistics'),
]

