"""
Appointment Models

This module contains appointment-related database models.
"""

from datetime import datetime
from enum import Enum
from decimal import Decimal
from app import db


class AppointmentStatus(Enum):
    """Enumeration for appointment status."""
    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    NO_SHOW = "NO_SHOW"


class Appointment(db.Model):
    """Appointment model for managing patient-doctor appointments."""
    __tablename__ = 'appointments'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients_new.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=False)
    appointment_date = db.Column(db.DateTime, nullable=False, index=True)
    duration = db.Column(db.Integer, default=30, nullable=False)  # Duration in minutes
    status = db.Column(db.Enum(AppointmentStatus), default=AppointmentStatus.SCHEDULED, nullable=False)
    fee_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    patient = db.relationship('StandalonePatient', backref='appointments')
    doctor = db.relationship('Doctor', backref='appointments')
    created_by_user = db.relationship('User', foreign_keys=[created_by])
    billing_items = db.relationship('AppointmentBillingItem', backref='appointment', cascade='all, delete-orphan')
    
    def get_total_billing_amount(self):
        """Calculate total billing amount including consultation fee and additional items."""
        total = Decimal(str(self.fee_amount or 0))
        for item in self.billing_items:
            total += Decimal(str(item.amount))
        return total
    
    def get_additional_items_total(self):
        """Calculate total amount for additional billing items only."""
        total = Decimal('0.00')
        for item in self.billing_items:
            total += Decimal(str(item.amount))
        return total
    
    def has_additional_billing_items(self):
        """Check if appointment has any additional billing items."""
        return len(self.billing_items) > 0
    
    def __repr__(self):
        return f'<Appointment {self.id}: {self.patient.full_name} with {self.doctor.user.username}>'


class AppointmentBillingItem(db.Model):
    """Additional billing items for appointments beyond consultation fee."""
    __tablename__ = 'appointment_billing_items'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<AppointmentBillingItem {self.id}: {self.description} - ₹{self.amount}>'