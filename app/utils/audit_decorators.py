"""
Decorators for automatic audit logging.
"""

import functools
import logging
from flask import current_app, request
from flask_login import current_user

logger = logging.getLogger(__name__)


def audit_action(action_name, details_func=None):
    """
    Decorator to automatically log user actions for audit trail.
    
    Args:
        action_name (str): Name of the action being performed
        details_func (callable): Optional function to extract additional details
    """
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                # Execute the original function
                result = f(*args, **kwargs)
                
                # Log the action after successful execution
                if hasattr(current_app, 'audit_logger'):
                    details = None
                    if details_func:
                        try:
                            details = details_func(*args, **kwargs)
                        except Exception as e:
                            logger.warning(f"Failed to extract audit details: {str(e)}")
                    
                    current_app.audit_logger.log_user_action(action_name, details)
                
                return result
            except Exception as e:
                # Log failed actions too
                if hasattr(current_app, 'audit_logger'):
                    details = f"FAILED: {str(e)}"
                    if details_func:
                        try:
                            additional_details = details_func(*args, **kwargs)
                            details += f" | {additional_details}"
                        except:
                            pass
                    
                    current_app.audit_logger.log_user_action(f"{action_name}_FAILED", details)
                
                # Re-raise the exception
                raise
        
        return decorated_function
    return decorator


def audit_login_attempt(f):
    """Decorator for logging login attempts."""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        result = f(*args, **kwargs)
        
        # Extract username from form data
        username = request.form.get('username', 'Unknown')
        
        if hasattr(current_app, 'audit_logger'):
            # Determine if login was successful based on response
            # This is a simple heuristic - you might need to adjust based on your login logic
            success = not any(keyword in str(result).lower() for keyword in ['error', 'invalid', 'failed'])
            
            current_app.audit_logger.log_login_attempt(username, success)
        
        return result
    
    return decorated_function


def audit_logout(f):
    """Decorator for logging logout events."""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        # Capture user info before logout
        user_id = current_user.id if current_user.is_authenticated else None
        username = current_user.username if current_user.is_authenticated else 'Unknown'
        
        result = f(*args, **kwargs)
        
        if hasattr(current_app, 'audit_logger') and user_id:
            current_app.audit_logger.log_logout(user_id, username)
        
        return result
    
    return decorated_function


def audit_appointment_action(action):
    """Decorator for logging appointment-related actions."""
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            result = f(*args, **kwargs)
            
            if hasattr(current_app, 'audit_logger'):
                # Try to extract appointment ID from various sources
                appointment_id = None
                patient_id = None
                doctor_id = None
                
                # Check URL parameters
                if 'appointment_id' in kwargs:
                    appointment_id = kwargs['appointment_id']
                elif 'id' in kwargs:
                    appointment_id = kwargs['id']
                
                # Check form data
                if request.form:
                    appointment_id = appointment_id or request.form.get('appointment_id')
                    patient_id = request.form.get('patient_id')
                    doctor_id = request.form.get('doctor_id')
                
                current_app.audit_logger.log_appointment_action(
                    action, appointment_id, patient_id, doctor_id
                )
            
            return result
        
        return decorated_function
    return decorator


def audit_financial_transaction(action):
    """Decorator for logging financial transactions."""
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            result = f(*args, **kwargs)
            
            if hasattr(current_app, 'audit_logger'):
                # Try to extract transaction details
                transaction_id = None
                amount = None
                
                # Check URL parameters
                if 'transaction_id' in kwargs:
                    transaction_id = kwargs['transaction_id']
                elif 'id' in kwargs:
                    transaction_id = kwargs['id']
                
                # Check form data
                if request.form:
                    transaction_id = transaction_id or request.form.get('transaction_id')
                    amount = request.form.get('amount')
                
                current_app.audit_logger.log_financial_transaction(
                    action, transaction_id, amount
                )
            
            return result
        
        return decorated_function
    return decorator


def audit_user_management(action):
    """Decorator for logging user management actions."""
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            result = f(*args, **kwargs)
            
            if hasattr(current_app, 'audit_logger'):
                # Try to extract user details
                target_user_id = None
                target_username = None
                
                # Check URL parameters
                if 'user_id' in kwargs:
                    target_user_id = kwargs['user_id']
                elif 'id' in kwargs:
                    target_user_id = kwargs['id']
                
                # Check form data
                if request.form:
                    target_user_id = target_user_id or request.form.get('user_id')
                    target_username = request.form.get('username')
                
                current_app.audit_logger.log_user_management(
                    action, target_user_id, target_username
                )
            
            return result
        
        return decorated_function
    return decorator


def audit_medical_record_access(action):
    """Decorator for logging medical record access."""
    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            result = f(*args, **kwargs)
            
            if hasattr(current_app, 'audit_logger'):
                # Try to extract medical record details
                record_id = None
                patient_id = None
                
                # Check URL parameters
                if 'record_id' in kwargs:
                    record_id = kwargs['record_id']
                elif 'id' in kwargs:
                    record_id = kwargs['id']
                
                # Check form data
                if request.form:
                    record_id = record_id or request.form.get('record_id')
                    patient_id = request.form.get('patient_id')
                
                if record_id and patient_id:
                    current_app.audit_logger.log_medical_record_access(
                        action, record_id, patient_id
                    )
            
            return result
        
        return decorated_function
    return decorator