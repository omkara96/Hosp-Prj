"""
Patient Model

This module contains the standalone Patient model that treats patients
as data entities rather than system users.
"""

from datetime import datetime
from enum import Enum
from app import db


class Gender(Enum):
    """Enumeration for patient gender."""
    MALE = "MALE"
    FEMALE = "FEMALE"
    OTHER = "OTHER"


class StandalonePatient(db.Model):
    """Standalone Patient model without user relationship."""
    __tablename__ = 'patients_new'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    patient_id = db.Column(db.String(20), unique=True, nullable=False, index=True)  # P001, P002, etc.
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=True)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.Enum(Gender), nullable=False)
    emergency_contact = db.Column(db.String(100), nullable=True)
    emergency_phone = db.Column(db.String(20), nullable=True)
    medical_history = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships (will be updated when other models are migrated)
    # appointments = db.relationship('Appointment', backref='patient', lazy=True)
    # medical_records = db.relationship('MedicalRecord', backref='patient', lazy=True)
    # billing_records = db.relationship('PatientBilling', backref='patient', lazy=True)
    # medical_documents = db.relationship('MedicalDocument', backref='patient', lazy=True)
    
    @property
    def full_name(self):
        """Get patient's full name."""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self):
        """Calculate patient's age from date of birth."""
        if self.date_of_birth:
            today = datetime.now().date()
            return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        return None
    
    @staticmethod
    def generate_patient_id():
        """Generate next patient ID in P001, P002 format."""
        # Get the highest existing patient_id number
        last_patient = StandalonePatient.query.filter(
            StandalonePatient.patient_id.like('P%')
        ).order_by(StandalonePatient.patient_id.desc()).first()
        
        if last_patient and last_patient.patient_id:
            # Extract number from patient_id (e.g., P001 -> 1)
            try:
                last_number = int(last_patient.patient_id[1:])
                next_number = last_number + 1
            except (ValueError, IndexError):
                next_number = 1
        else:
            next_number = 1
        
        # Format as P001, P002, etc.
        return f"P{next_number:03d}"
    
    def to_dict(self):
        """Convert patient to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'patient_id': self.patient_id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.full_name,
            'email': self.email,
            'phone': self.phone,
            'address': self.address,
            'date_of_birth': self.date_of_birth.isoformat() if self.date_of_birth else None,
            'gender': self.gender.value if self.gender else None,
            'emergency_contact': self.emergency_contact,
            'emergency_phone': self.emergency_phone,
            'medical_history': self.medical_history,
            'age': self.age,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<StandalonePatient {self.patient_id}: {self.full_name}>'