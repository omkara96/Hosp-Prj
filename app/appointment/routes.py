"""
Appointment Routes

This module contains routes for appointment booking and management.
"""

from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, jsonify, current_app
from flask_login import login_required, current_user
from app import db
from app.appointment import bp
from app.appointment.forms import (
    AppointmentBookingForm, ReceptionAppointmentBookingForm, PatientAppointmentBookingForm, 
    AppointmentStatusForm, AppointmentEditForm, AppointmentCompletionForm, EnhancedAppointmentCompletionForm
)
from app.appointment.utils import (
    check_appointment_conflict, calculate_appointment_fee,
    get_doctor_availability, get_upcoming_appointments, get_appointment_history
)
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import PaymentStatus
from app.models.user import User, UserRole, Doctor
from app.models.patient import StandalonePatient
from app.models.medical import MedicalRecord
from app.financial.utils import create_patient_bill
from app.utils.decorators import roles_required
from app.utils.audit_decorators import audit_appointment_action


@bp.route('/book-for-patient', methods=['GET', 'POST'])
@login_required
@roles_required(UserRole.ADMIN, UserRole.DOCTOR, UserRole.RECEPTION_MANAGER)
@audit_appointment_action('CREATE')
def book_for_patient():
    """Book appointment on behalf of a patient (Doctor/Admin/Reception)."""
    # Get patient_id from URL parameter
    patient_id = request.args.get('patient_id', type=int)
    
    # Check if user is a doctor and patient_id is provided
    is_doctor = current_user.role == UserRole.DOCTOR
    has_patient_id = patient_id is not None
    is_doctor_with_patient = is_doctor and has_patient_id
    is_doctor_only = is_doctor and not has_patient_id  # Doctor without patient_id
    
    # Get patient details if patient_id is provided
    selected_patient = None
    if has_patient_id:
        selected_patient = StandalonePatient.query.get(patient_id)
        if not selected_patient:
            flash('Selected patient not found.', 'error')
            return redirect(url_for('doctor.patients'))
    
    form = AppointmentBookingForm(is_doctor_with_patient=is_doctor_with_patient)
    
    # Pre-populate form for doctor (with or without patient_id)
    if is_doctor and request.method == 'GET':
        form.doctor_id.data = current_user.id
        if has_patient_id:
            form.patient_id.data = patient_id
    
    if form.validate_on_submit():
        # Check for appointment conflicts
        appointment_datetime = datetime.combine(form.appointment_date.data, form.appointment_time.data)
        
        if check_appointment_conflict(
            form.doctor_id.data, 
            form.appointment_date.data, 
            form.appointment_time.data, 
            form.duration.data
        ):
            flash('The selected time slot conflicts with an existing appointment.', 'error')
            return render_template('appointment/book_for_patient.html', form=form, 
                                 selected_patient=selected_patient, 
                                 is_doctor=is_doctor, 
                                 has_patient_id=has_patient_id,
                                 is_doctor_only=is_doctor_only)
        
        # Calculate fee
        fee_amount = calculate_appointment_fee(form.doctor_id.data, form.duration.data)
        
        # Create appointment with proper attribution
        appointment = Appointment(
            patient_id=form.patient_id.data,
            doctor_id=form.doctor_id.data,
            appointment_date=appointment_datetime,
            duration=form.duration.data,
            fee_amount=fee_amount,
            notes=form.notes.data,
            created_by=current_user.id  # Track who created the appointment
        )
        
        try:
            db.session.add(appointment)
            db.session.commit()
            
            # Log appointment creation to audit trail
            if hasattr(current_app, 'audit_logger'):
                current_app.audit_logger.log_appointment_action(
                    'CREATE', 
                    appointment.id, 
                    form.patient_id.data, 
                    form.doctor_id.data
                )
            
            # Create billing record for the appointment
            try:
                billing = create_patient_bill(
                    patient_id=form.patient_id.data,
                    appointment_id=appointment.id,
                    amount=fee_amount,
                    description=f"Medical consultation - Appointment #{appointment.id}"
                )
                flash(f'Appointment booked successfully and billing record created!', 'success')
            except Exception as billing_error:
                # Log the billing error but don't fail the appointment
                flash(f'Appointment booked successfully, but billing record creation failed. Please create manually.', 'warning')
            
            # Get patient and doctor names for success message
            patient = StandalonePatient.query.get(form.patient_id.data)
            doctor = Doctor.query.get(form.doctor_id.data)
            
            return redirect(url_for('appointment.view_appointments'))
        except Exception as e:
            db.session.rollback()
            flash('Error booking appointment. Please try again.', 'error')
    
    return render_template('appointment/book_for_patient.html', form=form, 
                         selected_patient=selected_patient, 
                         is_doctor=is_doctor, 
                         has_patient_id=has_patient_id,
                         is_doctor_only=is_doctor_only)


@bp.route('/book', methods=['GET', 'POST'])
@login_required
@roles_required(UserRole.ADMIN, UserRole.RECEPTION_MANAGER)
def book_appointment():
    """Book appointment (Admin/Reception only)."""
    form = AppointmentBookingForm()
    
    if form.validate_on_submit():
        # Check for appointment conflicts
        appointment_datetime = datetime.combine(form.appointment_date.data, form.appointment_time.data)
        
        if check_appointment_conflict(
            form.doctor_id.data, 
            form.appointment_date.data, 
            form.appointment_time.data, 
            form.duration.data
        ):
            flash('The selected time slot conflicts with an existing appointment.', 'error')
            return render_template('appointment/book.html', form=form)
        
        # Calculate fee
        fee_amount = calculate_appointment_fee(form.doctor_id.data, form.duration.data)
        
        # Create appointment
        appointment = Appointment(
            patient_id=form.patient_id.data,
            doctor_id=form.doctor_id.data,
            appointment_date=appointment_datetime,
            duration=form.duration.data,
            fee_amount=fee_amount,
            notes=form.notes.data,
            created_by=current_user.id
        )
        
        try:
            db.session.add(appointment)
            db.session.commit()
            
            # Create billing record for the appointment
            try:
                billing = create_patient_bill(
                    patient_id=form.patient_id.data,
                    appointment_id=appointment.id,
                    amount=fee_amount,
                    description=f"Medical consultation - Appointment #{appointment.id}"
                )
                flash('Appointment booked successfully and billing record created!', 'success')
            except Exception as billing_error:
                # Log the billing error but don't fail the appointment
                flash('Appointment booked successfully, but billing record creation failed. Please create manually.', 'warning')
            
            return redirect(url_for('appointment.view_appointments'))
        except Exception as e:
            db.session.rollback()
            flash('Error booking appointment. Please try again.', 'error')
    
    return render_template('appointment/book.html', form=form)


# Patient appointment booking disabled - patients managed by staff
# @bp.route('/book-patient', methods=['GET', 'POST'])
# @login_required
# @roles_required(UserRole.PATIENT)
# def book_patient_appointment():
#     """Book appointment for current patient - DISABLED."""
#     # Patient booking has been disabled
#     # Patients should contact reception for appointment booking
#     from flask import redirect, url_for, flash
#     flash('Patient booking is disabled. Please contact reception for appointment booking.', 'warning')
#     return redirect(url_for('main.index'))
#     """Book appointment for current patient."""
#     form = PatientAppointmentBookingForm()
#     
#     # Get patient profile
#     patient = Patient.query.filter_by(id=current_user.id).first()
#     if not patient:
#         flash('Patient profile not found. Please contact administration.', 'error')
#         return redirect(url_for('main.dashboard'))
#     
#     # Check if doctor_id is provided in query parameters
#     doctor_id = request.args.get('doctor_id', type=int)
#     pre_selected_doctor = None
#     
#     if doctor_id:
#         pre_selected_doctor = Doctor.query.get(doctor_id)
#         if not pre_selected_doctor:
#             flash('Selected doctor not found.', 'error')
#             return redirect(url_for('patient.dashboard'))
#     
#     if form.validate_on_submit():
#         # Check for appointment conflicts
#         appointment_datetime = datetime.combine(form.appointment_date.data, form.appointment_time.data)
#         
#         if check_appointment_conflict(
#             form.doctor_id.data, 
#             form.appointment_date.data, 
#             form.appointment_time.data, 
#             form.duration.data
#         ):
#             flash('The selected time slot is not available. Please choose another time.', 'error')
#             return render_template('appointment/book_patient.html', form=form, pre_selected_doctor=pre_selected_doctor)
#         
#         # Calculate fee
#         fee_amount = calculate_appointment_fee(form.doctor_id.data, form.duration.data)
#         
#         # Create appointment
#         appointment = Appointment(
#             patient_id=patient.id,
#             doctor_id=form.doctor_id.data,
#             appointment_date=appointment_datetime,
#             duration=form.duration.data,
#             fee_amount=fee_amount,
#             notes=form.notes.data,
#             created_by=current_user.id
#         )
#         
#         try:
#             db.session.add(appointment)
#             db.session.commit()
#             
#             # Create billing record for the appointment
#             try:
#                 billing = create_patient_bill(
#                     patient_id=patient.id,
#                     appointment_id=appointment.id,
#                     amount=fee_amount,
#                     description=f"Medical consultation - Appointment #{appointment.id}"
#                 )
#                 flash('Appointment booked successfully! You will receive a bill for this appointment.', 'success')
#             except Exception as billing_error:
#                 # Log the billing error but don't fail the appointment
#                 flash('Appointment booked successfully, but billing record creation failed. Please contact reception.', 'warning')
#             
#             return redirect(url_for('patient.dashboard'))
#         except Exception as e:
#             db.session.rollback()
#             flash('Error booking appointment. Please try again.', 'error')
#     
#     # If doctor_id is provided, pre-fill the form with that doctor
#     if doctor_id and request.method == 'GET':
#         form.doctor_id.data = doctor_id
#     
#     return render_template('appointment/book_patient.html', form=form, pre_selected_doctor=pre_selected_doctor)


@bp.route('/api/search-patients')
@login_required
@roles_required(UserRole.ADMIN, UserRole.RECEPTION_MANAGER, UserRole.DOCTOR, UserRole.NURSE)
def search_patients_api():
    """API endpoint to search for patients."""
    search_term = request.args.get('q', '').strip()
    
    if not search_term or len(search_term) < 2:
        return jsonify({
            'success': False,
            'error': 'Search term must be at least 2 characters'
        })
    
    try:
        from app.services.patient_service import PatientService
        
        # Search patients using the service
        patients = PatientService.search_patients({
            'name': search_term,
            'phone': search_term,
            'patient_id': search_term
        })
        
        # Limit results to prevent overwhelming the UI
        patients = patients[:20]
        
        patient_data = []
        for patient in patients:
            patient_data.append({
                'id': patient.id,
                'patient_id': patient.patient_id,
                'name': patient.full_name,
                'phone': patient.phone,
                'email': patient.email,
                'display_text': f"{patient.full_name} ({patient.patient_id}) - {patient.phone or patient.email or 'No contact'}"
            })
        
        return jsonify({
            'success': True,
            'patients': patient_data,
            'count': len(patient_data)
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Error searching patients'
        }), 500


@bp.route('/api/doctor-availability/<int:doctor_id>/<date>')
@login_required
def get_doctor_availability_api(doctor_id, date):
    """API endpoint to get doctor availability for a specific date."""
    try:
        appointment_date = datetime.strptime(date, '%Y-%m-%d').date()
        available_slots = get_doctor_availability(doctor_id, appointment_date)
        
        # Convert time objects to strings
        slots = [slot.strftime('%H:%M') for slot in available_slots]
        
        return jsonify({
            'success': True,
            'available_slots': slots
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Error fetching availability'
        }), 400


@bp.route('/list')
@login_required
def view_appointments():
    """View appointments based on user role."""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    # Base query
    query = Appointment.query
    
    # Filter based on user role
    if current_user.role == UserRole.DOCTOR:
        doctor = Doctor.query.filter_by(id=current_user.id).first()
        if doctor:
            query = query.filter_by(doctor_id=doctor.id)
        else:
            flash('Doctor profile not found.', 'error')
            return redirect(url_for('main.dashboard'))
    elif current_user.role == UserRole.PATIENT:
        # Patients are no longer system users - redirect to main page
        flash('Patient access is disabled. Please contact reception for appointment information.', 'warning')
        return redirect(url_for('main.index'))
    # Admin and Reception can see all appointments
    
    # Order by status priority first (SCHEDULED first), then by appointment date
    from sqlalchemy import case
    status_priority = case(
        (Appointment.status == AppointmentStatus.SCHEDULED, 1),
        (Appointment.status == AppointmentStatus.COMPLETED, 2),
        (Appointment.status == AppointmentStatus.CANCELLED, 3),
        (Appointment.status == AppointmentStatus.NO_SHOW, 4),
        else_=5
    )
    appointments = query.order_by(status_priority, Appointment.appointment_date.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('appointment/list.html', appointments=appointments)


@bp.route('/view/<int:appointment_id>')
@login_required
def view_appointment(appointment_id):
    """View specific appointment details."""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Check if user has permission to view this appointment
    if current_user.role == UserRole.DOCTOR:
        doctor = Doctor.query.filter_by(id=current_user.id).first()
        if not doctor or appointment.doctor_id != doctor.id:
            flash('You do not have permission to view this appointment.', 'error')
            return redirect(url_for('appointment.view_appointments'))
    elif current_user.role == UserRole.PATIENT:
        # Patients are no longer system users - redirect to main page
        flash('Patient access is disabled. Please contact reception for appointment information.', 'warning')
        return redirect(url_for('main.index'))
    
    return render_template('appointment/view.html', appointment=appointment)


@bp.route('/edit/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
@roles_required(UserRole.ADMIN, UserRole.RECEPTION_MANAGER, UserRole.DOCTOR)
def edit_appointment(appointment_id):
    """Edit appointment details."""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Check if doctor can only edit their own appointments
    if current_user.role == UserRole.DOCTOR:
        doctor = Doctor.query.filter_by(id=current_user.id).first()
        if not doctor or appointment.doctor_id != doctor.id:
            flash('You can only edit your own appointments.', 'error')
            return redirect(url_for('appointment.view_appointments'))
    
    form = AppointmentEditForm(obj=appointment)
    
    # Pre-populate form with current appointment data
    if request.method == 'GET':
        form.appointment_date.data = appointment.appointment_date.date()
        form.appointment_time.data = appointment.appointment_date.time()
        form.duration.data = appointment.duration
        form.fee_amount.data = appointment.fee_amount
        form.notes.data = appointment.notes
    
    if form.validate_on_submit():
        # Check for appointment conflicts (excluding current appointment)
        appointment_datetime = datetime.combine(form.appointment_date.data, form.appointment_time.data)
        
        if check_appointment_conflict(
            appointment.doctor_id, 
            form.appointment_date.data, 
            form.appointment_time.data, 
            form.duration.data,
            exclude_appointment_id=appointment_id
        ):
            flash('The selected time slot conflicts with another appointment.', 'error')
            return render_template('appointment/edit.html', form=form, appointment=appointment)
        
        # Additional validation for medical record fields
        if form.add_medical_record.data:
            # Validate that at least diagnosis is provided
            if not form.diagnosis.data or not form.diagnosis.data.strip():
                flash('Diagnosis is required when adding a medical record.', 'error')
                return render_template('appointment/edit.html', form=form, appointment=appointment)
            
            # Validate that at least one medical field has content
            medical_fields = [
                form.diagnosis.data,
                form.treatment.data,
                form.prescription.data,
                form.medical_notes.data
            ]
            if not any(field and field.strip() for field in medical_fields):
                flash('At least one medical field must be filled when adding a medical record.', 'error')
                return render_template('appointment/edit.html', form=form, appointment=appointment)
        
        try:
            # Start database transaction
            # Update appointment
            appointment.appointment_date = appointment_datetime
            appointment.duration = form.duration.data
            appointment.fee_amount = form.fee_amount.data or calculate_appointment_fee(appointment.doctor_id, form.duration.data)
            appointment.notes = form.notes.data
            
            # Handle medical record creation if requested
            medical_record = None
            if form.add_medical_record.data:
                # Create new medical record
                medical_record = MedicalRecord(
                    patient_id=appointment.patient_id,
                    doctor_id=appointment.doctor_id,
                    appointment_id=appointment.id,
                    diagnosis=form.diagnosis.data.strip(),
                    treatment=form.treatment.data.strip() if form.treatment.data else None,
                    prescription=form.prescription.data.strip() if form.prescription.data else None,
                    notes=form.medical_notes.data.strip() if form.medical_notes.data else None
                )
                
                # Add medical record to session
                db.session.add(medical_record)
            
            # Commit both appointment and medical record changes in single transaction
            db.session.commit()
            
            # Provide appropriate success message
            if medical_record:
                flash('Appointment updated successfully and medical record created!', 'success')
            else:
                flash('Appointment updated successfully!', 'success')
                
            return redirect(url_for('appointment.view_appointment', appointment_id=appointment_id))
            
        except Exception as e:
            db.session.rollback()
            # Log the error for debugging
            print(f"Error updating appointment with medical record: {str(e)}")
            flash('Error updating appointment. Please try again.', 'error')
    
    return render_template('appointment/edit.html', form=form, appointment=appointment)


@bp.route('/patient-edit/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
@roles_required(UserRole.PATIENT)
def patient_edit_appointment(appointment_id):
    """Allow patients to reschedule their own appointments - DISABLED."""
    # Patient functionality has been disabled - patients are managed by staff
    flash('Patient access is disabled. Please contact reception for appointment changes.', 'warning')
    return redirect(url_for('main.index'))


@bp.route('/debug/billing-status')
@login_required
@roles_required(UserRole.ADMIN, UserRole.RECEPTION_MANAGER)
def debug_billing_status():
    """Show detailed billing status for all appointments."""
    from app.models.financial import PatientBilling
    
    # Get all appointments with their billing status
    all_appointments = Appointment.query.all()
    
    appointment_data = []
    for appointment in all_appointments:
        billing_records = PatientBilling.query.filter_by(appointment_id=appointment.id).all()
        
        appointment_info = {
            'id': appointment.id,
            'patient': appointment.patient.user.username,
            'doctor': appointment.doctor.user.username,
            'date': appointment.appointment_date.strftime('%Y-%m-%d %H:%M'),
            'status': appointment.status.value,
            'fee': float(appointment.fee_amount),
            'billing_records': []
        }
        
        for billing in billing_records:
            appointment_info['billing_records'].append({
                'id': billing.id,
                'total_amount': float(billing.total_amount),
                'paid_amount': float(billing.paid_amount),
                'outstanding_balance': float(billing.outstanding_balance),
                'payment_status': billing.payment_status.value,
                'billing_date': billing.billing_date.strftime('%Y-%m-%d')
            })
        
        appointment_data.append(appointment_info)
    
    # Summary statistics
    total_appointments = len(all_appointments)
    cancelled_appointments = len([a for a in all_appointments if a.status == AppointmentStatus.CANCELLED])
    no_show_appointments = len([a for a in all_appointments if a.status == AppointmentStatus.NO_SHOW])
    scheduled_appointments = len([a for a in all_appointments if a.status == AppointmentStatus.SCHEDULED])
    completed_appointments = len([a for a in all_appointments if a.status == AppointmentStatus.COMPLETED])
    
    # Billing statistics
    all_billing = PatientBilling.query.all()
    pending_billing = len([b for b in all_billing if b.payment_status == PaymentStatus.PENDING])
    cancelled_billing = len([b for b in all_billing if b.payment_status == PaymentStatus.CANCELLED])
    paid_billing = len([b for b in all_billing if b.payment_status == PaymentStatus.PAID])
    
    summary = {
        'total_appointments': total_appointments,
        'cancelled_appointments': cancelled_appointments,
        'no_show_appointments': no_show_appointments,
        'scheduled_appointments': scheduled_appointments,
        'completed_appointments': completed_appointments,
        'total_billing_records': len(all_billing),
        'pending_billing': pending_billing,
        'cancelled_billing': cancelled_billing,
        'paid_billing': paid_billing
    }
    
    return jsonify({
        'summary': summary,
        'appointments': appointment_data
    })


@bp.route('/debug/fix-billing-now')
@login_required
@roles_required(UserRole.ADMIN, UserRole.RECEPTION_MANAGER)
def fix_billing_now():
    """Direct fix for billing records - accessible via URL."""
    try:
        from app.appointment.billing_utils import fix_all_cancelled_appointment_billing
        
        total_updated, total_cleared = fix_all_cancelled_appointment_billing()
        
        if total_updated > 0:
            flash(f'Successfully fixed {total_updated} billing records and cleared ${total_cleared:.2f} in outstanding balances.', 'success')
        else:
            flash('All billing records are already correct.', 'info')
        
        return jsonify({
            'success': True,
            'updated': total_updated,
            'cleared': total_cleared
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"DEBUG: Error in fix_billing_now: {str(e)}")
        flash(f'Error fixing billing records: {str(e)}', 'error')
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/debug/billing/<int:appointment_id>')
@login_required
@roles_required(UserRole.ADMIN, UserRole.RECEPTION_MANAGER)
def debug_billing(appointment_id):
    """Debug route to check billing records for an appointment."""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    from app.models.financial import PatientBilling
    billing_records = PatientBilling.query.filter_by(appointment_id=appointment.id).all()
    
    debug_info = {
        'appointment_id': appointment.id,
        'appointment_status': appointment.status.value,
        'billing_records_count': len(billing_records),
        'billing_records': []
    }
    
    for billing in billing_records:
        debug_info['billing_records'].append({
            'id': billing.id,
            'patient_id': billing.patient_id,
            'total_amount': float(billing.total_amount),
            'paid_amount': float(billing.paid_amount),
            'outstanding_balance': float(billing.outstanding_balance),
            'payment_status': billing.payment_status.value,
            'billing_date': billing.billing_date.isoformat(),
        })
    
    from flask import jsonify
    return jsonify(debug_info)


@bp.route('/cancel/<int:appointment_id>', methods=['POST'])
@login_required
def cancel_appointment(appointment_id):
    """Cancel an appointment."""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Check permissions
    can_cancel = False
    if current_user.role in [UserRole.ADMIN, UserRole.RECEPTION_MANAGER]:
        can_cancel = True
    elif current_user.role == UserRole.PATIENT:
        # Patients are no longer system users - redirect to main page
        flash('Patient access is disabled. Please contact reception for appointment management.', 'warning')
        return redirect(url_for('main.index'))
    elif current_user.role == UserRole.DOCTOR:
        doctor = Doctor.query.filter_by(id=current_user.id).first()
        if doctor and appointment.doctor_id == doctor.id:
            can_cancel = True
    
    if not can_cancel:
        flash('You do not have permission to cancel this appointment.', 'error')
        return redirect(url_for('appointment.view_appointments'))
    
    # Check if appointment can be cancelled
    if appointment.status == AppointmentStatus.CANCELLED:
        flash('This appointment is already cancelled.', 'warning')
        return redirect(url_for('appointment.view_appointments'))
    
    if appointment.status == AppointmentStatus.COMPLETED:
        flash('Completed appointments cannot be cancelled.', 'error')
        return redirect(url_for('appointment.view_appointments'))
    
    try:
        # Update appointment status
        appointment.status = AppointmentStatus.CANCELLED
        
        # Cancel associated billing records using utility function
        from app.appointment.billing_utils import cancel_appointment_billing
        
        cancelled_bills, total_cleared = cancel_appointment_billing(appointment.id)
        
        # Commit all changes
        db.session.commit()
        
        print(f"DEBUG: Committed changes - {cancelled_bills} bills updated, ${total_cleared:.2f} cleared")
        
        # Provide detailed feedback
        if cancelled_bills > 0:
            flash(f'Appointment cancelled successfully. {cancelled_bills} billing record(s) have been cancelled and ${total_cleared:.2f} in outstanding balances cleared.', 'success')
        else:
            flash('Appointment cancelled successfully.', 'success')
            
    except Exception as e:
        db.session.rollback()
        print(f"DEBUG: Error in cancel_appointment: {str(e)}")
        flash(f'Error cancelling appointment: {str(e)}. Please try again.', 'error')
    
    # Redirect based on user role
    if current_user.role == UserRole.PATIENT:
        # Patients are no longer system users - redirect to main page
        return redirect(url_for('main.index'))
    else:
        return redirect(url_for('appointment.view_appointments'))


@bp.route('/complete/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
@roles_required(UserRole.DOCTOR)
def complete_appointment(appointment_id):
    """Complete appointment with enhanced billing capabilities (Doctor only)."""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Check if doctor can complete this appointment
    doctor = Doctor.query.filter_by(id=current_user.id).first()
    if not doctor or appointment.doctor_id != doctor.id:
        flash('You can only complete your own appointments.', 'error')
        return redirect(url_for('appointment.view_appointments'))
    
    # Check if appointment is in correct status
    if appointment.status != AppointmentStatus.SCHEDULED:
        flash('Only scheduled appointments can be completed.', 'error')
        return redirect(url_for('appointment.view_appointment', appointment_id=appointment_id))
    
    form = EnhancedAppointmentCompletionForm()
    
    if request.method == 'POST':
        # Perform comprehensive server-side validation
        from app.utils.form_validation import validate_appointment_completion_form_comprehensive
        
        try:
            # Extract form data for validation
            form_data = {
                'diagnosis': request.form.get('diagnosis', '').strip(),
                'treatment': request.form.get('treatment', '').strip(),
                'prescription': request.form.get('prescription', '').strip(),
                'notes': request.form.get('notes', '').strip(),
                'follow_up_required': request.form.get('follow_up_required', 'no'),
                'follow_up_notes': request.form.get('follow_up_notes', '').strip(),
                'consultation_fee': request.form.get('consultation_fee', type=float),
                'original_fee': appointment.fee_amount,
                'billing_items': []
            }
            
            # Extract additional billing items from form data
            item_index = 0
            while True:
                description_key = f'additional_items-{item_index}-description'
                amount_key = f'additional_items-{item_index}-amount'
                
                description = request.form.get(description_key, '').strip()
                amount = request.form.get(amount_key, type=float)
                
                if not description and not amount:
                    break
                    
                form_data['billing_items'].append({
                    'description': description,
                    'amount': amount
                })
                
                item_index += 1
            
            # Perform comprehensive validation
            validation_result = validate_appointment_completion_form_comprehensive(form_data)
            
            # Handle validation errors
            if not validation_result.is_valid:
                for error in validation_result.errors:
                    flash(error, 'error')
                return render_template('appointment/complete_enhanced.html', form=form, appointment=appointment)
            
            # Handle validation warnings
            if validation_result.has_warnings():
                for warning in validation_result.warnings:
                    flash(warning, 'warning')
            
            # Proceed with completion since custom validation passed
            # (We skip WTForms validate_on_submit() since we're doing custom validation
            #  and handling billing items manually via JavaScript)
            try:
                # Start database transaction
                # Update appointment status
                appointment.status = AppointmentStatus.COMPLETED
                
                # Create medical record with validated data
                medical_record = MedicalRecord(
                    patient_id=appointment.patient_id,
                    doctor_id=appointment.doctor_id,
                    appointment_id=appointment_id,
                    diagnosis=validation_result.data['diagnosis'],
                    treatment=validation_result.data.get('treatment', ''),
                    prescription=validation_result.data.get('prescription', ''),
                    notes=validation_result.data.get('notes', ''),
                    follow_up_required=(validation_result.data['follow_up_required'] == 'yes'),
                    follow_up_notes=validation_result.data.get('follow_up_notes') if validation_result.data['follow_up_required'] == 'yes' else None
                )
                
                # Add follow-up notes to appointment notes if needed
                if validation_result.data['follow_up_required'] == 'yes' and validation_result.data.get('follow_up_notes'):
                    follow_up_text = f"\n\nFollow-up Required: {validation_result.data['follow_up_notes']}"
                    appointment.notes = (appointment.notes or '') + follow_up_text
                
                # Process enhanced billing data using validated data
                consultation_fee = validation_result.data.get('consultation_fee', appointment.fee_amount)
                additional_items_data = validation_result.data.get('billing_items', [])
                
                # Process billing using utility functions
                from app.appointment.utils import process_appointment_completion_billing
                
                # Process billing with validated data
                billing_success, billing_message, items_created = process_appointment_completion_billing(
                    appointment_id=appointment_id,
                    consultation_fee=consultation_fee,
                    additional_items_data=additional_items_data
                )
                
                if not billing_success:
                    flash(f'Error processing billing: {billing_message}', 'error')
                    return render_template('appointment/complete_enhanced.html', form=form, appointment=appointment)
                
                # Add medical record to session
                db.session.add(medical_record)
                
                # Commit all changes
                db.session.commit()
                
                # Provide success message with billing details
                success_message = 'Appointment completed successfully with medical notes!'
                if items_created > 0:
                    success_message += f' {items_created} additional billing item(s) added.'
                if validation_result.has_warnings():
                    success_message += ' Please review any warnings noted above.'
                
                flash(success_message, 'success')
                return redirect(url_for('appointment.view_appointment', appointment_id=appointment_id))
                
            except Exception as e:
                db.session.rollback()
                current_app.logger.error(f'Error completing appointment {appointment_id}: {str(e)}', exc_info=True)
                flash(f'Error completing appointment: {str(e)}. Please try again.', 'error')
                return render_template('appointment/complete_enhanced.html', form=form, appointment=appointment)
                        
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f'Validation error for appointment {appointment_id}: {str(e)}', exc_info=True)
            import traceback
            current_app.logger.error(f'Traceback: {traceback.format_exc()}')
            flash(f'Validation error occurred: {str(e)}. Please check your input and try again.', 'error')
    
    return render_template('appointment/complete_enhanced.html', form=form, appointment=appointment)
            
   


@bp.route('/update-status/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
@roles_required(UserRole.ADMIN, UserRole.DOCTOR, UserRole.RECEPTION_MANAGER)
def update_appointment_status(appointment_id):
    """Update appointment status."""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Check if doctor can only update their own appointments
    if current_user.role == UserRole.DOCTOR:
        doctor = Doctor.query.filter_by(id=current_user.id).first()
        if not doctor or appointment.doctor_id != doctor.id:
            flash('You can only update your own appointments.', 'error')
            return redirect(url_for('appointment.view_appointments'))
    
    form = AppointmentStatusForm()
    
    if form.validate_on_submit():
        old_status = appointment.status
        new_status = AppointmentStatus(form.status.data)
        
        appointment.status = new_status
        if form.notes.data:
            appointment.notes = form.notes.data
        
        try:
            # If status is being changed to CANCELLED or NO_SHOW, handle billing
            if (new_status in [AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW] and 
                old_status not in [AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW]):
                
                from app.appointment.billing_utils import cancel_appointment_billing
                
                cancelled_bills, total_cleared = cancel_appointment_billing(appointment.id)
                
                db.session.commit()
                
                status_name = "cancelled" if new_status == AppointmentStatus.CANCELLED else "marked as no-show"
                
                if cancelled_bills > 0:
                    flash(f'Appointment {status_name}. {cancelled_bills} billing record(s) have been cancelled and ${total_cleared:.2f} in outstanding balances cleared.', 'success')
                else:
                    flash(f'Appointment {status_name} successfully.', 'success')
            else:
                db.session.commit()
                flash('Appointment status updated successfully!', 'success')
                
            return redirect(url_for('appointment.view_appointment', appointment_id=appointment_id))
        except Exception as e:
            db.session.rollback()
            flash('Error updating appointment status. Please try again.', 'error')
    
    # Pre-populate form
    form.status.data = appointment.status.value
    form.notes.data = appointment.notes
    
    return render_template('appointment/update_status.html', form=form, appointment=appointment)