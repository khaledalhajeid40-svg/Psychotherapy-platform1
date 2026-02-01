from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'packages', views.PackageViewSet)
router.register(r'user-packages', views.UserPackageViewSet)

urlpatterns = [
    path('', include(router.urls)),
]

