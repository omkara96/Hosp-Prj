"""
Medical Records Models

This module contains medical record and document management models.
"""

from datetime import datetime
from app import db


class MedicalRecord(db.Model):
    """Medical record model for patient medical history."""
    __tablename__ = 'medical_records'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'))
    diagnosis = db.Column(db.Text, nullable=False)
    treatment = db.Column(db.Text)
    prescription = db.Column(db.Text)
    notes = db.Column(db.Text)
    follow_up_required = db.Column(db.Boolean, default=False, nullable=False)
    follow_up_notes = db.Column(db.Text)
    follow_up_date = db.Column(db.Date)
    record_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    patient = db.relationship('Patient', backref='medical_records')
    doctor = db.relationship('Doctor', backref='medical_records')
    appointment = db.relationship('Appointment', backref='medical_record')
    
    def __repr__(self):
        return f'<MedicalRecord {self.id}: {self.patient.user.username}>'


class MedicalDocument(db.Model):
    """Medical document model for file attachments."""
    __tablename__ = 'medical_documents'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    document_type = db.Column(db.String(100), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.Integer)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    patient = db.relationship('Patient', backref='medical_documents')
    uploaded_by_user = db.relationship('User', backref='uploaded_documents')
    
    def __repr__(self):
        return f'<MedicalDocument {self.id}: {self.original_filename}>'