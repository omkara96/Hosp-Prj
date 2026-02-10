"""
Reception Blueprint Routes

This module contains reception manager routes including
appointment management, patient fee tracking, and reception dashboard.
"""

from datetime import datetime, date, timedelta
from flask import render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from sqlalchemy import and_, or_, desc
from app import db
from app.reception import bp
from app.utils.decorators import reception_required
from app.models.user import User, Patient, Doctor, UserRole
from app.models.patient import StandalonePatient
from app.services.patient_service import PatientService
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import PatientBilling, PaymentStatus, Transaction, TransactionType
from app.reception.forms import PaymentProcessingForm, PatientSearchForm, PatientUpdateForm, DoctorCreationForm, StandalonePatientForm
from app.appointment.forms import AppointmentBookingForm
from app.financial.forms import PaymentForm


@bp.route('/dashboard')
@login_required
@reception_required
def dashboard():
    """Reception manager dashboard route with appointment management and patient fee tracking."""
    # Get today's appointments
    today = date.today()
    today_appointments = Appointment.query.filter(
        and_(
            db.func.date(Appointment.appointment_date) == today,
            Appointment.status == AppointmentStatus.SCHEDULED
        )
    ).order_by(Appointment.appointment_date).limit(10).all()
    
    # Get pending payments (excluding cancelled billing records)
    pending_payments = PatientBilling.query.filter(
        PatientBilling.payment_status.in_([PaymentStatus.PENDING, PaymentStatus.PARTIAL])
    ).order_by(desc(PatientBilling.billing_date)).limit(10).all()
    
    # Get recent appointments (last 7 days)
    week_ago = today - timedelta(days=7)
    recent_appointments = Appointment.query.filter(
        Appointment.appointment_date >= week_ago
    ).count()
    
    # Get total outstanding balance (excluding cancelled billing records)
    outstanding_balance = db.session.query(
        db.func.sum(PatientBilling.outstanding_balance)
    ).filter(
        PatientBilling.payment_status.in_([PaymentStatus.PENDING, PaymentStatus.PARTIAL])
    ).scalar() or 0
    
    # Get today's revenue
    today_revenue = db.session.query(
        db.func.sum(Transaction.amount)
    ).filter(
        and_(
            Transaction.transaction_type == TransactionType.INCOME,
            db.func.date(Transaction.transaction_date) == today
        )
    ).scalar() or 0
    
    return render_template('reception/dashboard.html', 
                         title='Reception Dashboard',
                         today_appointments=today_appointments,
                         pending_payments=pending_payments,
                         recent_appointments=recent_appointments,
                         outstanding_balance=outstanding_balance,
                         today_revenue=today_revenue)


@bp.route('/fix_billing')
@login_required
@reception_required
def fix_billing():
    """Fix billing records for cancelled appointments."""
    try:
        from app.appointment.billing_utils import fix_all_cancelled_appointment_billing
        
        total_updated, total_cleared = fix_all_cancelled_appointment_billing()
        
        if total_updated > 0:
            flash(f'Successfully fixed {total_updated} billing records and cleared ${total_cleared:.2f} in outstanding balances.', 'success')
        else:
            flash('All billing records are already correct.', 'info')
            
    except Exception as e:
        db.session.rollback()
        flash(f'Error fixing billing records: {str(e)}', 'error')
    
    return redirect(url_for('reception.dashboard'))


@bp.route('/appointments')
@login_required
@reception_required
def appointments():
    """View and manage appointments."""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'all')
    date_filter = request.args.get('date', '')
    
    query = Appointment.query
    
    # Apply status filter
    if status_filter != 'all':
        try:
            status = AppointmentStatus(status_filter.upper())
            query = query.filter(Appointment.status == status)
        except ValueError:
            pass
    
    # Apply date filter
    if date_filter:
        try:
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            query = query.filter(db.func.date(Appointment.appointment_date) == filter_date)
        except ValueError:
            pass
    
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
    appointments = query.order_by(status_priority, Appointment.appointment_date.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('reception/appointments.html',
                         title='Manage Appointments',
                         appointments=appointments,
                         status_filter=status_filter,
                         date_filter=date_filter)


@bp.route('/book_appointment', methods=['GET', 'POST'])
@login_required
@reception_required
def book_appointment():
    """Book appointment for patient."""
    form = AppointmentBookingForm()
    
    if form.validate_on_submit():
        # Check for appointment conflicts
        appointment_datetime = datetime.combine(
            form.appointment_date.data,
            form.appointment_time.data
        )
        
        # Check if doctor is available
        existing_appointment = Appointment.query.filter(
            and_(
                Appointment.doctor_id == form.doctor_id.data,
                Appointment.appointment_date == appointment_datetime,
                Appointment.status == AppointmentStatus.SCHEDULED
            )
        ).first()
        
        if existing_appointment:
            flash('Doctor is not available at the selected time.', 'error')
        else:
            # Get doctor's consultation fee
            doctor = Doctor.query.get(form.doctor_id.data)
            
            # Create appointment
            appointment = Appointment(
                patient_id=form.patient_id.data,
                doctor_id=form.doctor_id.data,
                appointment_date=appointment_datetime,
                duration=form.duration.data,
                fee_amount=doctor.consultation_fee,
                notes=form.notes.data,
                created_by=current_user.id
            )
            
            db.session.add(appointment)
            db.session.commit()
            
            # Create billing record
            billing = PatientBilling(
                patient_id=form.patient_id.data,
                appointment_id=appointment.id,
                total_amount=doctor.consultation_fee,
                outstanding_balance=doctor.consultation_fee
            )
            
            db.session.add(billing)
            db.session.commit()
            
            flash('Appointment booked successfully!', 'success')
            return redirect(url_for('reception.appointments'))
    
    return render_template('reception/book_appointment.html',
                         title='Book Appointment',
                         form=form)


@bp.route('/patients')
@login_required
@reception_required
def patients():
    """View and manage patient information."""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    # Use the new standalone patient model
    if search:
        # Search using PatientService
        search_criteria = {
            'name': search,
            'phone': search,
            'email': search,
            'patient_id': search
        }
        all_patients = PatientService.search_patients(search_criteria)
        
        # Manual pagination for search results
        per_page = 20
        total = len(all_patients)
        start = (page - 1) * per_page
        end = start + per_page
        patients_items = all_patients[start:end]
        
        # Create a simple pagination object
        class SimplePagination:
            def __init__(self, items, page, per_page, total):
                self.items = items
                self.page = page
                self.per_page = per_page
                self.total = total
                self.pages = (total + per_page - 1) // per_page
                self.has_prev = page > 1
                self.has_next = page < self.pages
                self.prev_num = page - 1 if self.has_prev else None
                self.next_num = page + 1 if self.has_next else None
            
            def iter_pages(self):
                for num in range(1, self.pages + 1):
                    yield num
        
        patients = SimplePagination(patients_items, page, per_page, total)
    else:
        # Get all patients with pagination
        per_page = 20
        offset = (page - 1) * per_page
        patients_items = PatientService.get_all_patients(limit=per_page, offset=offset)
        total = PatientService.get_patient_count()
        
        class SimplePagination:
            def __init__(self, items, page, per_page, total):
                self.items = items
                self.page = page
                self.per_page = per_page
                self.total = total
                self.pages = (total + per_page - 1) // per_page
                self.has_prev = page > 1
                self.has_next = page < self.pages
                self.prev_num = page - 1 if self.has_prev else None
                self.next_num = page + 1 if self.has_next else None
            
            def iter_pages(self):
                for num in range(1, self.pages + 1):
                    yield num
        
        patients = SimplePagination(patients_items, page, per_page, total)
    
    return render_template('reception/patients.html',
                         title='Manage Patients',
                         patients=patients,
                         search=search)


@bp.route('/patient/<int:patient_id>')
@login_required
@reception_required
def patient_detail(patient_id):
    """View detailed patient information."""
    patient = PatientService.get_patient(patient_id)
    if not patient:
        flash('Patient not found.', 'error')
        return redirect(url_for('reception.patients'))
    
    # Get patient's appointments (will need to be updated when appointment model is migrated)
    appointments = Appointment.query.filter_by(patient_id=patient_id).order_by(
        desc(Appointment.appointment_date)
    ).limit(10).all()
    
    # Get patient's billing records (will need to be updated when billing model is migrated)
    billing_records = PatientBilling.query.filter_by(patient_id=patient_id).order_by(
        desc(PatientBilling.billing_date)
    ).limit(10).all()
    
    # Calculate total outstanding balance
    outstanding_balance = db.session.query(
        db.func.sum(PatientBilling.outstanding_balance)
    ).filter(
        and_(
            PatientBilling.patient_id == patient_id,
            PatientBilling.payment_status.in_([PaymentStatus.PENDING, PaymentStatus.PARTIAL])
        )
    ).scalar() or 0
    
    return render_template('reception/patient_detail.html',
                         title=f'Patient: {patient.full_name}',
                         patient=patient,
                         appointments=appointments,
                         billing_records=billing_records,
                         outstanding_balance=outstanding_balance)


@bp.route('/patient/<int:patient_id>/edit', methods=['GET', 'POST'])
@login_required
@reception_required
def edit_patient(patient_id):
    """Edit patient information."""
    patient = PatientService.get_patient(patient_id)
    if not patient:
        flash('Patient not found.', 'error')
        return redirect(url_for('reception.patients'))
    
    form = StandalonePatientForm(obj=patient)
    
    if form.validate_on_submit():
        try:
            # Prepare update data
            patient_data = {
                'first_name': form.first_name.data,
                'last_name': form.last_name.data,
                'email': form.email.data,
                'phone': form.phone.data,
                'address': form.address.data,
                'date_of_birth': form.date_of_birth.data,
                'gender': form.gender.data,
                'emergency_contact': form.emergency_contact.data,
                'emergency_phone': form.emergency_phone.data,
                'medical_history': form.medical_history.data
            }
            
            # Update patient using service
            updated_patient = PatientService.update_patient(patient_id, patient_data)
            
            if updated_patient:
                flash('Patient information updated successfully!', 'success')
                return redirect(url_for('reception.patient_detail', patient_id=patient_id))
            else:
                flash('Failed to update patient information.', 'error')
        except ValueError as e:
            flash(f'Error updating patient: {str(e)}', 'error')
        except Exception as e:
            flash(f'Unexpected error: {str(e)}', 'error')
    
    return render_template('reception/edit_patient.html',
                         title=f'Edit Patient: {patient.full_name}',
                         form=form,
                         patient=patient)


@bp.route('/billing')
@login_required
@reception_required
def billing():
    """View patient billing and outstanding payments."""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'all')
    
    query = PatientBilling.query
    
    # Apply status filter
    if status_filter != 'all':
        try:
            status = PaymentStatus(status_filter.upper())
            query = query.filter(PatientBilling.payment_status == status)
        except ValueError:
            pass
    
    billing_records = query.order_by(desc(PatientBilling.billing_date)).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('reception/billing.html',
                         title='Patient Billing',
                         billing_records=billing_records,
                         status_filter=status_filter)


@bp.route('/process_payment/<int:billing_id>', methods=['GET', 'POST'])
@login_required
@reception_required
def process_payment(billing_id):
    """Process payment for patient billing."""
    billing = PatientBilling.query.get_or_404(billing_id)
    form = PaymentForm()
    form.billing_id.data = billing_id
    
    if form.validate_on_submit():
        payment_amount = form.payment_amount.data
        
        # Validate payment amount
        if payment_amount > billing.outstanding_balance:
            flash('Payment amount cannot exceed outstanding balance.', 'error')
        else:
            # Update billing record
            billing.paid_amount += payment_amount
            billing.outstanding_balance -= payment_amount
            
            # Update payment status
            if billing.outstanding_balance == 0:
                billing.payment_status = PaymentStatus.PAID
            elif billing.paid_amount > 0:
                billing.payment_status = PaymentStatus.PARTIAL
            
            # Create transaction record
            transaction = Transaction(
                transaction_type=TransactionType.INCOME,
                category='Patient Payment',
                amount=payment_amount,
                description=f'Payment from {billing.patient.user.username} - {form.notes.data or "Payment processed"}',
                reference_id=billing_id,
                processed_by=current_user.id,
                transaction_date=datetime.utcnow()
            )
            
            db.session.add(transaction)
            db.session.commit()
            
            flash(f'Payment of ₹ {payment_amount} processed successfully!', 'success')
            return redirect(url_for('reception.billing'))
    
    return render_template('reception/process_payment.html',
                         title='Process Payment',
                         form=form,
                         billing=billing)


@bp.route('/reports')
@login_required
@reception_required
def reports():
    """Generate reception reports."""
    # Get date range from request
    start_date = request.args.get('start_date', date.today().strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', date.today().strftime('%Y-%m-%d'))
    
    try:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    except ValueError:
        start_date = date.today()
        end_date = date.today()
    
    # Appointments summary
    appointments_count = Appointment.query.filter(
        and_(
            db.func.date(Appointment.appointment_date) >= start_date,
            db.func.date(Appointment.appointment_date) <= end_date
        )
    ).count()
    
    # Revenue summary
    revenue = db.session.query(
        db.func.sum(Transaction.amount)
    ).filter(
        and_(
            Transaction.transaction_type == TransactionType.INCOME,
            db.func.date(Transaction.transaction_date) >= start_date,
            db.func.date(Transaction.transaction_date) <= end_date
        )
    ).scalar() or 0
    
    # Outstanding payments
    outstanding_payments = db.session.query(
        db.func.sum(PatientBilling.outstanding_balance)
    ).filter(
        PatientBilling.payment_status.in_([PaymentStatus.PENDING, PaymentStatus.PARTIAL])
    ).scalar() or 0
    
    return render_template('reception/reports.html',
                         title='Reception Reports',
                         start_date=start_date,
                         end_date=end_date,
                         appointments_count=appointments_count,
                         revenue=revenue,
                         outstanding_payments=outstanding_payments)


@bp.route('/create_patient', methods=['GET', 'POST'])
@login_required
@reception_required
def create_patient():
    """Create new standalone patient (reception manager only)."""
    form = StandalonePatientForm()
    
    if form.validate_on_submit():
        try:
            # Prepare patient data
            patient_data = {
                'first_name': form.first_name.data,
                'last_name': form.last_name.data,
                'email': form.email.data,
                'phone': form.phone.data,
                'address': form.address.data,
                'date_of_birth': form.date_of_birth.data,
                'gender': form.gender.data,
                'emergency_contact': form.emergency_contact.data,
                'emergency_phone': form.emergency_phone.data,
                'medical_history': form.medical_history.data
            }
            
            # Create patient using service
            patient = PatientService.create_patient(patient_data)
            
            flash(f'Patient {patient.full_name} (ID: {patient.patient_id}) created successfully!', 'success')
            return redirect(url_for('reception.patients'))
            
        except ValueError as e:
            flash(f'Error creating patient: {str(e)}', 'error')
        except Exception as e:
            flash(f'Unexpected error creating patient: {str(e)}', 'error')
    
    return render_template('reception/create_patient.html', title='Create Patient', form=form)


@bp.route('/create_doctor', methods=['GET', 'POST'])
@login_required
@reception_required
def create_doctor():
    """Create new doctor (reception manager only)."""
    from app.services.user_creation import UserCreationService
    
    form = DoctorCreationForm()
    
    if form.validate_on_submit():
        try:
            # Validate role creation permissions
            role = UserRole.DOCTOR
            if not UserCreationService.can_create_user(current_user.role, role):
                flash('You do not have permission to create doctor accounts.', 'error')
                return render_template('reception/create_doctor.html', title='Create Doctor', form=form)
            
            # Prepare doctor profile data
            profile_data = {
                'specialization': form.specialization.data,
                'license_number': form.license_number.data,
                'phone': form.phone.data,
                'consultation_fee': form.consultation_fee.data
            }
            
            # Create user using UserCreationService
            success, user, message = UserCreationService.create_user(
                username=form.username.data,
                email=form.email.data,
                password=form.password.data,
                role=role,
                creator=current_user,
                is_self_registration=False
            )
            
            if success:
                # Create doctor profile
                UserCreationService.create_role_profile(user, profile_data)
                
                db.session.commit()
                
                # Enhanced success message indicating immediate activation
                if user.approval_status == ApprovalStatus.APPROVED:
                    flash(f'{message} The doctor can login immediately.', 'success')
                else:
                    flash(message, 'info')
                    
                return redirect(url_for('reception.dashboard'))
            else:
                flash(message, 'error')
                
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating doctor: {str(e)}', 'error')
    
    return render_template('reception/create_doctor.html', title='Create Doctor', form=form)


@bp.route('/api/search_patients')
@login_required
@reception_required
def search_patients():
    """API endpoint to search patients by phone, name, or patient ID."""
    search_term = request.args.get('q', '').strip()
    
    if not search_term or len(search_term) < 2:
        return jsonify([])
    
    # Search patients using PatientService
    search_criteria = {
        'name': search_term,
        'phone': search_term,
        'email': search_term,
        'patient_id': search_term
    }
    
    patients = PatientService.search_patients(search_criteria)[:10]  # Limit to 10 results
    
    results = []
    for patient in patients:
        results.append({
            'id': patient.id,
            'patient_id': patient.patient_id,
            'full_name': patient.full_name,
            'email': patient.email or 'N/A',
            'phone': patient.phone or 'N/A',
            'display_text': f"{patient.full_name} ({patient.patient_id}) - {patient.phone or patient.email}"
        })
    
    return jsonify(results)