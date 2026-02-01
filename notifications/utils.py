import smtplib
import logging
import requests
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from django.conf import settings
from django.template import Template, Context
from django.core.mail import send_mail, EmailMultiAlternatives
from django.utils import timezone
from .models import EmailLog, NotificationTemplate

logger = logging.getLogger(__name__)


def send_email_notification(user, template, context=None):
    """
    إرسال إشعار عبر البريد الإلكتروني
    """
    try:
        if context is None:
            context = {}
        
        # Add user data to context
        context.update({
            'user': user,
            'user_name': user.get_full_name(),
            'user_email': user.email,
        })
        
        # Render template content
        subject_template = Template(template.subject or 'Notification from PsyAI Platform')
        content_template = Template(template.content)
        
        rendered_subject = subject_template.render(Context(context))
        rendered_content = content_template.render(Context(context))
        
        # Send email
        try:
            msg = EmailMultiAlternatives(
                subject=rendered_subject,
                body=rendered_content,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@psyai.com'),
                to=[user.email]
            )
            
            # Add HTML content if template supports it
            if template.template_type == 'email':
                html_content = f"""
                <html>
                <body>
                    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                        <h2 style="color: #333;">PsyAI Platform</h2>
                        <div style="background-color: #f9f9f9; padding: 20px; border-radius: 5px;">
                            """ + rendered_content.replace('\n', '<br>') + """
                        </div>
                        <p style="color: #666; font-size: 12px; margin-top: 20px;">
                            This email was sent from PsyAI Platform. If you have any questions, please contact our support team.
                        </p>
                    </div>
                </body>
                </html>
                """
                msg.attach_alternative(html_content, "text/html")
            
            msg.send()
            
            # Log successful email
            EmailLog.objects.create(
                recipient_email=user.email,
                subject=rendered_subject,
                content=rendered_content,
                status='sent'
            )
            
            logger.info(f"Email sent successfully to {user.email}")
            
            return {
                'success': True,
                'message': 'Email sent successfully'
            }
            
        except Exception as e:
            # Log failed email
            EmailLog.objects.create(
                recipient_email=user.email,
                subject=rendered_subject,
                content=rendered_content,
                status='failed',
                error_message=str(e)
            )
            
            logger.error(f"Failed to send email to {user.email}: {str(e)}")
            
            return {
                'success': False,
                'error': f'Failed to send email: {str(e)}'
            }
            
    except Exception as e:
        logger.error(f"Email notification error: {str(e)}")
        return {
            'success': False,
            'error': f'Email processing failed: {str(e)}'
        }


def send_sms_notification(phone_number, message):
    """
    إرسال إشعار عبر SMS
    """
    try:
        # Configure SMS service (example with Twilio)
        twilio_account_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', '')
        twilio_auth_token = getattr(settings, 'TWILIO_AUTH_TOKEN', '')
        twilio_phone_number = getattr(settings, 'TWILIO_PHONE_NUMBER', '')
        
        if not all([twilio_account_sid, twilio_auth_token, twilio_phone_number]):
            logger.warning("Twilio credentials not configured")
            return {
                'success': False,
                'error': 'SMS service not configured'
            }
        
        # Twilio API endpoint
        url = f"https://api.twilio.com/2010-04-01/Accounts/{twilio_account_sid}/Messages.json"
        
        # Prepare SMS data
        data = {
            'From': twilio_phone_number,
            'To': phone_number,
            'Body': message
        }
        
        # Send SMS
        response = requests.post(
            url,
            data=data,
            auth=(twilio_account_sid, twilio_auth_token)
        )
        
        if response.status_code == 201:
            logger.info(f"SMS sent successfully to {phone_number}")
            return {
                'success': True,
                'message': 'SMS sent successfully',
                'sid': response.json().get('sid')
            }
        else:
            logger.error(f"Failed to send SMS to {phone_number}: {response.text}")
            return {
                'success': False,
                'error': f'SMS sending failed: {response.text}'
            }
            
    except Exception as e:
        logger.error(f"SMS notification error: {str(e)}")
        return {
            'success': False,
            'error': f'SMS processing failed: {str(e)}'
        }


def send_push_notification(user, title, body, data=None):
    """
    إرسال push notification
    """
    try:
        # Configure Firebase Cloud Messaging
        fcm_server_key = getattr(settings, 'FCM_SERVER_KEY', '')
        
        if not fcm_server_key:
            logger.warning("FCM server key not configured")
            return {
                'success': False,
                'error': 'Push notification service not configured'
            }
        
        # Get user's FCM token (you need to store this when user registers for push notifications)
        fcm_token = getattr(user, 'fcm_token', None)
        
        if not fcm_token:
            logger.warning(f"No FCM token found for user {user.id}")
            return {
                'success': False,
                'error': 'User not registered for push notifications'
            }
        
        # FCM API endpoint
        url = "https://fcm.googleapis.com/fcm/send"
        
        # Prepare notification data
        payload = {
            'to': fcm_token,
            'notification': {
                'title': title,
                'body': body,
                'icon': 'ic_notification',
                'sound': 'default'
            },
            'data': data or {}
        }
        
        headers = {
            'Authorization': f'key={fcm_server_key}',
            'Content-Type': 'application/json'
        }
        
        # Send push notification
        response = requests.post(
            url,
            data=json.dumps(payload),
            headers=headers
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success', 0) > 0:
                logger.info(f"Push notification sent successfully to user {user.id}")
                return {
                    'success': True,
                    'message': 'Push notification sent successfully'
                }
            else:
                logger.error(f"Push notification failed for user {user.id}: {result}")
                return {
                    'success': False,
                    'error': f'Push notification failed: {result.get("results", [{}])[0].get("error", "Unknown error")}'
                }
        else:
            logger.error(f"FCM API error: {response.text}")
            return {
                'success': False,
                'error': f'FCM API error: {response.text}'
            }
            
    except Exception as e:
        logger.error(f"Push notification error: {str(e)}")
        return {
            'success': False,
            'error': f'Push notification processing failed: {str(e)}'
        }


def send_whatsapp_notification(phone_number, message):
    """
    إرسال إشعار عبر WhatsApp (using WhatsApp Business API)
    """
    try:
        # Configure WhatsApp Business API
        whatsapp_token = getattr(settings, 'WHATSAPP_ACCESS_TOKEN', '')
        whatsapp_phone_id = getattr(settings, 'WHATSAPP_PHONE_NUMBER_ID', '')
        
        if not all([whatsapp_token, whatsapp_phone_id]):
            logger.warning("WhatsApp API credentials not configured")
            return {
                'success': False,
                'error': 'WhatsApp service not configured'
            }
        
        # WhatsApp API endpoint
        url = f"https://graph.facebook.com/v17.0/{whatsapp_phone_id}/messages"
        
        # Prepare message data
        data = {
            'messaging_product': 'whatsapp',
            'to': phone_number,
            'type': 'text',
            'text': {
                'body': message
            }
        }
        
        headers = {
            'Authorization': f'Bearer {whatsapp_token}',
            'Content-Type': 'application/json'
        }
        
        # Send WhatsApp message
        response = requests.post(
            url,
            data=json.dumps(data),
            headers=headers
        )
        
        if response.status_code == 200:
            logger.info(f"WhatsApp message sent successfully to {phone_number}")
            return {
                'success': True,
                'message': 'WhatsApp message sent successfully',
                'message_id': response.json().get('messages', [{}])[0].get('id')
            }
        else:
            logger.error(f"Failed to send WhatsApp message to {phone_number}: {response.text}")
            return {
                'success': False,
                'error': f'WhatsApp sending failed: {response.text}'
            }
            
    except Exception as e:
        logger.error(f"WhatsApp notification error: {str(e)}")
        return {
            'success': False,
            'error': f'WhatsApp processing failed: {str(e)}'
        }


def create_notification_from_template(user, event_type, context=None, language='en'):
    """
    إنشاء إشعار من قالب موجود
    """
    try:
        from .models import Notification
        
        # Get template
        template = NotificationTemplate.objects.filter(
            event_type=event_type,
            language=language,
            is_active=True
        ).first()
        
        if not template:
            logger.warning(f"No template found for event_type: {event_type}, language: {language}")
            return None
        
        if context is None:
            context = {}
        
        # Add user data to context
        context.update({
            'user': user,
            'user_name': user.get_full_name(),
            'user_email': user.email,
        })
        
        # Render content
        content_template = Template(template.content)
        rendered_content = content_template.render(Context(context))
        
        subject = template.subject
        if subject:
            subject_template = Template(subject)
            subject = subject_template.render(Context(context))
        
        # Create notification
        notification = Notification.objects.create(
            recipient=user,
            template=template,
            subject=subject,
            content=rendered_content,
            metadata=context
        )
        
        logger.info(f"Notification created for user {user.id} with template {template.name}")
        return notification
        
    except Exception as e:
        logger.error(f"Failed to create notification from template: {str(e)}")
        return None


def send_notification_by_type(notification, notification_type=None):
    """
    إرسال إشعار حسب النوع المحدد
    """
    try:
        if notification_type is None:
            notification_type = notification.template.template_type
        
        user = notification.recipient
        
        # Check user preferences
        if hasattr(user, 'notification_preferences'):
            prefs = user.notification_preferences
            
            if notification_type == 'email' and not prefs.email_notifications:
                return {'success': False, 'error': 'User disabled email notifications'}
            elif notification_type == 'sms' and not prefs.sms_notifications:
                return {'success': False, 'error': 'User disabled SMS notifications'}
            elif notification_type == 'push' and not prefs.push_notifications:
                return {'success': False, 'error': 'User disabled push notifications'}
        
        # Send notification based on type
        if notification_type == 'email':
            result = send_email_notification(user, notification.template, {'content': notification.content})
        elif notification_type == 'sms':
            result = send_sms_notification(user.phone_number, notification.content)
        elif notification_type == 'push':
            result = send_push_notification(user, notification.subject, notification.content)
        elif notification_type == 'whatsapp':
            result = send_whatsapp_notification(user.phone_number, notification.content)
        else:
            # In-app notification - just mark as sent
            notification.status = 'sent'
            notification.sent_at = timezone.now()
            notification.save()
            return {'success': True, 'message': 'In-app notification marked as sent'}
        
        # Update notification status
        if result.get('success'):
            notification.status = 'sent'
            notification.sent_at = timezone.now()
        else:
            notification.status = 'failed'
        
        notification.save()
        return result
        
    except Exception as e:
        logger.error(f"Failed to send notification {notification.id}: {str(e)}")
        notification.status = 'failed'
        notification.save()
        return {'success': False, 'error': str(e)}


def validate_phone_number(phone_number):
    """
    التحقق من صحة رقم الهاتف
    """
    import re
    
    # Remove all non-digit characters
    cleaned_number = re.sub(r'\D', '', phone_number)
    
    # Check if it's a valid international format
    if len(cleaned_number) >= 10 and len(cleaned_number) <= 15:
        return True, f"+{cleaned_number}"
    else:
        return False, "Invalid phone number format"


def get_notification_templates_by_language(language='en'):
    """
    الحصول على قوالب الإشعارات حسب اللغة
    """
    return NotificationTemplate.objects.filter(
        language=language,
        is_active=True
    ).order_by('event_type', 'template_type')

