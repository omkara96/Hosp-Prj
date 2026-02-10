"""
Security Utilities

This module contains security-related utilities including
rate limiting, session management, and security headers.
"""

import time
from collections import defaultdict, deque
from datetime import datetime, timedelta
from functools import wraps
from flask import request, abort, current_app, session, g
from flask_login import current_user


class RateLimiter:
    """Simple in-memory rate limiter for login attempts."""
    
    def __init__(self):
        self.attempts = defaultdict(deque)
        self.blocked_ips = {}
    
    def is_rate_limited(self, identifier, max_attempts=None, window_minutes=None, block_minutes=None):
        """
        Check if an identifier (IP address) is rate limited.
        
        Args:
            identifier (str): IP address or user identifier
            max_attempts (int, optional): Maximum attempts allowed in window
            window_minutes (int, optional): Time window in minutes
            block_minutes (int, optional): Block duration in minutes after exceeding limit
            
        Returns:
            bool: True if rate limited, False otherwise
        """
        # Use configuration defaults if not provided
        if max_attempts is None:
            max_attempts = current_app.config.get('MAX_LOGIN_ATTEMPTS', 5)
        if window_minutes is None:
            window_minutes = current_app.config.get('LOGIN_ATTEMPT_WINDOW', 15)
        if block_minutes is None:
            block_minutes = current_app.config.get('LOGIN_BLOCK_DURATION', 30)
        
        now = time.time()
        window_seconds = window_minutes * 60
        block_seconds = block_minutes * 60
        
        # Check if currently blocked
        if identifier in self.blocked_ips:
            if now - self.blocked_ips[identifier] < block_seconds:
                return True
            else:
                # Block period expired, remove from blocked list
                del self.blocked_ips[identifier]
        
        # Clean old attempts outside the window
        attempts = self.attempts[identifier]
        while attempts and now - attempts[0] > window_seconds:
            attempts.popleft()
        
        # Check if exceeded max attempts
        if len(attempts) >= max_attempts:
            self.blocked_ips[identifier] = now
            current_app.logger.warning(f'Rate limit exceeded for {identifier}. Blocked for {block_minutes} minutes.')
            return True
        
        return False
    
    def record_attempt(self, identifier):
        """Record a failed login attempt."""
        self.attempts[identifier].append(time.time())
    
    def clear_attempts(self, identifier):
        """Clear attempts for an identifier (on successful login)."""
        if identifier in self.attempts:
            del self.attempts[identifier]
        if identifier in self.blocked_ips:
            del self.blocked_ips[identifier]


# Global rate limiter instance
rate_limiter = RateLimiter()


def rate_limit_login(f):
    """
    Decorator to apply rate limiting to login routes.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
        
        if rate_limiter.is_rate_limited(client_ip):
            current_app.logger.warning(f'Rate limited login attempt from {client_ip}')
            abort(429)  # Too Many Requests
        
        return f(*args, **kwargs)
    return decorated_function


def record_failed_login(identifier=None):
    """Record a failed login attempt."""
    if identifier is None:
        identifier = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
    rate_limiter.record_attempt(identifier)


def clear_login_attempts(identifier=None):
    """Clear login attempts for successful login."""
    if identifier is None:
        identifier = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
    rate_limiter.clear_attempts(identifier)


def setup_session_security():
    """Setup secure session configuration."""
    @current_app.before_request
    def before_request():
        # Skip session validation for auth routes to avoid recursion
        if request.endpoint and request.endpoint.startswith('auth.'):
            return
            
        # Block patient access attempts - redirect to staff interfaces
        if request.endpoint and request.endpoint.startswith('patient.'):
            current_app.logger.warning(f'Patient route access blocked: {request.endpoint} from {request.remote_addr}')
            log_security_event('patient_access_blocked', f'Attempted access to {request.endpoint}')
            # Redirect to reception dashboard for patient management
            from flask import redirect, url_for, flash
            flash('Patient access is disabled. Please contact reception for assistance.', 'warning')
            return redirect(url_for('reception.dashboard'))
            
        # Set security headers
        g.security_headers = {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; font-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:;"
        }
    
    @current_app.after_request
    def after_request(response):
        # Apply security headers
        if hasattr(g, 'security_headers'):
            for header, value in g.security_headers.items():
                response.headers[header] = value
        
        return response


def validate_session():
    """Validate current session for security."""
    if current_user.is_authenticated:
        # Check if user account is still active
        if not current_user.is_active:
            current_app.logger.warning(f'Inactive user {current_user.username} attempted to access system')
            return False
        
        # Check session timeout
        if session.permanent:
            last_activity = session.get('_last_activity')
            if last_activity:
                last_activity_time = datetime.fromisoformat(last_activity)
                if (datetime.utcnow() - last_activity_time).seconds > current_app.config.get('PERMANENT_SESSION_LIFETIME', 3600):
                    current_app.logger.info(f'Session expired for user {current_user.username}')
                    return False
        
        # Update last activity
        session['_last_activity'] = datetime.utcnow().isoformat()
    
    return True


def secure_headers(f):
    """Decorator to add security headers to responses."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        response = f(*args, **kwargs)
        
        # Add security headers
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        
        if current_app.config.get('SESSION_COOKIE_SECURE'):
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        
        return response
    return decorated_function


def log_security_event(event_type, details=None, user_id=None):
    """
    Log security-related events for audit purposes.
    
    Args:
        event_type (str): Type of security event
        details (str, optional): Additional details
        user_id (int, optional): User ID if applicable
    """
    client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
    user_agent = request.headers.get('User-Agent', 'Unknown')
    
    log_entry = {
        'timestamp': datetime.utcnow().isoformat(),
        'event_type': event_type,
        'client_ip': client_ip,
        'user_agent': user_agent,
        'user_id': user_id,
        'details': details
    }
    
    current_app.logger.info(f'Security Event: {log_entry}')


def check_password_strength(password):
    """
    Check password strength and return validation results.
    
    Args:
        password (str): Password to validate
        
    Returns:
        dict: Validation results with 'valid' boolean and 'messages' list
    """
    messages = []
    
    if len(password) < 8:
        messages.append('Password must be at least 8 characters long')
    
    if not any(c.isupper() for c in password):
        messages.append('Password must contain at least one uppercase letter')
    
    if not any(c.islower() for c in password):
        messages.append('Password must contain at least one lowercase letter')
    
    if not any(c.isdigit() for c in password):
        messages.append('Password must contain at least one number')
    
    if not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in password):
        messages.append('Password must contain at least one special character')
    
    return {
        'valid': len(messages) == 0,
        'messages': messages
    }