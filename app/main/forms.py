"""
Main Blueprint Forms

This module contains form classes for the main application features
including user profile management forms.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, PasswordField, TextAreaField, DateField, DecimalField, SelectField
from wtforms.validators import DataRequired, Email, Length, Optional, NumberRange, EqualTo, ValidationError
from flask_login import current_user
from app.models.user import User


class SearchForm(FlaskForm):
    """Generic search form for application-wide search functionality."""
    query = StringField('Search', validators=[DataRequired()])
    submit = SubmitField('Search')


class ProfileForm(FlaskForm):
    """Base form for user profile management."""
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Update Profile')
    
    def validate_username(self, username):
        """Validate username uniqueness."""
        if username.data != current_user.username:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('Username already exists. Please choose a different one.')
    
    def validate_email(self, email):
        """Validate email uniqueness."""
        if email.data != current_user.email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Email already registered. Please choose a different one.')


class ChangePasswordForm(FlaskForm):
    """Form for changing user password."""
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=6, max=128)])
    confirm_password = PasswordField('Confirm New Password', 
                                   validators=[DataRequired(), EqualTo('new_password', message='Passwords must match')])
    submit = SubmitField('Change Password')
    
    def validate_current_password(self, current_password):
        """Validate current password."""
        if not current_user.check_password(current_password.data):
            raise ValidationError('Current password is incorrect.')


class DoctorProfileForm(FlaskForm):
    """Form for doctor profile management."""
    specialization = StringField('Specialization', validators=[DataRequired(), Length(max=100)])
    license_number = StringField('License Number', validators=[DataRequired(), Length(max=50)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    consultation_fee = DecimalField('Consultation Fee', validators=[DataRequired(), NumberRange(min=0)], places=2)
    submit = SubmitField('Update Profile')


class PatientProfileForm(FlaskForm):
    """Form for patient profile management."""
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
    submit = SubmitField('Update Profile')