from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.conf import settings
import jwt
import logging

User = get_user_model()
logger = logging.getLogger(__name__)


class CustomJWTAuthentication(JWTAuthentication):
    """
    Custom JWT Authentication with enhanced security features.
    """
    
    def authenticate(self, request):
        """
        Authenticate the request and return a two-tuple of (user, token).
        """
        header = self.get_header(request)
        if header is None:
            return None

        raw_token = self.get_raw_token(header)
        if raw_token is None:
            return None

        validated_token = self.get_validated_token(raw_token)
        user = self.get_user(validated_token)
        
        # Additional security checks
        if not user.is_active:
            raise AuthenticationFailed(_('User account is disabled.'))
        
        # Log successful authentication
        logger.info(f"User {user.username} authenticated successfully")
        
        return (user, validated_token)

    def get_user(self, validated_token):
        """
        Get user from validated token with additional checks.
        """
        try:
            user_id = validated_token['user_id']
        except KeyError:
            raise InvalidToken(_('Token contained no recognizable user identification'))

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise AuthenticationFailed(_('User not found'))

        if not user.is_active:
            raise AuthenticationFailed(_('User is inactive'))

        return user


class APIKeyAuthentication(BaseAuthentication):
    """
    API Key authentication for external integrations.
    """
    
    def authenticate(self, request):
        api_key = request.META.get('HTTP_X_API_KEY')
        if not api_key:
            return None
        
        # Validate API key (implement your logic here)
        user = self.get_user_from_api_key(api_key)
        if user:
            return (user, None)
        
        return None
    
    def get_user_from_api_key(self, api_key):
        """
        Get user from API key. Implement your API key validation logic here.
        """
        # This is a placeholder - implement actual API key validation
        try:
            # You might store API keys in a separate model
            # For now, we'll just return None
            return None
        except:
            return None


class SessionAuthentication(BaseAuthentication):
    """
    Session-based authentication for web interface.
    """
    
    def authenticate(self, request):
        """
        Returns a `User` if the request session currently has a logged in user.
        Otherwise returns `None`.
        """
        # Get the session-based user for the underlying HttpRequest
        user = getattr(request._request, 'user', None)

        # Unauthenticated, CSRF validation not required
        if not user or not user.is_active:
            return None

        # CSRF passed with authenticated user
        return (user, None)


class TokenManager:
    """
    Manager for handling token operations.
    """
    
    @staticmethod
    def create_tokens_for_user(user):
        """
        Create access and refresh tokens for a user.
        """
        refresh = RefreshToken.for_user(user)
        access = refresh.access_token
        
        # Add custom claims
        access['user_type'] = user.user_type
        access['is_verified'] = user.is_verified
        
        return {
            'access': str(access),
            'refresh': str(refresh),
            'access_expires': access['exp'],
            'refresh_expires': refresh['exp']
        }
    
    @staticmethod
    def refresh_access_token(refresh_token):
        """
        Refresh access token using refresh token.
        """
        try:
            refresh = RefreshToken(refresh_token)
            access = refresh.access_token
            
            # Add custom claims
            user = User.objects.get(id=refresh['user_id'])
            access['user_type'] = user.user_type
            access['is_verified'] = user.is_verified
            
            return {
                'access': str(access),
                'access_expires': access['exp']
            }
        except TokenError as e:
            raise AuthenticationFailed(f'Invalid refresh token: {str(e)}')
    
    @staticmethod
    def revoke_token(token):
        """
        Revoke a token (add to blacklist).
        """
        try:
            refresh = RefreshToken(token)
            refresh.blacklist()
            return True
        except TokenError:
            return False
    
    @staticmethod
    def validate_token(token):
        """
        Validate a token and return user info.
        """
        try:
            access_token = AccessToken(token)
            user_id = access_token['user_id']
            user = User.objects.get(id=user_id)
            
            return {
                'valid': True,
                'user': user,
                'expires': access_token['exp']
            }
        except (TokenError, User.DoesNotExist):
            return {'valid': False}


class AuthenticationMiddleware:
    """
    Middleware for additional authentication processing.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Process authentication before view
        self.process_authentication(request)
        
        response = self.get_response(request)
        
        # Process authentication after view
        self.process_response(request, response)
        
        return response
    
    def process_authentication(self, request):
        """
        Process authentication before view execution.
        """
        # Log authentication attempts
        if hasattr(request, 'user') and request.user.is_authenticated:
            logger.info(f"Authenticated request from user: {request.user.username}")
    
    def process_response(self, request, response):
        """
        Process response after view execution.
        """
        # Add security headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        
        return response


class TwoFactorAuthentication:
    """
    Two-factor authentication helper.
    """
    
    @staticmethod
    def generate_2fa_code(user):
        """
        Generate 2FA code for user.
        """
        import random
        import string
        
        code = ''.join(random.choices(string.digits, k=6))
        
        # Store code in cache or database with expiration
        from django.core.cache import cache
        cache.set(f'2fa_code_{user.id}', code, timeout=300)  # 5 minutes
        
        return code
    
    @staticmethod
    def verify_2fa_code(user, code):
        """
        Verify 2FA code for user.
        """
        from django.core.cache import cache
        stored_code = cache.get(f'2fa_code_{user.id}')
        
        if stored_code and stored_code == code:
            cache.delete(f'2fa_code_{user.id}')
            return True
        
        return False
    
    @staticmethod
    def send_2fa_code(user, code):
        """
        Send 2FA code to user via SMS or email.
        """
        # Implement SMS/email sending logic
        from notifications.utils import send_sms_notification, send_email_notification
        
        message = f"Your PsyAI verification code is: {code}"
        
        if user.phone:
            send_sms_notification(user.phone, message)
        
        if user.email:
            send_email_notification(
                user.email,
                "PsyAI Verification Code",
                message
            )


class SecurityLogger:
    """
    Security event logger.
    """
    
    @staticmethod
    def log_login_attempt(user, success, ip_address, user_agent):
        """
        Log login attempt.
        """
        logger.info(f"Login attempt - User: {user.username if user else 'Unknown'}, "
                   f"Success: {success}, IP: {ip_address}, UA: {user_agent}")
    
    @staticmethod
    def log_password_change(user, ip_address):
        """
        Log password change.
        """
        logger.info(f"Password changed - User: {user.username}, IP: {ip_address}")
    
    @staticmethod
    def log_suspicious_activity(user, activity, ip_address):
        """
        Log suspicious activity.
        """
        logger.warning(f"Suspicious activity - User: {user.username if user else 'Unknown'}, "
                      f"Activity: {activity}, IP: {ip_address}")


class RateLimiter:
    """
    Rate limiting for authentication attempts.
    """
    
    @staticmethod
    def check_rate_limit(identifier, max_attempts=5, window=300):
        """
        Check if identifier has exceeded rate limit.
        """
        from django.core.cache import cache
        
        key = f'rate_limit_{identifier}'
        attempts = cache.get(key, 0)
        
        if attempts >= max_attempts:
            return False
        
        cache.set(key, attempts + 1, timeout=window)
        return True
    
    @staticmethod
    def reset_rate_limit(identifier):
        """
        Reset rate limit for identifier.
        """
        from django.core.cache import cache
        cache.delete(f'rate_limit_{identifier}')


def get_client_ip(request):
    """
    Get client IP address from request.
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_user_agent(request):
    """
    Get user agent from request.
    """
    return request.META.get('HTTP_USER_AGENT', '')


# Custom authentication backends
class EmailBackend:
    """
    Authenticate using email instead of username.
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            user = User.objects.get(email=username)
            if user.check_password(password):
                return user
        except User.DoesNotExist:
            return None
    
    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None


class PhoneBackend:
    """
    Authenticate using phone number.
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            user = User.objects.get(phone=username)
            if user.check_password(password):
                return user
        except User.DoesNotExist:
            return None
    
    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None

