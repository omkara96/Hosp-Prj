"""
Main Blueprint Routes

This module contains the main application routes including
home page, dashboard routing logic, and user profile management.
"""

from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.main import bp
from app.main.forms import ProfileForm, ChangePasswordForm, DoctorProfileForm, PatientProfileForm
from app.models.user import UserRole


@bp.route('/')
@bp.route('/index')
def index():
    """Home page route - redirects authenticated users to appropriate dashboard."""
    if current_user.is_authenticated:
        # Redirect to role-specific dashboard
        if current_user.role.name == 'ADMIN':
            return redirect(url_for('admin.dashboard'))
        elif current_user.role.name == 'DOCTOR':
            return redirect(url_for('doctor.dashboard'))
        elif current_user.role.name == 'PATIENT':
            # Patient access disabled - redirect to reception for assistance
            flash('Patient access is disabled. Please contact reception for assistance.', 'warning')
            return redirect(url_for('reception.dashboard'))
        elif current_user.role.name == 'RECEPTION_MANAGER':
            return redirect(url_for('reception.dashboard'))
    
    return render_template('index.html', title='Hospital Management System')


@bp.route('/dashboard')
@login_required
def dashboard():
    """Generic dashboard route that redirects to role-specific dashboard."""
    if current_user.role.name == 'ADMIN':
        return redirect(url_for('admin.dashboard'))
    elif current_user.role.name == 'DOCTOR':
        return redirect(url_for('doctor.dashboard'))
    elif current_user.role.name == 'PATIENT':
        # Patient access disabled - redirect to reception for assistance
        flash('Patient access is disabled. Please contact reception for assistance.', 'warning')
        return redirect(url_for('reception.dashboard'))
    elif current_user.role.name == 'RECEPTION_MANAGER':
        return redirect(url_for('reception.dashboard'))
    
    return render_template('dashboard.html', title='Dashboard')


@bp.route('/profile')
@login_required
def profile():
    """User profile view route."""
    # Get salary information for staff members
    salary_info = None
    if current_user.role in [UserRole.DOCTOR, UserRole.RECEPTION_MANAGER]:
        from app.models.financial import Salary
        salary_info = Salary.query.filter_by(employee_id=current_user.id).order_by(
            Salary.created_at.desc()
        ).first()
    
    return render_template('profile/view.html', 
                         title='My Profile',
                         user=current_user,
                         salary_info=salary_info)


@bp.route('/salary-history')
@login_required
def salary_history():
    """View salary history for staff members."""
    if current_user.role not in [UserRole.DOCTOR, UserRole.RECEPTION_MANAGER]:
        flash('Access denied. Salary information is only available for staff members.', 'error')
        return redirect(url_for('main.profile'))
    
    from app.models.financial import Salary
    page = request.args.get('page', 1, type=int)
    
    salary_records = Salary.query.filter_by(employee_id=current_user.id).order_by(
        Salary.created_at.desc()
    ).paginate(page=page, per_page=10, error_out=False)
    
    return render_template('profile/salary_history.html',
                         title='Salary History',
                         salary_records=salary_records)


@bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """Edit user basic profile information."""
    form = ProfileForm(obj=current_user)
    
    if form.validate_on_submit():
        try:
            current_user.username = form.username.data
            current_user.email = form.email.data
            db.session.commit()
            flash('Your profile has been updated successfully!', 'success')
            return redirect(url_for('main.profile'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating profile: {str(e)}', 'error')
    
    return render_template('profile/edit.html', title='Edit Profile', form=form)


@bp.route('/profile/password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Change user password."""
    form = ChangePasswordForm()
    
    if form.validate_on_submit():
        try:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash('Your password has been changed successfully!', 'success')
            return redirect(url_for('main.profile'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error changing password: {str(e)}', 'error')
    
    return render_template('profile/change_password.html', title='Change Password', form=form)


@bp.route('/profile/role-specific', methods=['GET', 'POST'])
@login_required
def edit_role_profile():
    """Edit role-specific profile information."""
    if current_user.role == UserRole.DOCTOR:
        if not current_user.doctor_profile:
            flash('Doctor profile not found. Please contact administrator.', 'error')
            return redirect(url_for('main.profile'))
        
        form = DoctorProfileForm(obj=current_user.doctor_profile)
        
        if form.validate_on_submit():
            try:
                current_user.doctor_profile.specialization = form.specialization.data
                current_user.doctor_profile.license_number = form.license_number.data
                current_user.doctor_profile.phone = form.phone.data
                current_user.doctor_profile.consultation_fee = form.consultation_fee.data
                db.session.commit()
                flash('Your doctor profile has been updated successfully!', 'success')
                return redirect(url_for('main.profile'))
            except Exception as e:
                db.session.rollback()
                flash(f'Error updating doctor profile: {str(e)}', 'error')
        
        return render_template('profile/edit_doctor.html', title='Edit Doctor Profile', form=form)
    
    elif current_user.role == UserRole.PATIENT:
        # Patient profile editing disabled - patients managed by staff
        flash('Patient profile editing is disabled. Please contact reception to update your information.', 'warning')
        return redirect(url_for('main.profile'))
    
    else:
        flash('No additional profile information available for your role.', 'info')
        return redirect(url_for('main.profile'))