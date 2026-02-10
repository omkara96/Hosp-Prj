"""
Admin Blueprint Forms

This module contains form classes for administrative functionality
including user management and system configuration forms.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, BooleanField, SubmitField, PasswordField, TextAreaField, DateField, DecimalField
from wtforms.validators import DataRequired, Email, Length, Optional, NumberRange, ValidationError
from app.models.user import User, UserRole


class UserManagementForm(FlaskForm):
    """Form for creating and editing user accounts."""
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[Length(min=6, max=128)])
    role = SelectField('Role', choices=[
        ('ADMIN', 'Administrator'),
        ('DOCTOR', 'Doctor'),
        ('NURSE', 'Nurse'),
        ('PATIENT', 'Patient'),
        ('RECEPTION_MANAGER', 'Reception Manager')
    ], validators=[DataRequired()])
    is_active = BooleanField('Active', default=True)
    
    # Doctor-specific fields
    specialization = StringField('Specialization', validators=[Optional(), Length(max=100)])
    license_number = StringField('License Number', validators=[Optional(), Length(max=50)])
    doctor_phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    consultation_fee = DecimalField('Consultation Fee', validators=[Optional(), NumberRange(min=0)], places=2)
    
    # Patient-specific fields
    date_of_birth = DateField('Date of Birth', validators=[Optional()])
    gender = SelectField('Gender', choices=[
        ('', 'Select Gender'),
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other')
    ], validators=[Optional()])
    patient_phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    address = TextAreaField('Address', validators=[Optional()])
    emergency_contact = StringField('Emergency Contact', validators=[Optional(), Length(max=100)])
    medical_history = TextAreaField('Medical History', validators=[Optional()])
    
    submit = SubmitField('Save User')
    
    def __init__(self, user=None, *args, **kwargs):
        super(UserManagementForm, self).__init__(*args, **kwargs)
        self.user = user
        
    def validate_username(self, username):
        """Validate username uniqueness."""
        user = User.query.filter_by(username=username.data).first()
        if user and (not self.user or user.id != self.user.id):
            raise ValidationError('Username already exists. Please choose a different one.')
    
    def validate_email(self, email):
        """Validate email uniqueness."""
        user = User.query.filter_by(email=email.data).first()
        if user and (not self.user or user.id != self.user.id):
            raise ValidationError('Email already registered. Please choose a different one.')
    
    def validate_role(self, role):
        """Validate role creation permissions."""
        from flask_login import current_user
        from app.services.user_creation import UserCreationService
        
        if current_user and current_user.is_authenticated:
            target_role = UserRole(role.data)
            if not UserCreationService.can_create_user(current_user.role, target_role):
                raise ValidationError(f'You do not have permission to create {target_role.value} users.')
    
    def validate_license_number(self, license_number):
        """Validate license number uniqueness for doctors."""
        if self.role.data == 'DOCTOR' and license_number.data:
            from app.models.user import Doctor
            doctor = Doctor.query.filter_by(license_number=license_number.data).first()
            if doctor and (not self.user or doctor.id != self.user.id):
                raise ValidationError('License number already exists. Please choose a different one.')


class DoctorProfileForm(FlaskForm):
    """Form for doctor profile information."""
    specialization = StringField('Specialization', validators=[DataRequired(), Length(max=100)])
    license_number = StringField('License Number', validators=[DataRequired(), Length(max=50)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    consultation_fee = DecimalField('Consultation Fee', validators=[DataRequired(), NumberRange(min=0)], places=2)
    submit = SubmitField('Save Profile')


class PatientProfileForm(FlaskForm):
    """Form for patient profile information."""
    date_of_birth = DateField('Date of Birth', validators=[Optional()])
    gender = SelectField('Gender', choices=[
        ('', 'Select Gender'),
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other')
    ], validators=[Optional()])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    address = TextAreaField('Address', validators=[Optional()])
    emergency_contact = StringField('Emergency Contact', validators=[Optional(), Length(max=100)])
    medical_history = TextAreaField('Medical History', validators=[Optional()])
    submit = SubmitField('Save Profile')


class UserSearchForm(FlaskForm):
    """Form for searching and filtering users."""
    search = StringField('Search', validators=[Optional()])
    role_filter = SelectField('Filter by Role', choices=[
        ('', 'All Roles'),
        ('ADMIN', 'Administrator'),
        ('DOCTOR', 'Doctor'),
        ('NURSE', 'Nurse'),
        ('PATIENT', 'Patient'),
        ('RECEPTION_MANAGER', 'Reception Manager')
    ], validators=[Optional()])
    status_filter = SelectField('Filter by Status', choices=[
        ('', 'All Status'),
        ('active', 'Active'),
        ('inactive', 'Inactive')
    ], validators=[Optional()])
    submit = SubmitField('Search')