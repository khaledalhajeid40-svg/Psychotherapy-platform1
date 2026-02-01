from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Notification, NotificationTemplate, UserNotificationPreference, EmailLog

User = get_user_model()


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for Notification model"""
    recipient_name = serializers.CharField(source='recipient.get_full_name', read_only=True)
    template_name = serializers.CharField(source='template.name', read_only=True)
    event_type = serializers.CharField(source='template.event_type', read_only=True)
    is_read = serializers.SerializerMethodField()
    
    class Meta:
        model = Notification
        fields = [
            'id', 'recipient', 'recipient_name', 'template', 'template_name',
            'event_type', 'subject', 'content', 'status', 'sent_at', 'read_at',
            'metadata', 'created_at', 'is_read'
        ]
        read_only_fields = ['recipient', 'sent_at', 'created_at']
    
    def get_is_read(self, obj):
        """Check if notification is read"""
        return obj.read_at is not None
    
    def validate_content(self, value):
        """Validate notification content"""
        if len(value.strip()) < 5:
            raise serializers.ValidationError("Content must be at least 5 characters")
        return value


class NotificationTemplateSerializer(serializers.ModelSerializer):
    """Serializer for NotificationTemplate model"""
    
    class Meta:
        model = NotificationTemplate
        fields = [
            'id', 'name', 'template_type', 'event_type', 'subject', 'content',
            'language', 'is_active', 'created_at', 'updated_at'
        ]
    
    def validate_content(self, value):
        """Validate template content"""
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Template content must be at least 10 characters")
        return value
    
    def validate(self, data):
        """Validate template data"""
        # Email templates must have subject
        if data.get('template_type') == 'email' and not data.get('subject'):
            raise serializers.ValidationError("Email templates must have a subject")
        
        return data


class UserNotificationPreferenceSerializer(serializers.ModelSerializer):
    """Serializer for UserNotificationPreference model"""
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = UserNotificationPreference
        fields = [
            'id', 'user', 'user_name', 'email_notifications', 'sms_notifications',
            'push_notifications', 'session_reminders', 'marketing_emails', 'updated_at'
        ]
        read_only_fields = ['user', 'updated_at']


class BulkNotificationSerializer(serializers.Serializer):
    """Serializer for bulk notification creation"""
    user_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text="List of specific user IDs to send notifications to"
    )
    user_type = serializers.ChoiceField(
        choices=[
            ('all', 'All Users'),
            ('clients', 'Clients'),
            ('specialists', 'Specialists'),
            ('companies', 'Companies')
        ],
        required=False,
        default='all'
    )
    notification_type = serializers.ChoiceField(
        choices=NotificationTemplate.TEMPLATE_TYPE_CHOICES,
        default='in_app'
    )
    event_type = serializers.CharField(max_length=30, default='custom')
    template_name = serializers.CharField(max_length=100, required=False)
    subject = serializers.CharField(max_length=200, required=False)
    content = serializers.CharField()
    language = serializers.ChoiceField(
        choices=[('en', 'English'), ('ar', 'Arabic')],
        default='en'
    )
    send_immediately = serializers.BooleanField(default=False)
    active_only = serializers.BooleanField(default=True)
    metadata = serializers.JSONField(required=False, default=dict)
    
    def validate_content(self, value):
        """Validate notification content"""
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Content must be at least 10 characters")
        return value
    
    def validate(self, data):
        """Validate bulk notification data"""
        # If specific user IDs are provided, ignore user_type filter
        if data.get('user_ids') and data.get('user_type') != 'all':
            data['user_type'] = 'all'  # Override user_type when specific IDs are provided
        
        # Email notifications must have subject
        if data.get('notification_type') == 'email' and not data.get('subject'):
            raise serializers.ValidationError("Email notifications must have a subject")
        
        return data


class EmailLogSerializer(serializers.ModelSerializer):
    """Serializer for EmailLog model"""
    
    class Meta:
        model = EmailLog
        fields = [
            'id', 'recipient_email', 'subject', 'content', 'status',
            'error_message', 'sent_at'
        ]
        read_only_fields = ['sent_at']


class NotificationStatsSerializer(serializers.Serializer):
    """Serializer for notification statistics"""
    total = serializers.IntegerField()
    unread = serializers.IntegerField()
    read = serializers.IntegerField()
    by_status = serializers.DictField()


class NotificationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating notifications"""
    
    class Meta:
        model = Notification
        fields = ['template', 'subject', 'content', 'metadata']
    
    def validate(self, data):
        """Validate notification creation data"""
        template = data.get('template')
        
        # Use template content if no custom content provided
        if not data.get('content') and template:
            data['content'] = template.content
        
        # Use template subject if no custom subject provided
        if not data.get('subject') and template and template.subject:
            data['subject'] = template.subject
        
        return data


class NotificationFilterSerializer(serializers.Serializer):
    """Serializer for notification filtering"""
    status = serializers.ChoiceField(
        choices=Notification.STATUS_CHOICES,
        required=False
    )
    event_type = serializers.CharField(max_length=30, required=False)
    is_read = serializers.BooleanField(required=False)
    date_from = serializers.DateTimeField(required=False)
    date_to = serializers.DateTimeField(required=False)
    page = serializers.IntegerField(min_value=1, default=1)
    page_size = serializers.IntegerField(min_value=1, max_value=100, default=20)

