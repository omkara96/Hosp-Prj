"""
Authentication Blueprint Forms

This module contains form classes for user authentication
including login, registration, and password management forms.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField, DateField, TextAreaField, DecimalField
from wtforms.validators import ValidationError, DataRequired, Email, EqualTo, Length, Optional, NumberRange
from app.models.user import User


class LoginForm(FlaskForm):
    """User login form."""
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')


class RegistrationForm(FlaskForm):
    """User registration form."""
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[
        DataRequired(), 
        Length(min=8, message='Password must be at least 8 characters long')
    ])
    password2 = PasswordField(
        'Repeat Password', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('Role', choices=[
        ('PATIENT', 'Patient'),
        ('DOCTOR', 'Doctor'),
        ('NURSE', 'Nurse'),
        ('RECEPTION_MANAGER', 'Reception Manager')
    ], validators=[DataRequired()])
    
    # Doctor-specific fields
    specialization = StringField('Specialization', validators=[Optional(), Length(max=100)])
    license_number = StringField('License Number', validators=[Optional(), Length(max=50)])
    consultation_fee = DecimalField('Consultation Fee', validators=[Optional(), NumberRange(min=0)])
    doctor_phone = StringField('Phone Number', validators=[Optional(), Length(max=20)])
    
    # Patient-specific fields
    date_of_birth = DateField('Date of Birth', validators=[Optional()])
    gender = SelectField('Gender', choices=[
        ('', 'Select Gender'),
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other')
    ], validators=[Optional()])
    patient_phone = StringField('Phone Number', validators=[Optional(), Length(max=20)])
    address = TextAreaField('Address', validators=[Optional(), Length(max=500)])
    emergency_contact = StringField('Emergency Contact', validators=[Optional(), Length(max=100)])
    medical_history = TextAreaField('Medical History', validators=[Optional(), Length(max=1000)])
    
    submit = SubmitField('Register')
    
    def validate_username(self, username):
        """Validate username is unique."""
        user = User.query.filter_by(username=username.data).first()
        if user is not None:
            raise ValidationError('Please use a different username.')
    
    def validate_email(self, email):
        """Validate email is unique."""
        user = User.query.filter_by(email=email.data).first()
        if user is not None:
            raise ValidationError('Please use a different email address.')
    
    def validate_license_number(self, license_number):
        """Validate license number is unique for doctors."""
        if self.role.data == 'DOCTOR' and license_number.data:
            from app.models.user import Doctor
            doctor = Doctor.query.filter_by(license_number=license_number.data).first()
            if doctor is not None:
                raise ValidationError('This license number is already registered.')


class ResetPasswordRequestForm(FlaskForm):
    """Password reset request form."""
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Request Password Reset')


class ResetPasswordForm(FlaskForm):
    """Password reset form."""
    password = PasswordField('Password', validators=[
        DataRequired(), 
        Length(min=8, message='Password must be at least 8 characters long')
    ])
    password2 = PasswordField(
        'Repeat Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Reset Password')