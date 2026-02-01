from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from datetime import timedelta
from .models import Package, UserPackage
from .serializers import PackageSerializer, UserPackageSerializer
from wallets.models import Wallet

class PackageViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Package.objects.filter(is_active=True)
    serializer_class = PackageSerializer

    @action(detail=True, methods=['post'])
    def purchase(self, request, pk=None):
        """Purchase a package using credits"""
        if not request.user.is_authenticated:
            return Response(
                {'detail': 'Authentication required'}, 
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        package = self.get_object()
        wallet, created = Wallet.objects.get_or_create(user=request.user)
        
        # Check if user has enough credits
        if wallet.balance < package.price_credits:
            return Response(
                {'detail': 'Insufficient credits'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Deduct credits
        if wallet.deduct_credits(
            package.price_credits, 
            f"Purchased package: {package.name}"
        ):
            # Create user package
            expiry_date = timezone.now() + timedelta(days=package.valid_for_days)
            user_package = UserPackage.objects.create(
                user=request.user,
                package=package,
                sessions_remaining=package.sessions_count,
                expiry_date=expiry_date,
                credits_paid=package.price_credits
            )
            
            serializer = UserPackageSerializer(user_package)
            return Response({
                'detail': 'Package purchased successfully',
                'package': serializer.data
            })
        else:
            return Response(
                {'detail': 'Failed to process payment'}, 
                status=status.HTTP_400_BAD_REQUEST
            )

class UserPackageViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UserPackage.objects.all()
    serializer_class = UserPackageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return UserPackage.objects.all()
        return UserPackage.objects.filter(user=self.request.user)

    @action(detail=False, methods=['get'])
    def my_packages(self, request):
        """Get current user's packages"""
        packages = UserPackage.objects.filter(user=request.user, is_active=True)
        serializer = self.get_serializer(packages, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def use_session(self, request, pk=None):
        """Use one session from the package"""
        user_package = self.get_object()
        
        if user_package.user != request.user and not request.user.is_staff:
            return Response(
                {'detail': 'Permission denied'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        if user_package.use_session():
            return Response({'detail': 'Session used successfully'})
        else:
            return Response(
                {'detail': 'No sessions remaining or package expired'}, 
                status=status.HTTP_400_BAD_REQUEST
            )

