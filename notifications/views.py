from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction
from django.db.models import Q
import logging

from .models import Notification, NotificationTemplate, UserNotificationPreference, EmailLog
from .serializers import (
    NotificationSerializer, NotificationTemplateSerializer, 
    UserNotificationPreferenceSerializer, BulkNotificationSerializer
)
from .utils import send_email_notification, send_sms_notification, send_push_notification

User = get_user_model()
logger = logging.getLogger(__name__)


class NotificationViewSet(viewsets.ModelViewSet):
    """ViewSet لإدارة الإشعارات"""
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user).order_by('-created_at')
    
    def perform_create(self, serializer):
        serializer.save(recipient=self.request.user)
    
    @action(detail=False, methods=['get'])
    def unread(self, request):
        """Get unread notifications for the current user"""
        unread_notifications = self.get_queryset().filter(read_at__isnull=True)
        serializer = self.get_serializer(unread_notifications, many=True)
        return Response({
            'count': unread_notifications.count(),
            'notifications': serializer.data
        })
    
    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all notifications as read for the current user"""
        updated_count = self.get_queryset().filter(read_at__isnull=True).update(
            read_at=timezone.now()
        )
        return Response({
            'message': f'{updated_count} notifications marked as read',
            'updated_count': updated_count
        })
    
    @action(detail=False, methods=['delete'])
    def clear_all(self, request):
        """Clear all notifications for the current user"""
        deleted_count = self.get_queryset().count()
        self.get_queryset().delete()
        return Response({
            'message': f'{deleted_count} notifications cleared',
            'deleted_count': deleted_count
        })
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get notification statistics for the current user"""
        queryset = self.get_queryset()
        stats = {
            'total': queryset.count(),
            'unread': queryset.filter(read_at__isnull=True).count(),
            'read': queryset.filter(read_at__isnull=False).count(),
            'by_status': {}
        }
        
        # Count by status
        for status_choice in Notification.STATUS_CHOICES:
            status_key = status_choice[0]
            stats['by_status'][status_key] = queryset.filter(status=status_key).count()
        
        return Response(stats)


class MarkNotificationAsReadView(APIView):
    """تحديد الإشعار كمقروء"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, notification_id=None):
        """Mark a specific notification as read"""
        try:
            notification = Notification.objects.get(
                id=notification_id, 
                recipient=request.user
            )
            
            if notification.read_at is None:
                notification.read_at = timezone.now()
                notification.save()
                
                return Response({
                    'message': 'Notification marked as read',
                    'notification': NotificationSerializer(notification).data
                })
            else:
                return Response({
                    'message': 'Notification already read',
                    'notification': NotificationSerializer(notification).data
                })
                
        except Notification.DoesNotExist:
            return Response(
                {'error': 'Notification not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
    
    def delete(self, request, notification_id=None):
        """Delete a specific notification"""
        try:
            notification = Notification.objects.get(
                id=notification_id, 
                recipient=request.user
            )
            notification.delete()
            
            return Response({
                'message': 'Notification deleted successfully'
            })
            
        except Notification.DoesNotExist:
            return Response(
                {'error': 'Notification not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )


class NotificationPreferencesView(APIView):
    """إدارة تفضيلات الإشعارات"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get user notification preferences"""
        try:
            preferences = UserNotificationPreference.objects.get(user=request.user)
            serializer = UserNotificationPreferenceSerializer(preferences)
            return Response(serializer.data)
        except UserNotificationPreference.DoesNotExist:
            # Create default preferences
            preferences = UserNotificationPreference.objects.create(user=request.user)
            serializer = UserNotificationPreferenceSerializer(preferences)
            return Response(serializer.data)
    
    def put(self, request):
        """Update user notification preferences"""
        try:
            preferences = UserNotificationPreference.objects.get(user=request.user)
        except UserNotificationPreference.DoesNotExist:
            preferences = UserNotificationPreference.objects.create(user=request.user)
        
        serializer = UserNotificationPreferenceSerializer(
            preferences, 
            data=request.data, 
            partial=True
        )
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                'message': 'Notification preferences updated successfully',
                'preferences': serializer.data
            })
        else:
            return Response(
                serializer.errors, 
                status=status.HTTP_400_BAD_REQUEST
            )


class BulkNotificationView(APIView):
    """إرسال الإشعارات بشكل جماعي"""
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        """Send bulk notifications to multiple users"""
        serializer = BulkNotificationSerializer(data=request.data)
        
        if serializer.is_valid():
            data = serializer.validated_data
            
            # Get target users
            users = self.get_target_users(data)
            
            if not users:
                return Response(
                    {'error': 'No users found matching the criteria'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get or create template
            template = self.get_or_create_template(data)
            
            # Create notifications
            notifications_created = []
            failed_notifications = []
            
            with transaction.atomic():
                for user in users:
                    try:
                        notification = Notification.objects.create(
                            recipient=user,
                            template=template,
                            subject=data.get('subject', template.subject),
                            content=data.get('content', template.content),
                            metadata=data.get('metadata', {})
                        )
                        notifications_created.append(notification)
                        
                        # Send notification based on type
                        if data.get('send_immediately', False):
                            self.send_notification(notification, data.get('notification_type'))
                            
                    except Exception as e:
                        logger.error(f"Failed to create notification for user {user.id}: {str(e)}")
                        failed_notifications.append({
                            'user_id': user.id,
                            'error': str(e)
                        })
            
            return Response({
                'message': f'Bulk notification completed',
                'created_count': len(notifications_created),
                'failed_count': len(failed_notifications),
                'failed_notifications': failed_notifications
            })
        
        else:
            return Response(
                serializer.errors, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def get_target_users(self, data):
        """Get target users based on criteria"""
        queryset = User.objects.all()
        
        # Filter by user IDs if provided
        if data.get('user_ids'):
            queryset = queryset.filter(id__in=data['user_ids'])
        
        # Filter by user type
        if data.get('user_type'):
            if data['user_type'] == 'clients':
                queryset = queryset.filter(user_type='client')
            elif data['user_type'] == 'specialists':
                queryset = queryset.filter(user_type='specialist')
            elif data['user_type'] == 'companies':
                queryset = queryset.filter(user_type='company')
        
        # Filter by active status
        if data.get('active_only', True):
            queryset = queryset.filter(is_active=True)
        
        return queryset
    
    def get_or_create_template(self, data):
        """Get or create notification template"""
        template_data = {
            'name': data.get('template_name', 'Bulk Notification'),
            'template_type': data.get('notification_type', 'in_app'),
            'event_type': data.get('event_type', 'custom'),
            'subject': data.get('subject', ''),
            'content': data.get('content', ''),
            'language': data.get('language', 'en')
        }
        
        template, created = NotificationTemplate.objects.get_or_create(
            template_type=template_data['template_type'],
            event_type=template_data['event_type'],
            language=template_data['language'],
            defaults=template_data
        )
        
        return template
    
    def send_notification(self, notification, notification_type):
        """Send notification immediately"""
        try:
            if notification_type == 'email':
                result = send_email_notification(
                    notification.recipient,
                    notification.template,
                    {'content': notification.content}
                )
            elif notification_type == 'sms':
                result = send_sms_notification(
                    notification.recipient.phone_number,
                    notification.content
                )
            elif notification_type == 'push':
                result = send_push_notification(
                    notification.recipient,
                    notification.subject,
                    notification.content
                )
            else:
                # In-app notification - just mark as sent
                notification.status = 'sent'
                notification.sent_at = timezone.now()
                notification.save()
                return
            
            if result.get('success'):
                notification.status = 'sent'
                notification.sent_at = timezone.now()
            else:
                notification.status = 'failed'
            
            notification.save()
            
        except Exception as e:
            logger.error(f"Failed to send notification {notification.id}: {str(e)}")
            notification.status = 'failed'
            notification.save()


class NotificationTemplateViewSet(viewsets.ModelViewSet):
    """ViewSet لإدارة قوالب الإشعارات (للمديرين فقط)"""
    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer
    permission_classes = [IsAdminUser]
    
    @action(detail=False, methods=['get'])
    def by_event_type(self, request):
        """Get templates by event type"""
        event_type = request.query_params.get('event_type')
        if event_type:
            templates = self.queryset.filter(event_type=event_type)
            serializer = self.get_serializer(templates, many=True)
            return Response(serializer.data)
        else:
            return Response(
                {'error': 'event_type parameter is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
