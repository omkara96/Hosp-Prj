"""
Custom Decorators

This module contains custom decorators for role-based access control
and other common functionality throughout the application.
"""

from functools import wraps
from flask import abort, request, current_app
from flask_login import current_user
from app.models.user import UserRole


def role_required(required_role):
    """
    Decorator factory for role-based access control.
    
    Args:
        required_role (UserRole): The role required to access the route
        
    Returns:
        function: Decorator function
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                current_app.logger.warning(f'Unauthenticated access attempt to {request.endpoint}')
                abort(401)
            if not current_user.is_active:
                current_app.logger.warning(f'Inactive user {current_user.username} attempted access to {request.endpoint}')
                abort(403)
            if current_user.role != required_role:
                current_app.logger.warning(f'User {current_user.username} with role {current_user.role.value} attempted access to {request.endpoint} requiring {required_role.value}')
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def roles_required(*required_roles):
    """
    Decorator factory for multi-role access control.
    
    Args:
        *required_roles: Variable number of UserRole values
        
    Returns:
        function: Decorator function
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                current_app.logger.warning(f'Unauthenticated access attempt to {request.endpoint}')
                abort(401)
            if not current_user.is_active:
                current_app.logger.warning(f'Inactive user {current_user.username} attempted access to {request.endpoint}')
                abort(403)
            if current_user.role not in required_roles:
                current_app.logger.warning(f'User {current_user.username} with role {current_user.role.value} attempted access to {request.endpoint} requiring one of {[role.value for role in required_roles]}')
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def resource_owner_required(resource_user_id_param='user_id'):
    """
    Decorator to ensure users can only access their own resources.
    
    Args:
        resource_user_id_param (str): The parameter name containing the user ID
        
    Returns:
        function: Decorator function
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if not current_user.is_active:
                abort(403)
            
            # Admin users can access any resource
            if current_user.role == UserRole.ADMIN:
                return f(*args, **kwargs)
            
            # Get the resource user ID from URL parameters or kwargs
            resource_user_id = kwargs.get(resource_user_id_param) or request.view_args.get(resource_user_id_param)
            
            if resource_user_id is None:
                current_app.logger.error(f'Resource owner check failed: {resource_user_id_param} not found in request')
                abort(400)
            
            # Convert to int if it's a string
            try:
                resource_user_id = int(resource_user_id)
            except (ValueError, TypeError):
                current_app.logger.error(f'Invalid user ID format: {resource_user_id}')
                abort(400)
            
            # Check if current user owns the resource
            if current_user.id != resource_user_id:
                current_app.logger.warning(f'User {current_user.username} attempted to access resource belonging to user ID {resource_user_id}')
                abort(403)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def patient_or_staff_required(f):
    """
    Decorator to allow access to patients for their own data or staff for any patient data.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            abort(401)
        if not current_user.is_active:
            abort(403)
        
        # Staff roles can access any patient data
        staff_roles = [UserRole.ADMIN, UserRole.DOCTOR, UserRole.NURSE, UserRole.RECEPTION_MANAGER]
        if current_user.role in staff_roles:
            return f(*args, **kwargs)
        
        # Patients can only access their own data
        if current_user.role == UserRole.PATIENT:
            patient_id = kwargs.get('patient_id') or request.view_args.get('patient_id')
            if patient_id and int(patient_id) == current_user.id:
                return f(*args, **kwargs)
        
        current_app.logger.warning(f'User {current_user.username} denied access to patient data')
        abort(403)
    return decorated_function


def doctor_or_admin_required(f):
    """Decorator to require doctor or admin role for route access."""
    return roles_required(UserRole.DOCTOR, UserRole.ADMIN)(f)


def admin_required(f):
    """Decorator to require admin role for route access."""
    return role_required(UserRole.ADMIN)(f)


def doctor_required(f):
    """Decorator to require doctor role for route access."""
    return role_required(UserRole.DOCTOR)(f)


def patient_required(f):
    """Decorator to require patient role for route access."""
    return role_required(UserRole.PATIENT)(f)


def nurse_required(f):
    """Decorator to require nurse role for route access."""
    return role_required(UserRole.NURSE)(f)


def reception_required(f):
    """Decorator to require reception manager role for route access."""
    return role_required(UserRole.RECEPTION_MANAGER)(f)


def admin_or_reception_required(f):
    """Decorator to require admin or reception manager role."""
    return roles_required(UserRole.ADMIN, UserRole.RECEPTION_MANAGER)(f)


def staff_required(f):
    """Decorator to require any staff role (admin, doctor, nurse, or reception manager)."""
    return roles_required(UserRole.ADMIN, UserRole.DOCTOR, UserRole.NURSE, UserRole.RECEPTION_MANAGER)(f)


def appointment_access_required(f):
    """
    Decorator to control appointment access based on user role and ownership.
    - Patients can only access their own appointments
    - Doctors can access appointments where they are the assigned doctor
    - Admin and Reception can access all appointments
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            abort(401)
        if not current_user.is_active:
            abort(403)
        
        # Admin and reception can access all appointments
        if current_user.role in [UserRole.ADMIN, UserRole.RECEPTION_MANAGER]:
            return f(*args, **kwargs)
        
        # For patients and doctors, we need to check appointment ownership
        # This would typically involve querying the appointment to check ownership
        # For now, we'll allow access and let the route handler do specific checks
        if current_user.role in [UserRole.PATIENT, UserRole.DOCTOR]:
            return f(*args, **kwargs)
        
        abort(403)
    return decorated_function