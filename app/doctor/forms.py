"""
Doctor Blueprint Forms

This module contains form classes for doctor-specific functionality
including appointment management and medical record forms.
"""

from flask_wtf import FlaskForm
from wtforms import TextAreaField, SelectField, SubmitField, BooleanField, DateField
from wtforms.validators import DataRequired, Length, Optional, ValidationError
from datetime import date


class MedicalNotesForm(FlaskForm):
    """Form for adding medical notes to appointments."""
    diagnosis = TextAreaField('Diagnosis', validators=[DataRequired()])
    treatment = TextAreaField('Treatment')
    prescription = TextAreaField('Prescription')
    notes = TextAreaField('Additional Notes')
    submit = SubmitField('Save Notes')


class MedicalRecordForm(FlaskForm):
    """Form for creating and editing comprehensive medical records."""
    diagnosis = TextAreaField(
        'Diagnosis', 
        validators=[
            DataRequired(message='Diagnosis is required.'),
            Length(min=10, max=1000, message='Diagnosis must be between 10 and 1000 characters.')
        ],
        render_kw={
            "placeholder": "Enter detailed diagnosis...",
            "rows": 4,
            "class": "form-control"
        }
    )
    
    treatment = TextAreaField(
        'Treatment',
        validators=[
            Length(max=1000, message='Treatment description cannot exceed 1000 characters.')
        ],
        render_kw={
            "placeholder": "Describe treatment provided...",
            "rows": 3,
            "class": "form-control"
        }
    )
    
    prescription = TextAreaField(
        'Prescription',
        validators=[
            Length(max=500, message='Prescription cannot exceed 500 characters.')
        ],
        render_kw={
            "placeholder": "List medications and dosages...",
            "rows": 3,
            "class": "form-control"
        }
    )
    
    notes = TextAreaField(
        'Additional Notes',
        validators=[
            Length(max=1000, message='Additional notes cannot exceed 1000 characters.')
        ],
        render_kw={
            "placeholder": "Any additional medical observations or notes...",
            "rows": 3,
            "class": "form-control"
        }
    )
    
    follow_up_required = BooleanField(
        'Follow-up Required',
        render_kw={"class": "form-check-input"}
    )
    
    follow_up_date = DateField(
        'Follow-up Date',
        validators=[Optional()],
        render_kw={"class": "form-control"}
    )
    
    follow_up_notes = TextAreaField(
        'Follow-up Notes',
        validators=[
            Length(max=500, message='Follow-up notes cannot exceed 500 characters.')
        ],
        render_kw={
            "placeholder": "Instructions for follow-up appointment...",
            "rows": 2,
            "class": "form-control"
        }
    )
    
    submit = SubmitField('Save Medical Record', render_kw={"class": "btn btn-primary"})
    
    def validate_follow_up_date(self, field):
        """Validate that follow-up date is in the future if follow-up is required."""
        if self.follow_up_required.data and field.data:
            if field.data <= date.today():
                raise ValidationError('Follow-up date must be in the future.')
        elif self.follow_up_required.data and not field.data:
            raise ValidationError('Follow-up date is required when follow-up is marked as required.')
    
    def validate_follow_up_notes(self, field):
        """Validate that follow-up notes are provided if follow-up is required."""
        if self.follow_up_required.data and not field.data:
            raise ValidationError('Follow-up notes are required when follow-up is marked as required.')