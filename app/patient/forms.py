"""
Patient Blueprint Forms

This module contains form classes for patient-specific functionality
including appointment booking and profile management forms.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, DateTimeField, SubmitField
from wtforms.validators import DataRequired


class AppointmentBookingForm(FlaskForm):
    """Form for patients to book appointments."""
    doctor_id = SelectField('Doctor', coerce=int, validators=[DataRequired()])
    appointment_date = DateTimeField('Appointment Date', validators=[DataRequired()])
    reason = StringField('Reason for Visit')
    submit = SubmitField('Book Appointment')