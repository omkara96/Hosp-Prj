"""
Authentication Blueprint Routes

This module contains authentication-related routes including
login, logout, registration, and password management.
"""

from flask import render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_user, logout_user, current_user
from app.auth import bp
from app.auth.forms import LoginForm, RegistrationForm, ResetPasswordRequestForm, ResetPasswordForm
from app.models.user import User, UserRole, Doctor, Patient
from app.services.user_creation import UserCreationService
from app.utils.security import rate_limit_login, record_failed_login, clear_login_attempts, log_security_event
from app.utils.audit_decorators import audit_login_attempt, audit_logout
from app import db


@bp.route('/login', methods=['GET', 'POST'])
@rate_limit_login
@audit_login_attempt
def login():
    """User login route with rate limiting."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        
        if user is None or not user.check_password(form.password.data):
            record_failed_login()
            log_security_event('failed_login', f'Invalid credentials for username: {form.username.data}')
            
            # Log to audit trail
            if hasattr(current_app, 'audit_logger'):
                current_app.audit_logger.log_login_attempt(form.username.data, success=False, reason='Invalid credentials')
            
            flash('Invalid username or password', 'danger')
            return redirect(url_for('auth.login'))
        
        # Check if user is a patient - patients can no longer login
        if user.role.value == 'PATIENT':
            record_failed_login()
            log_security_event('patient_login_blocked', f'Patient login attempt blocked: {user.username}', user.id)
            
            # Log to audit trail
            if hasattr(current_app, 'audit_logger'):
                current_app.audit_logger.log_login_attempt(user.username, success=False, reason='Patient login disabled')
            
            flash('Patient login is disabled. Please contact reception for assistance with appointments and medical records.', 'warning')
            return redirect(url_for('auth.login'))
        
        if not user.is_active:
            record_failed_login()
            log_security_event('inactive_user_login', f'Inactive user login attempt: {user.username}', user.id)
            
            # Log to audit trail
            if hasattr(current_app, 'audit_logger'):
                current_app.audit_logger.log_login_attempt(user.username, success=False, reason='Account deactivated')
            
            return redirect(url_for('auth.account_disabled'))
        
        # Check approval status
        if not user.can_login():
            record_failed_login()
            
            if user.approval_status.value == 'PENDING':
                log_security_event('pending_user_login', f'Pending user login attempt: {user.username}', user.id)
                
                if hasattr(current_app, 'audit_logger'):
                    current_app.audit_logger.log_login_attempt(user.username, success=False, reason='Account pending approval')
                
                return redirect(url_for('auth.pending_approval'))
            elif user.approval_status.value == 'REJECTED':
                log_security_event('rejected_user_login', f'Rejected user login attempt: {user.username}', user.id)
                
                if hasattr(current_app, 'audit_logger'):
                    current_app.audit_logger.log_login_attempt(user.username, success=False, reason='Account rejected')
                
                return redirect(url_for('auth.account_rejected'))
            else:
                log_security_event('unapproved_user_login', f'Unapproved user login attempt: {user.username}', user.id)
                
                if hasattr(current_app, 'audit_logger'):
                    current_app.audit_logger.log_login_attempt(user.username, success=False, reason='Account not approved')
                
                flash('Your account is not approved for login. Please contact an administrator.', 'warning')
            
            return redirect(url_for('auth.login'))
        
        # Successful login
        clear_login_attempts()
        login_user(user, remember=form.remember_me.data)
        log_security_event('successful_login', f'User logged in: {user.username}', user.id)
        
        # Log to audit trail
        if hasattr(current_app, 'audit_logger'):
            current_app.audit_logger.log_login_attempt(user.username, success=True)
        
        # Redirect to next page or appropriate dashboard
        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('main.dashboard')
        
        flash(f'Welcome back, {user.username}!', 'success')
        return redirect(next_page)
    
    return render_template('auth/login.html', title='Sign In', form=form)


@bp.route('/logout')
@audit_logout
def logout():
    """User logout route."""
    if current_user.is_authenticated:
        username = current_user.username
        user_id = current_user.id
        
        log_security_event('logout', f'User logged out: {username}', user_id)
        
        # Log to audit trail
        if hasattr(current_app, 'audit_logger'):
            current_app.audit_logger.log_logout(user_id, username)
        
        flash('You have been logged out successfully.', 'info')
        logout_user()
    return redirect(url_for('main.index'))


@bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration route."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        try:
            # Block patient registration - patients are now managed by staff
            role = UserRole(form.role.data)
            if role == UserRole.PATIENT:
                log_security_event('patient_registration_blocked', f'Patient registration attempt blocked for {form.username.data}')
                flash('Patient registration is disabled. Please visit reception to register as a patient.', 'warning')
                return redirect(url_for('auth.register'))
            
            # Prepare profile data
            profile_data = {}
            role = UserRole(form.role.data)
            
            if role == UserRole.DOCTOR:
                profile_data = {
                    'specialization': form.specialization.data or 'General Practice',
                    'license_number': form.license_number.data or '',
                    'phone': form.doctor_phone.data,
                    'consultation_fee': form.consultation_fee.data or 50.00
                }
            elif role == UserRole.PATIENT:
                profile_data = {
                    'date_of_birth': form.date_of_birth.data,
                    'gender': form.gender.data if form.gender.data else '',
                    'phone': form.patient_phone.data,
                    'address': form.address.data,
                    'emergency_contact': form.emergency_contact.data,
                    'medical_history': form.medical_history.data
                }
            
            # Create user using UserCreationService
            success, user, message = UserCreationService.create_user(
                username=form.username.data,
                email=form.email.data,
                password=form.password.data,
                role=role,
                creator=None,  # No creator for self-registration
                is_self_registration=True
            )
            
            if success:
                # Create role-specific profile
                UserCreationService.create_role_profile(user, profile_data)
                
                log_security_event('user_registration', f'New user registered: {user.username} ({user.role.value})', user.id)
                flash(message, 'success')
                return redirect(url_for('auth.login'))
            else:
                flash(message, 'danger')
                
        except Exception as e:
            current_app.logger.error(f'Registration error: {str(e)}')
            log_security_event('registration_error', f'Registration failed for {form.username.data}: {str(e)}')
            flash('An error occurred during registration. Please try again.', 'danger')
    
    return render_template('auth/register.html', title='Register', form=form)


@bp.route('/pending-approval')
def pending_approval():
    """Show pending approval information page."""
    return render_template('auth/pending_approval.html', title='Account Pending Approval')


@bp.route('/account-rejected')
def account_rejected():
    """Show account rejected information page."""
    return render_template('auth/account_rejected.html', title='Account Rejected')


@bp.route('/account-disabled')
def account_disabled():
    """Show account disabled information page."""
    return render_template('auth/account_disabled.html', title='Account Disabled')


@bp.route('/check-username', methods=['POST'])
def check_username():
    """Check if username is available via AJAX."""
    data = request.get_json()
    username = data.get('username', '').strip()
    
    if len(username) < 4:
        return jsonify({'available': False, 'message': 'Username too short'})
    
    user = User.query.filter_by(username=username).first()
    return jsonify({'available': user is None})


@bp.route('/reset_password_request', methods=['GET', 'POST'])
def reset_password_request():
    """Password reset request route."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = ResetPasswordRequestForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            token = user.generate_reset_token()
            db.session.commit()
            
            log_security_event('password_reset_request', f'Password reset requested for: {user.email}', user.id)
            
            # In a real application, you would send an email here
            # For now, we'll just flash the reset link
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            flash(f'Password reset link (for demo): {reset_url}', 'info')
            current_app.logger.info(f'Password reset requested for {user.email}. Token: {token}')
        else:
            # Don't reveal whether email exists or not
            log_security_event('password_reset_request', f'Password reset requested for non-existent email: {form.email.data}')
            flash('If that email address is in our system, you will receive a password reset link.', 'info')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/reset_password_request.html', 
                         title='Reset Password', form=form)


@bp.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Password reset route."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    user = User.query.filter_by(reset_token=token).first()
    if not user or not user.verify_reset_token(token):
        log_security_event('invalid_reset_token', f'Invalid or expired reset token used: {token}')
        flash('Invalid or expired reset token.', 'danger')
        return redirect(url_for('auth.reset_password_request'))
    
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        user.clear_reset_token()
        db.session.commit()
        
        log_security_event('password_reset_completed', f'Password reset completed for: {user.username}', user.id)
        flash('Your password has been reset successfully.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/reset_password.html', title='Reset Password', form=form)