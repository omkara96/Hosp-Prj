"""
Patient Service

This module provides CRUD operations for the standalone Patient model.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.exc import IntegrityError
from app import db
from app.models.patient import StandalonePatient, Gender


class PatientService:
    """Service class for patient CRUD operations."""
    
    @staticmethod
    def create_patient(patient_data: Dict[str, Any]) -> StandalonePatient:
        """
        Create a new patient record.
        
        Args:
            patient_data: Dictionary containing patient information
            
        Returns:
            StandalonePatient: The created patient object
            
        Raises:
            ValueError: If required fields are missing or invalid
            IntegrityError: If patient_id already exists
        """
        # Validate required fields
        required_fields = ['first_name', 'last_name', 'phone', 'date_of_birth', 'gender']
        for field in required_fields:
            if field not in patient_data or not patient_data[field]:
                raise ValueError(f"Required field '{field}' is missing or empty")
        
        # Validate gender
        try:
            gender = Gender(patient_data['gender'].upper())
        except (ValueError, AttributeError):
            raise ValueError(f"Invalid gender value: {patient_data.get('gender')}")
        
        # Generate patient ID
        patient_id = StandalonePatient.generate_patient_id()
        
        # Create patient object
        patient = StandalonePatient(
            patient_id=patient_id,
            first_name=patient_data['first_name'].strip(),
            last_name=patient_data['last_name'].strip(),
            email=patient_data.get('email', '').strip() or None,
            phone=patient_data['phone'].strip(),
            address=patient_data.get('address', '').strip() or None,
            date_of_birth=patient_data['date_of_birth'],
            gender=gender,
            emergency_contact=patient_data.get('emergency_contact', '').strip() or None,
            emergency_phone=patient_data.get('emergency_phone', '').strip() or None,
            medical_history=patient_data.get('medical_history', '').strip() or None
        )
        
        try:
            db.session.add(patient)
            db.session.commit()
            return patient
        except IntegrityError as e:
            db.session.rollback()
            raise IntegrityError(f"Failed to create patient: {str(e)}", None, None)
    
    @staticmethod
    def get_patient(patient_id: int) -> Optional[StandalonePatient]:
        """
        Get a patient by ID.
        
        Args:
            patient_id: The patient's database ID
            
        Returns:
            StandalonePatient or None if not found
        """
        return StandalonePatient.query.get(patient_id)
    
    @staticmethod
    def get_patient_by_patient_id(patient_id: str) -> Optional[StandalonePatient]:
        """
        Get a patient by their patient_id (P001, P002, etc.).
        
        Args:
            patient_id: The patient's unique identifier (e.g., P001)
            
        Returns:
            StandalonePatient or None if not found
        """
        return StandalonePatient.query.filter_by(patient_id=patient_id).first()
    
    @staticmethod
    def update_patient(patient_id: int, patient_data: Dict[str, Any]) -> Optional[StandalonePatient]:
        """
        Update an existing patient record.
        
        Args:
            patient_id: The patient's database ID
            patient_data: Dictionary containing updated patient information
            
        Returns:
            StandalonePatient: The updated patient object or None if not found
            
        Raises:
            ValueError: If invalid data is provided
        """
        patient = StandalonePatient.query.get(patient_id)
        if not patient:
            return None
        
        # Update fields if provided
        if 'first_name' in patient_data:
            patient.first_name = patient_data['first_name'].strip()
        if 'last_name' in patient_data:
            patient.last_name = patient_data['last_name'].strip()
        if 'email' in patient_data:
            patient.email = patient_data['email'].strip() or None
        if 'phone' in patient_data:
            patient.phone = patient_data['phone'].strip()
        if 'address' in patient_data:
            patient.address = patient_data['address'].strip() or None
        if 'date_of_birth' in patient_data:
            patient.date_of_birth = patient_data['date_of_birth']
        if 'gender' in patient_data:
            try:
                patient.gender = Gender(patient_data['gender'].upper())
            except (ValueError, AttributeError):
                raise ValueError(f"Invalid gender value: {patient_data.get('gender')}")
        if 'emergency_contact' in patient_data:
            patient.emergency_contact = patient_data['emergency_contact'].strip() or None
        if 'emergency_phone' in patient_data:
            patient.emergency_phone = patient_data['emergency_phone'].strip() or None
        if 'medical_history' in patient_data:
            patient.medical_history = patient_data['medical_history'].strip() or None
        
        patient.updated_at = datetime.utcnow()
        
        try:
            db.session.commit()
            return patient
        except IntegrityError as e:
            db.session.rollback()
            raise IntegrityError(f"Failed to update patient: {str(e)}", None, None)
    
    @staticmethod
    def delete_patient(patient_id: int) -> bool:
        """
        Delete a patient record.
        
        Args:
            patient_id: The patient's database ID
            
        Returns:
            bool: True if deleted successfully, False if not found
        """
        patient = StandalonePatient.query.get(patient_id)
        if not patient:
            return False
        
        try:
            db.session.delete(patient)
            db.session.commit()
            return True
        except Exception:
            db.session.rollback()
            return False
    
    @staticmethod
    def search_patients(criteria: Dict[str, Any]) -> List[StandalonePatient]:
        """
        Search for patients based on various criteria.
        
        Args:
            criteria: Dictionary containing search criteria
                     Supported keys: name, phone, email, patient_id
            
        Returns:
            List[StandalonePatient]: List of matching patients
        """
        query = StandalonePatient.query
        
        # Search by name (first_name or last_name)
        if 'name' in criteria and criteria['name']:
            name_filter = criteria['name'].strip()
            query = query.filter(
                db.or_(
                    StandalonePatient.first_name.ilike(f'%{name_filter}%'),
                    StandalonePatient.last_name.ilike(f'%{name_filter}%')
                )
            )
        
        # Search by phone
        if 'phone' in criteria and criteria['phone']:
            phone_filter = criteria['phone'].strip()
            query = query.filter(StandalonePatient.phone.ilike(f'%{phone_filter}%'))
        
        # Search by email
        if 'email' in criteria and criteria['email']:
            email_filter = criteria['email'].strip()
            query = query.filter(StandalonePatient.email.ilike(f'%{email_filter}%'))
        
        # Search by patient_id
        if 'patient_id' in criteria and criteria['patient_id']:
            patient_id_filter = criteria['patient_id'].strip()
            query = query.filter(StandalonePatient.patient_id.ilike(f'%{patient_id_filter}%'))
        
        return query.order_by(StandalonePatient.created_at.desc()).all()
    
    @staticmethod
    def get_all_patients(limit: Optional[int] = None, offset: Optional[int] = None) -> List[StandalonePatient]:
        """
        Get all patients with optional pagination.
        
        Args:
            limit: Maximum number of patients to return
            offset: Number of patients to skip
            
        Returns:
            List[StandalonePatient]: List of patients
        """
        query = StandalonePatient.query.order_by(StandalonePatient.created_at.desc())
        
        if offset:
            query = query.offset(offset)
        if limit:
            query = query.limit(limit)
        
        return query.all()
    
    @staticmethod
    def get_patient_count() -> int:
        """
        Get total number of patients.
        
        Returns:
            int: Total patient count
        """
        return StandalonePatient.query.count()