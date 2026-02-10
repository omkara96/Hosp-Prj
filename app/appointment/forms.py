"""
Appointment Forms

This module contains forms for appointment booking and management.
"""

from datetime import datetime, date, time
from flask_wtf import FlaskForm
from wtforms import SelectField, DateField, TimeField, TextAreaField, HiddenField, DecimalField, StringField, BooleanField, FieldList, FormField
from wtforms.validators import DataRequired, Optional, ValidationError, NumberRange, Length
from app.models.user import Doctor
from app.models.patient import StandalonePatient
from app.models.appointment import Appointment, AppointmentStatus


class PatientSearchForm(FlaskForm):
    """Form for searching patients by phone or username."""
    search_term = StringField('Search Patient', validators=[DataRequired()],
                             render_kw={"placeholder": "Enter phone number or username..."})


class AppointmentBookingForm(FlaskForm):
    """Form for booking new appointments."""
    doctor_id = SelectField('Doctor', coerce=int, validators=[Optional()])
    patient_id = SelectField('Patient', coerce=int, validators=[Optional()])
    appointment_date = DateField('Appointment Date', validators=[DataRequired()])
    appointment_time = TimeField('Appointment Time', validators=[DataRequired()])
    duration = SelectField('Duration (minutes)', 
                          choices=[(30, '30 minutes'), (45, '45 minutes'), (60, '1 hour')],
                          coerce=int, default=30, validators=[DataRequired()])
    notes = TextAreaField('Notes', validators=[Optional()])
    
    def __init__(self, *args, **kwargs):
        self.is_doctor_with_patient = kwargs.pop('is_doctor_with_patient', False)
        super(AppointmentBookingForm, self).__init__(*args, **kwargs)
        # Populate doctor choices
        self.doctor_id.choices = [(0, 'Select Doctor')] + [
            (doctor.id, f"Dr. {doctor.user.username} - {doctor.specialization}")
            for doctor in Doctor.query.join(Doctor.user).filter_by(is_active=True).all()
        ]
        # Populate patient choices - show all patients for admin/reception
        self.patient_id.choices = [(0, 'Select Patient')] + [
            (patient.id, f"{patient.full_name} - {patient.phone or patient.email or patient.patient_id}")
            for patient in StandalonePatient.query.order_by(StandalonePatient.created_at.desc()).all()
        ]
    
    def validate_appointment_date(self, field):
        """Validate that appointment date is not in the past."""
        if field.data < date.today():
            raise ValidationError('Appointment date cannot be in the past.')
    
    def validate_appointment_time(self, field):
        """Validate appointment time based on date."""
        if self.appointment_date.data == date.today():
            if field.data <= datetime.now().time():
                raise ValidationError('Appointment time must be in the future.')
    
    def validate_doctor_id(self, field):
        """Validate doctor selection (only if not pre-filled for doctor)."""
        if not self.is_doctor_with_patient and field.data == 0:
            raise ValidationError('Please select a doctor.')
    
    def validate_patient_id(self, field):
        """Validate patient selection (only if not pre-filled for doctor)."""
        if not self.is_doctor_with_patient and field.data == 0:
            raise ValidationError('Please select a patient.')


class ReceptionAppointmentBookingForm(FlaskForm):
    """Enhanced form for reception with patient search functionality."""
    doctor_id = SelectField('Doctor', coerce=int, validators=[DataRequired()])
    patient_id = SelectField('Patient', coerce=int, validators=[DataRequired()])
    appointment_date = DateField('Appointment Date', validators=[DataRequired()])
    appointment_time = TimeField('Appointment Time', validators=[DataRequired()])
    duration = SelectField('Duration (minutes)', 
                          choices=[(30, '30 minutes'), (45, '45 minutes'), (60, '1 hour')],
                          coerce=int, default=30, validators=[DataRequired()])
    notes = TextAreaField('Notes', validators=[Optional()])
    
    def __init__(self, *args, **kwargs):
        super(ReceptionAppointmentBookingForm, self).__init__(*args, **kwargs)
        # Populate doctor choices
        self.doctor_id.choices = [(0, 'Select Doctor')] + [
            (doctor.id, f"Dr. {doctor.user.username} - {doctor.specialization}")
            for doctor in Doctor.query.join(Doctor.user).filter_by(is_active=True).all()
        ]
        # Populate patient choices - will be updated via AJAX for reception
        self.patient_id.choices = [(0, 'Search and select patient')]
    
    def validate_appointment_date(self, field):
        """Validate that appointment date is not in the past."""
        if field.data < date.today():
            raise ValidationError('Appointment date cannot be in the past.')
    
    def validate_appointment_time(self, field):
        """Validate appointment time based on date."""
        if self.appointment_date.data == date.today():
            if field.data <= datetime.now().time():
                raise ValidationError('Appointment time must be in the future.')
    
    def validate_doctor_id(self, field):
        """Validate doctor selection."""
        if field.data == 0:
            raise ValidationError('Please select a doctor.')
    
    def validate_patient_id(self, field):
        """Validate patient selection."""
        if field.data == 0:
            raise ValidationError('Please select a patient.')


class PatientAppointmentBookingForm(FlaskForm):
    """Simplified form for patients to book their own appointments."""
    doctor_id = SelectField('Doctor', coerce=int, validators=[DataRequired()])
    appointment_date = DateField('Appointment Date', validators=[DataRequired()])
    appointment_time = TimeField('Appointment Time', validators=[DataRequired()])
    duration = SelectField('Duration (minutes)', 
                          choices=[(30, '30 minutes'), (45, '45 minutes'), (60, '1 hour')],
                          coerce=int, default=30, validators=[DataRequired()])
    notes = TextAreaField('Notes', validators=[Optional()])
    
    def __init__(self, *args, **kwargs):
        super(PatientAppointmentBookingForm, self).__init__(*args, **kwargs)
        # Populate doctor choices
        self.doctor_id.choices = [(0, 'Select Doctor')] + [
            (doctor.id, f"Dr. {doctor.user.username} - {doctor.specialization}")
            for doctor in Doctor.query.join(Doctor.user).filter_by(is_active=True).all()
        ]
    
    def validate_appointment_date(self, field):
        """Validate that appointment date is not in the past."""
        if field.data < date.today():
            raise ValidationError('Appointment date cannot be in the past.')
    
    def validate_appointment_time(self, field):
        """Validate appointment time based on date."""
        if self.appointment_date.data == date.today():
            if field.data <= datetime.now().time():
                raise ValidationError('Appointment time must be in the future.')
    
    def validate_doctor_id(self, field):
        """Validate doctor selection."""
        if field.data == 0:
            raise ValidationError('Please select a doctor.')


class AppointmentStatusForm(FlaskForm):
    """Form for updating appointment status."""
    status = SelectField('Status', 
                        choices=[
                            ('SCHEDULED', 'Scheduled'),
                            ('COMPLETED', 'Completed'),
                            ('CANCELLED', 'Cancelled'),
                            ('NO_SHOW', 'No Show')
                        ],
                        validators=[DataRequired()])
    notes = TextAreaField('Notes', validators=[Optional()])


class BillingItemForm(FlaskForm):
    """Sub-form for individual billing items."""
    description = StringField('Description', validators=[DataRequired(), Length(max=200)],
                             render_kw={"placeholder": "Enter item description..."})
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0.01, max=99999.99)],
                         render_kw={"placeholder": "0.00", "step": "0.01"})


class EnhancedAppointmentCompletionForm(FlaskForm):
    """Enhanced form for completing appointments with billing capabilities."""
    # Medical fields
    diagnosis = TextAreaField('Diagnosis', validators=[DataRequired()], 
                             render_kw={"placeholder": "Enter diagnosis..."})
    treatment = TextAreaField('Treatment', validators=[Optional()],
                             render_kw={"placeholder": "Treatment provided..."})
    prescription = TextAreaField('Prescription', validators=[Optional()],
                                render_kw={"placeholder": "Medications prescribed..."})
    notes = TextAreaField('Additional Notes', validators=[Optional()],
                         render_kw={"placeholder": "Additional medical notes..."})
    follow_up_required = SelectField('Follow-up Required', 
                                   choices=[('no', 'No'), ('yes', 'Yes')],
                                   default='no')
    follow_up_notes = TextAreaField('Follow-up Notes', validators=[Optional()],
                                   render_kw={"placeholder": "Follow-up instructions..."})
    
    # Enhanced billing fields
    consultation_fee = DecimalField('Consultation Fee', validators=[NumberRange(min=0, max=99999.99)],
                                   render_kw={"placeholder": "0.00", "step": "0.01"})
    additional_items = FieldList(FormField(BillingItemForm), min_entries=0, max_entries=10)
    
    def validate_consultation_fee(self, field):
        """Validate consultation fee is a positive number."""
        if field.data is not None and field.data < 0:
            raise ValidationError('Consultation fee must be a positive amount.')
        
        if field.data is not None and field.data > 99999.99:
            raise ValidationError('Consultation fee cannot exceed ₹99,999.99.')
    
    def validate_additional_items(self, field):
        """Validate additional billing items."""
        errors = []
        
        for i, item_form in enumerate(field):
            description = item_form.description.data
            amount = item_form.amount.data
            
            # Skip empty items
            if not description and not amount:
                continue
            
            # Validate item consistency
            if description and not amount:
                errors.append(f'Item {i+1}: Amount is required when description is provided.')
            elif amount and not description:
                errors.append(f'Item {i+1}: Description is required when amount is provided.')
            elif amount and amount <= 0:
                errors.append(f'Item {i+1}: Amount must be greater than zero.')
            elif amount and amount > 99999.99:
                errors.append(f'Item {i+1}: Amount cannot exceed ₹99,999.99.')
            elif description and len(description.strip()) > 200:
                errors.append(f'Item {i+1}: Description cannot exceed 200 characters.')
        
        if errors:
            raise ValidationError(' '.join(errors))
    
    def validate_follow_up_notes(self, field):
        """Validate follow-up notes consistency."""
        if self.follow_up_required.data == 'yes' and not field.data:
            raise ValidationError('Follow-up notes are required when follow-up is marked as needed.')
    
    def validate_diagnosis(self, field):
        """Enhanced diagnosis validation."""
        if not field.data or not field.data.strip():
            raise ValidationError('Diagnosis is required.')
        
        if len(field.data.strip()) > 1000:
            raise ValidationError('Diagnosis cannot exceed 1000 characters.')
        
        # Basic content validation
        diagnosis = field.data.strip().lower()
        if len(diagnosis) < 3:
            raise ValidationError('Diagnosis must be at least 3 characters long.')
    
    def validate_treatment(self, field):
        """Validate treatment field."""
        if field.data and len(field.data.strip()) > 1000:
            raise ValidationError('Treatment description cannot exceed 1000 characters.')
    
    def validate_prescription(self, field):
        """Validate prescription field."""
        if field.data and len(field.data.strip()) > 500:
            raise ValidationError('Prescription cannot exceed 500 characters.')
    
    def validate_notes(self, field):
        """Validate additional notes field."""
        if field.data and len(field.data.strip()) > 1000:
            raise ValidationError('Additional notes cannot exceed 1000 characters.')
    
    def get_billing_total(self):
        """Calculate total billing amount from form data."""
        consultation_fee = self.consultation_fee.data or 0
        additional_total = 0
        
        for item_form in self.additional_items:
            if item_form.amount.data:
                additional_total += item_form.amount.data
        
        return consultation_fee + additional_total
    
    def get_validation_summary(self):
        """Get a summary of validation issues for user feedback."""
        summary = {
            'errors': [],
            'warnings': [],
            'billing_total': self.get_billing_total()
        }
        
        # Check for potential issues
        if self.follow_up_required.data == 'yes' and not self.follow_up_notes.data:
            summary['warnings'].append('Follow-up is required but no follow-up notes provided.')
        
        if self.consultation_fee.data and self.consultation_fee.data == 0:
            summary['warnings'].append('Consultation fee is set to zero.')
        
        billing_items_count = sum(1 for item in self.additional_items if item.description.data)
        if billing_items_count > 5:
            summary['warnings'].append(f'Large number of billing items ({billing_items_count}) added.')
        
        return summary


class AppointmentCompletionForm(FlaskForm):
    """Form for completing appointments with medical notes."""
    diagnosis = TextAreaField('Diagnosis', validators=[DataRequired()], 
                             render_kw={"placeholder": "Enter diagnosis..."})
    treatment = TextAreaField('Treatment', validators=[Optional()],
                             render_kw={"placeholder": "Treatment provided..."})
    prescription = TextAreaField('Prescription', validators=[Optional()],
                                render_kw={"placeholder": "Medications prescribed..."})
    notes = TextAreaField('Additional Notes', validators=[Optional()],
                         render_kw={"placeholder": "Additional medical notes..."})
    follow_up_required = SelectField('Follow-up Required', 
                                   choices=[('no', 'No'), ('yes', 'Yes')],
                                   default='no')
    follow_up_notes = TextAreaField('Follow-up Notes', validators=[Optional()],
                                   render_kw={"placeholder": "Follow-up instructions..."})


class AppointmentEditForm(FlaskForm):
    """Form for editing existing appointments."""
    appointment_date = DateField('Appointment Date', validators=[DataRequired()])
    appointment_time = TimeField('Appointment Time', validators=[DataRequired()])
    duration = SelectField('Duration (minutes)', 
                          choices=[(30, '30 minutes'), (45, '45 minutes'), (60, '1 hour')],
                          coerce=int, validators=[DataRequired()])
    fee_amount = DecimalField('Fee Amount', validators=[Optional(), NumberRange(min=0)])
    notes = TextAreaField('Notes', validators=[Optional()])
    
    # Medical record integration fields
    add_medical_record = BooleanField('Add Medical Record')
    diagnosis = TextAreaField('Diagnosis', validators=[Optional(), Length(max=1000)],
                             render_kw={"placeholder": "Enter diagnosis..."})
    treatment = TextAreaField('Treatment', validators=[Optional(), Length(max=1000)],
                             render_kw={"placeholder": "Treatment provided..."})
    prescription = TextAreaField('Prescription', validators=[Optional(), Length(max=500)],
                                render_kw={"placeholder": "Medications prescribed..."})
    medical_notes = TextAreaField('Medical Notes', validators=[Optional(), Length(max=1000)],
                                 render_kw={"placeholder": "Additional medical notes..."})
    
    def validate_appointment_date(self, field):
        """Validate that appointment date is not in the past."""
        if field.data < date.today():
            raise ValidationError('Appointment date cannot be in the past.')
    
    def validate_appointment_time(self, field):
        """Validate appointment time based on date."""
        if self.appointment_date.data == date.today():
            if field.data <= datetime.now().time():
                raise ValidationError('Appointment time must be in the future.')
    
    def validate_diagnosis(self, field):
        """Validate diagnosis field when medical record is enabled."""
        if self.add_medical_record.data and not field.data:
            raise ValidationError('Diagnosis is required when adding a medical record.')
    
    def validate_medical_notes(self, field):
        """Validate that at least one medical field is filled when medical record is enabled."""
        if self.add_medical_record.data:
            if not any([self.diagnosis.data, self.treatment.data, 
                       self.prescription.data, field.data]):
                raise ValidationError('At least one medical field must be filled when adding a medical record.')