"""
Admin Blueprint Routes

This module contains administrative routes including
user management, system settings, and admin dashboard.
"""

from flask import render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user
from sqlalchemy import or_
from app import db
from app.admin import bp
from app.admin.forms import UserManagementForm, DoctorProfileForm, PatientProfileForm, UserSearchForm
from app.models.user import User, Doctor, Patient, UserRole, ApprovalStatus
from app.models.approval import PendingNotification
from app.services.user_creation import UserCreationService, ApprovalService
from app.services.notification import NotificationService
from app.utils.decorators import admin_required


@bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Admin dashboard route."""
    # Get summary statistics
    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    total_doctors = User.query.filter_by(role=UserRole.DOCTOR).count()
    total_patients = User.query.filter_by(role=UserRole.PATIENT).count()
    
    # Get approval statistics
    pending_approvals = ApprovalService.get_pending_count()
    approved_users = User.query.filter_by(approval_status=ApprovalStatus.APPROVED).count()
    rejected_users = User.query.filter_by(approval_status=ApprovalStatus.REJECTED).count()
    
    # Get notification statistics
    notification_summary = NotificationService.get_notification_summary()
    overdue_approvals = NotificationService.get_overdue_approvals()
    
    stats = {
        'total_users': total_users,
        'active_users': active_users,
        'total_doctors': total_doctors,
        'total_patients': total_patients,
        'pending_approvals': pending_approvals,
        'approved_users': approved_users,
        'rejected_users': rejected_users,
        'notification_summary': notification_summary,
        'overdue_approvals': overdue_approvals
    }
    
    return render_template('admin/dashboard.html', title='Admin Dashboard', stats=stats)


@bp.route('/fix-billing', methods=['GET', 'POST'])
@login_required
@admin_required
def fix_billing():
    """Fix billing records for cancelled appointments."""
    from app.utils.data_migration import (
        fix_cancelled_appointment_billing,
        verify_cancelled_appointment_billing,
        get_billing_summary_for_cancelled_appointments
    )
    
    if request.method == 'GET':
        # Show current status
        verification = verify_cancelled_appointment_billing()
        summary = get_billing_summary_for_cancelled_appointments()
        
        return render_template('admin/fix_billing.html',
                             verification=verification,
                             summary=summary)
    
    # POST - Apply the fix
    try:
        result = fix_cancelled_appointment_billing()
        
        if result['success']:
            flash(f"Successfully updated {result['billing_records_updated']} billing records. "
                  f"Cleared ${result['outstanding_cleared']:.2f} in outstanding balances.", 'success')
        else:
            flash(f"Error fixing billing records: {result['message']}", 'error')
            
    except Exception as e:
        flash(f"Error fixing billing records: {str(e)}", 'error')
    
    return redirect(url_for('admin.fix_billing'))


@bp.route('/approvals')
@login_required
@admin_required
def pending_approvals():
    """View and manage pending user approvals."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Get pending users with pagination
    pending_users = User.query.filter_by(approval_status=ApprovalStatus.PENDING)\
                             .order_by(User.created_at.desc())\
                             .paginate(page=page, per_page=per_page, error_out=False)
    
    # Get overdue approvals (7+ days old)
    overdue_approvals = NotificationService.get_overdue_approvals()
    overdue_user_ids = {notification.user_id for notification in overdue_approvals}
    
    return render_template('admin/pending_approvals.html', 
                         title='Pending Approvals', 
                         pending_users=pending_users,
                         overdue_user_ids=overdue_user_ids)


@bp.route('/notifications')
@login_required
@admin_required
def notifications():
    """View and manage admin notifications."""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # Get all notifications with pagination
    notifications_query = PendingNotification.query.order_by(
        PendingNotification.is_read.asc(),  # Unread first
        PendingNotification.created_at.desc()
    )
    
    notifications_paginated = notifications_query.paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    # Get notification summary
    notification_summary = NotificationService.get_notification_summary()
    overdue_approvals = NotificationService.get_overdue_approvals()
    
    return render_template('admin/notifications.html',
                         title='Notifications',
                         notifications=notifications_paginated,
                         notification_summary=notification_summary,
                         overdue_approvals=overdue_approvals)


@bp.route('/notifications/<int:notification_id>/mark-read', methods=['POST'])
@login_required
@admin_required
def mark_notification_read(notification_id):
    """Mark a specific notification as read."""
    success = NotificationService.mark_notification_as_read(notification_id)
    
    if success:
        return jsonify({'success': True, 'message': 'Notification marked as read.'})
    else:
        return jsonify({'success': False, 'message': 'Failed to mark notification as read.'}), 400


@bp.route('/notifications/mark-all-read', methods=['POST'])
@login_required
@admin_required
def mark_all_notifications_read():
    """Mark all notifications as read."""
    count = NotificationService.mark_all_notifications_as_read()
    
    return jsonify({
        'success': True, 
        'message': f'Marked {count} notifications as read.',
        'count': count
    })


@bp.route('/notifications/api/summary')
@login_required
@admin_required
def notifications_api_summary():
    """API endpoint for notification summary (for AJAX updates)."""
    summary = NotificationService.get_notification_summary()
    return jsonify(summary)


@bp.route('/approvals/<int:user_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_user(user_id):
    """Approve a pending user."""
    reason = request.form.get('reason', '')
    
    success, message = ApprovalService.approve_user(user_id, current_user, reason)
    
    if success:
        # Mark related notifications as read
        NotificationService.mark_approval_notifications_as_read(user_id)
        flash(message, 'success')
    else:
        flash(message, 'error')
    
    return redirect(url_for('admin.pending_approvals'))


@bp.route('/approvals/<int:user_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_user(user_id):
    """Reject a pending user."""
    reason = request.form.get('reason', '')
    
    success, message = ApprovalService.reject_user(user_id, current_user, reason)
    
    if success:
        # Mark related notifications as read
        NotificationService.mark_approval_notifications_as_read(user_id)
        flash(message, 'success')
    else:
        flash(message, 'error')
    
    return redirect(url_for('admin.pending_approvals'))


@bp.route('/approvals/bulk-approve', methods=['POST'])
@login_required
@admin_required
def bulk_approve_users():
    """Bulk approve multiple users."""
    user_ids = request.form.getlist('user_ids')
    reason = request.form.get('reason', 'Bulk approval')
    
    approved_count = 0
    failed_count = 0
    
    for user_id in user_ids:
        try:
            success, message = ApprovalService.approve_user(int(user_id), current_user, reason)
            if success:
                approved_count += 1
            else:
                failed_count += 1
        except Exception:
            failed_count += 1
    
    if approved_count > 0:
        flash(f'Successfully approved {approved_count} users.', 'success')
    if failed_count > 0:
        flash(f'Failed to approve {failed_count} users.', 'warning')
    
    return redirect(url_for('admin.pending_approvals'))


@bp.route('/users')
@login_required
@admin_required
def users():
    """User management listing page."""
    form = UserSearchForm()
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Build query based on search and filters
    query = User.query
    
    # Apply search filter
    search = request.args.get('search', '')
    if search:
        query = query.filter(or_(
            User.username.contains(search),
            User.email.contains(search)
        ))
    
    # Apply role filter
    role_filter = request.args.get('role_filter', '')
    if role_filter:
        query = query.filter_by(role=UserRole(role_filter))
    
    # Apply status filter
    status_filter = request.args.get('status_filter', '')
    if status_filter == 'active':
        query = query.filter_by(is_active=True)
    elif status_filter == 'inactive':
        query = query.filter_by(is_active=False)
    
    # Apply approval status filter
    approval_filter = request.args.get('approval_filter', '')
    if approval_filter:
        query = query.filter_by(approval_status=ApprovalStatus(approval_filter))
    
    # Order by creation date (newest first)
    query = query.order_by(User.created_at.desc())
    
    # Paginate results
    users = query.paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    # Calculate statistics
    active_users_count = User.query.filter_by(is_active=True).count()
    doctors_count = User.query.filter_by(role=UserRole.DOCTOR).count()
    patients_count = User.query.filter_by(role=UserRole.PATIENT).count()
    pending_count = User.query.filter_by(approval_status=ApprovalStatus.PENDING).count()
    
    return render_template('admin/users.html', title='User Management', 
                         users=users, form=form, search=search, 
                         role_filter=role_filter, status_filter=status_filter,
                         approval_filter=approval_filter,
                         active_users_count=active_users_count,
                         doctors_count=doctors_count,
                         patients_count=patients_count,
                         pending_count=pending_count)


@bp.route('/users/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_user():
    """Create new user."""
    form = UserManagementForm()
    
    if form.validate_on_submit():
        try:
            # Validate role creation permissions
            role = UserRole(form.role.data)
            if not UserCreationService.can_create_user(current_user.role, role):
                flash(f'You do not have permission to create {role.value} users.', 'error')
                return render_template('admin/create_user.html', title='Create User', form=form)
            
            # Prepare profile data
            profile_data = {}
            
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
                    'gender': form.gender.data,
                    'phone': form.patient_phone.data,
                    'address': form.address.data,
                    'emergency_contact': form.emergency_contact.data,
                    'medical_history': form.medical_history.data
                }
            
            # Use password from form or generate temporary one
            password = form.password.data if form.password.data else 'TempPass123!'
            
            # Create user using UserCreationService
            success, user, message = UserCreationService.create_user(
                username=form.username.data,
                email=form.email.data,
                password=password,
                role=role,
                creator=current_user,
                is_self_registration=False
            )
            
            if success:
                # Create role-specific profile
                UserCreationService.create_role_profile(user, profile_data)
                
                # Set active status from form (only if user is approved)
                if user.approval_status == ApprovalStatus.APPROVED:
                    user.is_active = form.is_active.data
                
                db.session.commit()
                
                # Log user creation to audit trail
                if hasattr(current_app, 'audit_logger'):
                    current_app.audit_logger.log_user_management(
                        'CREATE', 
                        user.id, 
                        user.username
                    )
                
                # Enhanced success message indicating immediate activation
                if user.approval_status == ApprovalStatus.APPROVED:
                    flash(f'{message} The user can login immediately.', 'success')
                else:
                    flash(message, 'info')
                    
                return redirect(url_for('admin.users'))
            else:
                flash(message, 'error')
                
        except Exception as e:
            flash(f'Error creating user: {str(e)}', 'error')
    
    return render_template('admin/create_user.html', title='Create User', form=form)


@bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    """Edit existing user."""
    user = User.query.get_or_404(user_id)
    form = UserManagementForm(user=user)
    
    # Pre-populate form with existing data on GET request
    if request.method == 'GET':
        form.username.data = user.username
        form.email.data = user.email
        form.role.data = user.role.value  # Convert enum to string value
        form.is_active.data = user.is_active
        
        # Populate role-specific fields
        if user.role == UserRole.DOCTOR and user.doctor_profile:
            form.specialization.data = user.doctor_profile.specialization
            form.license_number.data = user.doctor_profile.license_number
            form.doctor_phone.data = user.doctor_profile.phone
            form.consultation_fee.data = user.doctor_profile.consultation_fee
        elif user.role == UserRole.PATIENT and user.patient_profile:
            form.date_of_birth.data = user.patient_profile.date_of_birth
            form.gender.data = user.patient_profile.gender
            form.patient_phone.data = user.patient_profile.phone
            form.address.data = user.patient_profile.address
            form.emergency_contact.data = user.patient_profile.emergency_contact
            form.medical_history.data = user.patient_profile.medical_history
    
    if form.validate_on_submit():
        try:
            # Update user fields
            user.username = form.username.data
            user.email = form.email.data
            old_role = user.role
            user.role = UserRole(form.role.data)
            user.is_active = form.is_active.data
            
            # Update password if provided
            if form.password.data:
                user.set_password(form.password.data)
            
            # Handle role changes
            if old_role != user.role:
                # Remove old profile if exists
                if old_role == UserRole.DOCTOR and user.doctor_profile:
                    db.session.delete(user.doctor_profile)
                elif old_role == UserRole.PATIENT and user.patient_profile:
                    db.session.delete(user.patient_profile)
                
                # Create new profile if needed
                if user.role == UserRole.DOCTOR:
                    doctor_profile = Doctor(
                        id=user.id,
                        specialization=form.specialization.data or 'General Practice',
                        license_number=form.license_number.data or f'LIC{user.id:06d}',
                        phone=form.doctor_phone.data,
                        consultation_fee=form.consultation_fee.data or 50.00
                    )
                    db.session.add(doctor_profile)
                elif user.role == UserRole.PATIENT:
                    patient_profile = Patient(
                        id=user.id,
                        date_of_birth=form.date_of_birth.data,
                        gender=form.gender.data,
                        phone=form.patient_phone.data,
                        address=form.address.data,
                        emergency_contact=form.emergency_contact.data,
                        medical_history=form.medical_history.data
                    )
                    db.session.add(patient_profile)
            else:
                # Update existing profile
                if user.role == UserRole.DOCTOR and user.doctor_profile:
                    user.doctor_profile.specialization = form.specialization.data or user.doctor_profile.specialization
                    user.doctor_profile.license_number = form.license_number.data or user.doctor_profile.license_number
                    user.doctor_profile.phone = form.doctor_phone.data
                    user.doctor_profile.consultation_fee = form.consultation_fee.data or user.doctor_profile.consultation_fee
                elif user.role == UserRole.PATIENT and user.patient_profile:
                    user.patient_profile.date_of_birth = form.date_of_birth.data
                    user.patient_profile.gender = form.gender.data
                    user.patient_profile.phone = form.patient_phone.data
                    user.patient_profile.address = form.address.data
                    user.patient_profile.emergency_contact = form.emergency_contact.data
                    user.patient_profile.medical_history = form.medical_history.data
            
            db.session.commit()
            flash(f'User {user.username} updated successfully!', 'success')
            return redirect(url_for('admin.users'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating user: {str(e)}', 'error')
    
    return render_template('admin/edit_user.html', title='Edit User', form=form, user=user)


@bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """Soft delete user (deactivate)."""
    user = User.query.get_or_404(user_id)
    
    try:
        # Soft delete by deactivating with logging
        user.disable(current_user)
        db.session.commit()
        flash(f'User {user.username} has been deactivated.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deactivating user: {str(e)}', 'error')
    
    return redirect(url_for('admin.users'))


@bp.route('/users/<int:user_id>/activate', methods=['POST'])
@login_required
@admin_required
def activate_user(user_id):
    """Activate deactivated user."""
    user = User.query.get_or_404(user_id)
    
    try:
        user.enable(current_user)
        db.session.commit()
        flash(f'User {user.username} has been activated.', 'success')
        return jsonify({'success': True, 'message': f'User {user.username} has been activated.'})
    except Exception as e:
        db.session.rollback()
        flash(f'Error activating user: {str(e)}', 'error')
        return jsonify({'success': False, 'message': f'Error activating user: {str(e)}'})


@bp.route('/users/<int:user_id>/deactivate', methods=['POST'])
@login_required
@admin_required
def deactivate_user(user_id):
    """Deactivate active user."""
    user = User.query.get_or_404(user_id)
    
    try:
        user.disable(current_user)
        db.session.commit()
        flash(f'User {user.username} has been deactivated.', 'success')
        return jsonify({'success': True, 'message': f'User {user.username} has been deactivated.'})
    except Exception as e:
        db.session.rollback()
        flash(f'Error deactivating user: {str(e)}', 'error')
        return jsonify({'success': False, 'message': f'Error deactivating user: {str(e)}'})


@bp.route('/users/<int:user_id>/profile')
@login_required
@admin_required
def view_user_profile(user_id):
    """View user profile details."""
    user = User.query.get_or_404(user_id)
    return render_template('admin/user_profile.html', title='User Profile', user=user)


@bp.route('/audit-trail')
@login_required
@admin_required
def audit_trail():
    """View system audit trail for user approval actions."""
    from app.models.approval import UserApprovalLog
    
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # Get filter parameters
    user_filter = request.args.get('user', '')
    action_filter = request.args.get('action', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    # Build query
    query = UserApprovalLog.query
    
    # Apply filters
    if user_filter:
        query = query.join(User, UserApprovalLog.user_id == User.id)\
                    .filter(or_(User.username.ilike(f'%{user_filter}%'),
                               User.email.ilike(f'%{user_filter}%')))
    
    if action_filter:
        from app.models.approval import ApprovalAction
        try:
            action_enum = ApprovalAction(action_filter)
            query = query.filter(UserApprovalLog.action == action_enum)
        except ValueError:
            pass  # Invalid action filter, ignore
    
    if date_from:
        try:
            from datetime import datetime
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(UserApprovalLog.created_at >= date_from_obj)
        except ValueError:
            pass  # Invalid date format, ignore
    
    if date_to:
        try:
            from datetime import datetime
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d')
            # Add 1 day to include the entire day
            date_to_obj = date_to_obj.replace(hour=23, minute=59, second=59)
            query = query.filter(UserApprovalLog.created_at <= date_to_obj)
        except ValueError:
            pass  # Invalid date format, ignore
    
    # Order by most recent first
    query = query.order_by(UserApprovalLog.created_at.desc())
    
    # Paginate results
    audit_logs = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Get available actions for filter dropdown
    from app.models.approval import ApprovalAction
    available_actions = [(action.value, action.value.title()) for action in ApprovalAction]
    
    return render_template('admin/audit_trail.html',
                         title='Audit Trail',
                         audit_logs=audit_logs,
                         available_actions=available_actions,
                         filters={
                             'user': user_filter,
                             'action': action_filter,
                             'date_from': date_from,
                             'date_to': date_to
                         })


@bp.route('/users/<int:user_id>/approval-history')
@login_required
@admin_required
def user_approval_history(user_id):
    """View approval history for a specific user."""
    user = User.query.get_or_404(user_id)
    approval_history = user.get_approval_history()
    
    return render_template('admin/user_approval_history.html',
                         title=f'Approval History - {user.username}',
                         user=user,
                         approval_history=approval_history)


@bp.route('/users/bulk-disable', methods=['POST'])
@login_required
@admin_required
def bulk_disable_users():
    """Bulk disable multiple users."""
    user_ids = request.form.getlist('user_ids')
    reason = request.form.get('reason', 'Bulk disable operation')
    
    disabled_count = 0
    failed_count = 0
    
    for user_id in user_ids:
        try:
            user = User.query.get(int(user_id))
            if user and user.is_active:
                user.disable(current_user)
                disabled_count += 1
        except Exception:
            failed_count += 1
    
    try:
        db.session.commit()
        
        if disabled_count > 0:
            flash(f'Successfully disabled {disabled_count} users.', 'success')
        if failed_count > 0:
            flash(f'Failed to disable {failed_count} users.', 'warning')
            
    except Exception as e:
        db.session.rollback()
        flash(f'Error during bulk disable operation: {str(e)}', 'error')
    
    return redirect(url_for('admin.users'))


@bp.route('/users/bulk-enable', methods=['POST'])
@login_required
@admin_required
def bulk_enable_users():
    """Bulk enable multiple users."""
    user_ids = request.form.getlist('user_ids')
    reason = request.form.get('reason', 'Bulk enable operation')
    
    enabled_count = 0
    failed_count = 0
    
    for user_id in user_ids:
        try:
            user = User.query.get(int(user_id))
            if user and not user.is_active and user.approval_status == ApprovalStatus.APPROVED:
                user.enable(current_user)
                enabled_count += 1
        except Exception:
            failed_count += 1
    
    try:
        db.session.commit()
        
        if enabled_count > 0:
            flash(f'Successfully enabled {enabled_count} users.', 'success')
        if failed_count > 0:
            flash(f'Failed to enable {failed_count} users.', 'warning')
            
    except Exception as e:
        db.session.rollback()
        flash(f'Error during bulk enable operation: {str(e)}', 'error')
    
    return redirect(url_for('admin.users'))