"""
Doctor Blueprint Routes

This module contains doctor-specific routes including
appointment management, patient records, and doctor dashboard.
"""

from datetime import datetime, date, timedelta
from flask import render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user
from sqlalchemy import and_, or_, desc
from app import db
from app.doctor import bp
from app.models.user import User, Patient, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.models.medical import MedicalRecord, MedicalDocument
from app.doctor.forms import MedicalRecordForm
from app.utils.decorators import doctor_required
from app.utils.helpers import (
    check_medical_record_edit_permission, 
    check_medical_record_view_permission,
    check_patient_treatment_permission
)


@bp.route('/dashboard')
@login_required
@doctor_required
def dashboard():
    """Doctor dashboard route with comprehensive overview."""
    today = date.today()
    
    # Get today's appointments (exclude cancelled and no-show)
    today_appointments = Appointment.query.filter(
        and_(
            Appointment.doctor_id == current_user.id,
            db.func.date(Appointment.appointment_date) == today,
            Appointment.status.in_([AppointmentStatus.SCHEDULED, AppointmentStatus.COMPLETED])
        )
    ).order_by(Appointment.appointment_date).all()
    
    # Get upcoming appointments (next 7 days, exclude cancelled and no-show)
    next_week = today + timedelta(days=7)
    upcoming_appointments = Appointment.query.filter(
        and_(
            Appointment.doctor_id == current_user.id,
            Appointment.appointment_date > datetime.now(),
            db.func.date(Appointment.appointment_date) <= next_week,
            Appointment.status.in_([AppointmentStatus.SCHEDULED, AppointmentStatus.COMPLETED])
        )
    ).order_by(Appointment.appointment_date).limit(5).all()
    
    # Get recent patients (patients with completed appointments in last 30 days)
    thirty_days_ago = today - timedelta(days=30)
    recent_patients = db.session.query(Patient).join(Appointment).filter(
        and_(
            Appointment.doctor_id == current_user.id,
            db.func.date(Appointment.appointment_date) >= thirty_days_ago,
            Appointment.status == AppointmentStatus.COMPLETED
        )
    ).distinct().limit(10).all()
    
    # Get statistics (exclude cancelled and no-show appointments)
    total_patients = db.session.query(Patient).join(Appointment).filter(
        and_(
            Appointment.doctor_id == current_user.id,
            Appointment.status == AppointmentStatus.COMPLETED
        )
    ).distinct().count()
    
    completed_appointments = Appointment.query.filter(
        and_(
            Appointment.doctor_id == current_user.id,
            Appointment.status == AppointmentStatus.COMPLETED
        )
    ).count()
    
    pending_appointments = Appointment.query.filter(
        and_(
            Appointment.doctor_id == current_user.id,
            Appointment.status == AppointmentStatus.SCHEDULED,
            Appointment.appointment_date > datetime.now()
        )
    ).count()
    
    # Get recent medical records
    recent_records = MedicalRecord.query.filter_by(
        doctor_id=current_user.id
    ).order_by(desc(MedicalRecord.created_at)).limit(5).all()
    
    stats = {
        'total_patients': total_patients,
        'completed_appointments': completed_appointments,
        'pending_appointments': pending_appointments,
        'today_appointments_count': len(today_appointments)
    }
    
    return render_template('doctor/dashboard.html', 
                         title='Doctor Dashboard',
                         stats=stats,
                         today_appointments=today_appointments,
                         upcoming_appointments=upcoming_appointments,
                         recent_patients=recent_patients,
                         recent_records=recent_records)


@bp.route('/patients')
@login_required
@doctor_required
def patients():
    """View all patients for this doctor."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Get search parameter
    search = request.args.get('search', '')
    
    # Build query for patients who have appointments with this doctor
    query = db.session.query(Patient).join(Appointment).filter(
        Appointment.doctor_id == current_user.id
    ).distinct()
    
    # Apply search filter
    if search:
        query = query.join(User).filter(or_(
            User.username.contains(search),
            User.email.contains(search),
            Patient.phone.contains(search)
        ))
    
    # Order by patient username instead of appointment date to avoid ambiguity
    query = query.join(User).order_by(User.username)
    
    # Paginate results
    patients = query.paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('doctor/patients.html', 
                         title='My Patients',
                         patients=patients,
                         search=search)


@bp.route('/patients/<int:patient_id>')
@login_required
@doctor_required
def patient_detail(patient_id):
    """View detailed patient information and medical history."""
    patient = Patient.query.get_or_404(patient_id)
    
    # Verify this doctor has treated this patient
    if not check_patient_treatment_permission(current_user, patient_id):
        return redirect(url_for('doctor.patients'))
    
    # Get patient's appointments with this doctor (exclude cancelled and no-show)
    appointments = Appointment.query.filter(
        and_(
            Appointment.patient_id == patient_id,
            Appointment.doctor_id == current_user.id,
            Appointment.status.in_([AppointmentStatus.SCHEDULED, AppointmentStatus.COMPLETED])
        )
    ).order_by(desc(Appointment.appointment_date)).all()
    
    # Get ALL medical records for this patient (from all doctors)
    # This allows the current doctor to see records from other doctors as read-only
    medical_records = MedicalRecord.query.filter_by(
        patient_id=patient_id
    ).order_by(desc(MedicalRecord.record_date)).all()
    
    return render_template('doctor/patient_detail.html',
                         title=f'Patient: {patient.user.username}',
                         patient=patient,
                         appointments=appointments,
                         medical_records=medical_records)


@bp.route('/appointments')
@login_required
@doctor_required
def appointments():
    """View doctor's appointments with filtering options."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Get filter parameters
    status_filter = request.args.get('status', '')
    date_filter = request.args.get('date', '')
    
    # Build query
    query = Appointment.query.filter_by(doctor_id=current_user.id)
    
    # Apply status filter
    if status_filter:
        try:
            status_enum = AppointmentStatus(status_filter.upper())
            query = query.filter_by(status=status_enum)
        except ValueError:
            # Invalid status, ignore filter
            pass
    
    # Apply date filter
    if date_filter == 'today':
        query = query.filter(db.func.date(Appointment.appointment_date) == date.today())
    elif date_filter == 'week':
        start_week = date.today()
        end_week = start_week + timedelta(days=7)
        query = query.filter(
            and_(
                db.func.date(Appointment.appointment_date) >= start_week,
                db.func.date(Appointment.appointment_date) <= end_week
            )
        )
    elif date_filter == 'month':
        start_month = date.today().replace(day=1)
        if start_month.month == 12:
            end_month = start_month.replace(year=start_month.year + 1, month=1)
        else:
            end_month = start_month.replace(month=start_month.month + 1)
        query = query.filter(
            and_(
                db.func.date(Appointment.appointment_date) >= start_month,
                db.func.date(Appointment.appointment_date) < end_month
            )
        )
    
    # Order by status priority first (SCHEDULED first), then by appointment date
    # Use CASE statement to prioritize SCHEDULED appointments
    from sqlalchemy import case
    status_priority = case(
        (Appointment.status == AppointmentStatus.SCHEDULED, 1),
        (Appointment.status == AppointmentStatus.COMPLETED, 2),
        (Appointment.status == AppointmentStatus.CANCELLED, 3),
        (Appointment.status == AppointmentStatus.NO_SHOW, 4),
        else_=5
    )
    query = query.order_by(status_priority, Appointment.appointment_date.desc())
    
    # Paginate results
    appointments = query.paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('doctor/appointments.html',
                         title='My Appointments',
                         appointments=appointments,
                         status_filter=status_filter,
                         date_filter=date_filter)


@bp.route('/medical-records')
@login_required
@doctor_required
def medical_records():
    """View all medical records created by this doctor."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Get search parameter
    search = request.args.get('search', '')
    
    # Build query
    query = MedicalRecord.query.filter_by(doctor_id=current_user.id)
    
    # Apply search filter
    if search:
        query = query.join(Patient).join(User).filter(or_(
            User.username.contains(search),
            MedicalRecord.diagnosis.contains(search),
            MedicalRecord.treatment.contains(search)
        ))
    
    # Order by creation date (newest first)
    query = query.order_by(desc(MedicalRecord.created_at))
    
    # Paginate results
    records = query.paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('doctor/medical_records.html',
                         title='Medical Records',
                         records=records,
                         search=search)


@bp.route('/follow-ups')
@login_required
@doctor_required
def follow_ups():
    """View patients requiring follow-up appointments."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Get medical records that require follow-up
    query = MedicalRecord.query.filter(
        and_(
            MedicalRecord.doctor_id == current_user.id,
            MedicalRecord.follow_up_required == True
        )
    )
    
    # Check if follow-up appointment already exists
    from sqlalchemy import exists
    query = query.filter(
        ~exists().where(
            and_(
                Appointment.patient_id == MedicalRecord.patient_id,
                Appointment.doctor_id == current_user.id,
                Appointment.status == AppointmentStatus.SCHEDULED,
                Appointment.notes.contains('Follow-up')
            )
        )
    )
    
    # Order by follow-up date (overdue first)
    query = query.order_by(MedicalRecord.follow_up_date.asc())
    
    # Paginate results
    follow_up_records = query.paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('doctor/follow_ups.html',
                         title='Follow-up Required',
                         follow_up_records=follow_up_records)


# Medical Record CRUD Routes
@bp.route('/patients/<int:patient_id>/medical-records/add', methods=['GET', 'POST'])
@login_required
@doctor_required
def add_medical_record(patient_id):
    """Add a new medical record for a patient."""
    patient = Patient.query.get_or_404(patient_id)
    
    # Verify this doctor can view/treat this patient
    if not check_medical_record_view_permission(current_user, patient_id):
        return redirect(url_for('doctor.patients'))
    
    form = MedicalRecordForm()
    
    if form.validate_on_submit():
        try:
            medical_record = MedicalRecord(
                patient_id=patient_id,
                doctor_id=current_user.id,
                diagnosis=form.diagnosis.data,
                treatment=form.treatment.data,
                prescription=form.prescription.data,
                notes=form.notes.data,
                follow_up_required=form.follow_up_required.data,
                follow_up_date=form.follow_up_date.data,
                follow_up_notes=form.follow_up_notes.data
            )
            
            db.session.add(medical_record)
            db.session.commit()
            
            # Log medical record creation to audit trail
            if hasattr(current_app, 'audit_logger'):
                current_app.audit_logger.log_medical_record_access(
                    'CREATE', 
                    medical_record.id, 
                    patient_id
                )
            
            flash('Medical record created successfully.', 'success')
            return redirect(url_for('doctor.patient_detail', patient_id=patient_id))
            
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while creating the medical record. Please try again.', 'error')
    
    return render_template('doctor/add_medical_record.html',
                         title=f'Add Medical Record - {patient.user.username}',
                         form=form,
                         patient=patient)


@bp.route('/medical-records/<int:record_id>/edit', methods=['GET', 'POST'])
@login_required
@doctor_required
def edit_medical_record(record_id):
    """Edit an existing medical record."""
    medical_record = MedicalRecord.query.get_or_404(record_id)
    
    # Verify this doctor can edit this medical record
    if not check_medical_record_edit_permission(current_user, medical_record):
        return redirect(url_for('doctor.patient_detail', patient_id=medical_record.patient_id))
    
    form = MedicalRecordForm(obj=medical_record)
    
    if form.validate_on_submit():
        try:
            form.populate_obj(medical_record)
            medical_record.updated_at = datetime.utcnow()
            
            db.session.commit()
            
            flash('Medical record updated successfully.', 'success')
            return redirect(url_for('doctor.patient_detail', patient_id=medical_record.patient_id))
            
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while updating the medical record. Please try again.', 'error')
    
    return render_template('doctor/edit_medical_record.html',
                         title=f'Edit Medical Record - {medical_record.patient.user.username}',
                         form=form,
                         medical_record=medical_record,
                         patient=medical_record.patient)


@bp.route('/medical-records/<int:record_id>/delete', methods=['POST'])
@login_required
@doctor_required
def delete_medical_record(record_id):
    """Delete a medical record."""
    medical_record = MedicalRecord.query.get_or_404(record_id)
    
    # Verify this doctor can edit this medical record
    if not check_medical_record_edit_permission(current_user, medical_record):
        return redirect(url_for('doctor.patient_detail', patient_id=medical_record.patient_id))
    
    patient_id = medical_record.patient_id
    
    try:
        db.session.delete(medical_record)
        db.session.commit()
        
        flash('Medical record deleted successfully.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while deleting the medical record. Please try again.', 'error')
    
    return redirect(url_for('doctor.patient_detail', patient_id=patient_id))