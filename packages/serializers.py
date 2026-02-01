from rest_framework import serializers
from .models import Package, UserPackage
from users.serializers import UserSerializer

class PackageSerializer(serializers.ModelSerializer):
    credits_per_session = serializers.ReadOnlyField()
    savings_percentage = serializers.ReadOnlyField()
    
    class Meta:
        model = Package
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']

class UserPackageSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    package = PackageSerializer(read_only=True)
    is_expired = serializers.ReadOnlyField()
    usage_percentage = serializers.ReadOnlyField()
    
    class Meta:
        model = UserPackage
        fields = '__all__'
        read_only_fields = ['purchase_date']

