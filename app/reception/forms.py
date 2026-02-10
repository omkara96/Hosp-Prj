"""
Reception Blueprint Forms

This module contains form classes for reception manager functionality
including appointment management and payment processing forms.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, DecimalField, DateTimeField, SubmitField, TextAreaField, EmailField, PasswordField, DateField
from wtforms.validators import DataRequired, NumberRange, Optional, Email, Length


class PaymentProcessingForm(FlaskForm):
    """Form for processing patient payments."""
    patient_id = SelectField('Patient', coerce=int, validators=[DataRequired()])
    amount = DecimalField('Payment Amount', validators=[DataRequired(), NumberRange(min=0)])
    payment_method = SelectField('Payment Method', choices=[
        ('CASH', 'Cash'),
        ('CARD', 'Credit/Debit Card'),
        ('INSURANCE', 'Insurance'),
        ('OTHER', 'Other')
    ], validators=[DataRequired()])
    notes = StringField('Notes')
    submit = SubmitField('Process Payment')


class PatientSearchForm(FlaskForm):
    """Form for searching patients."""
    search = StringField('Search Patients', validators=[Optional()],
                        render_kw={"placeholder": "Search by name, email, or phone..."})
    submit = SubmitField('Search')


class PatientUpdateForm(FlaskForm):
    """Form for updating patient information."""
    email = EmailField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone Number', validators=[Optional()])
    address = TextAreaField('Address', validators=[Optional()])
    emergency_contact = StringField('Emergency Contact', validators=[Optional()])
    medical_history = TextAreaField('Medical History', validators=[Optional()])
    submit = SubmitField('Update Patient Information')


class StandalonePatientForm(FlaskForm):
    """Form for creating/editing standalone patients."""
    first_name = StringField('First Name', validators=[DataRequired(), Length(min=1, max=50)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(min=1, max=50)])
    email = EmailField('Email', validators=[Optional(), Email()])
    phone = StringField('Phone Number', validators=[DataRequired(), Length(min=10, max=20)])
    address = TextAreaField('Address', validators=[Optional()])
    date_of_birth = DateField('Date of Birth', validators=[DataRequired()])
    gender = SelectField('Gender', choices=[
        ('', 'Select Gender'),
        ('MALE', 'Male'),
        ('FEMALE', 'Female'),
        ('OTHER', 'Other')
    ], validators=[DataRequired()])
    emergency_contact = StringField('Emergency Contact Name', validators=[Optional(), Length(max=100)])
    emergency_phone = StringField('Emergency Contact Phone', validators=[Optional(), Length(max=20)])
    medical_history = TextAreaField('Medical History', validators=[Optional()])
    submit = SubmitField('Save Patient')


class DoctorCreationForm(FlaskForm):
    """Form for reception managers to create doctor accounts."""
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = EmailField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6, max=128)])
    
    # Doctor-specific fields
    specialization = StringField('Specialization', validators=[DataRequired(), Length(max=100)])
    license_number = StringField('License Number', validators=[DataRequired(), Length(max=50)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    consultation_fee = DecimalField('Consultation Fee', validators=[DataRequired(), NumberRange(min=0)], places=2)
    
    submit = SubmitField('Create Doctor')