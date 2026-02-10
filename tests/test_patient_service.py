"""
Tests for Patient Service

This module contains unit tests for the standalone Patient model and PatientService.
"""

import pytest
from datetime import date, datetime
from sqlalchemy.exc import IntegrityError
from app import create_app, db
from app.models.patient import StandalonePatient, Gender
from app.services.patient_service import PatientService


@pytest.fixture
def app():
    """Create application for testing."""
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def sample_patient_data():
    """Sample patient data for testing."""
    return {
        'first_name': 'John',
        'last_name': 'Doe',
        'email': 'john.doe@example.com',
        'phone': '1234567890',
        'address': '123 Main St, City, State',
        'date_of_birth': date(1990, 1, 15),
        'gender': 'MALE',
        'emergency_contact': 'Jane Doe',
        'emergency_phone': '0987654321',
        'medical_history': 'No known allergies'
    }


class TestStandalonePatientModel:
    """Test cases for the StandalonePatient model."""
    
    def test_patient_creation(self, app, sample_patient_data):
        """Test creating a new patient."""
        with app.app_context():
            patient = StandalonePatient(
                patient_id='P001',
                first_name=sample_patient_data['first_name'],
                last_name=sample_patient_data['last_name'],
                email=sample_patient_data['email'],
                phone=sample_patient_data['phone'],
                address=sample_patient_data['address'],
                date_of_birth=sample_patient_data['date_of_birth'],
                gender=Gender.MALE,
                emergency_contact=sample_patient_data['emergency_contact'],
                emergency_phone=sample_patient_data['emergency_phone'],
                medical_history=sample_patient_data['medical_history']
            )
            
            assert patient.patient_id == 'P001'
            assert patient.first_name == 'John'
            assert patient.last_name == 'Doe'
            assert patient.full_name == 'John Doe'
            assert patient.gender == Gender.MALE
    
    def test_patient_age_calculation(self, app):
        """Test patient age calculation."""
        with app.app_context():
            # Create patient born 30 years ago
            birth_date = date(1994, 1, 1)
            patient = StandalonePatient(
                patient_id='P001',
                first_name='Test',
                last_name='Patient',
                phone='1234567890',
                date_of_birth=birth_date,
                gender=Gender.MALE
            )
            
            # Age should be approximately 32 (as of 2026)
            assert patient.age >= 30
    
    def test_generate_patient_id(self, app):
        """Test patient ID generation."""
        with app.app_context():
            # First patient should get P001
            patient_id = StandalonePatient.generate_patient_id()
            assert patient_id == 'P001'
            
            # Create a patient with P001
            patient = StandalonePatient(
                patient_id='P001',
                first_name='Test',
                last_name='Patient',
                phone='1234567890',
                date_of_birth=date(1990, 1, 1),
                gender=Gender.MALE
            )
            db.session.add(patient)
            db.session.commit()
            
            # Next patient should get P002
            next_patient_id = StandalonePatient.generate_patient_id()
            assert next_patient_id == 'P002'
    
    def test_patient_to_dict(self, app, sample_patient_data):
        """Test patient dictionary conversion."""
        with app.app_context():
            patient = StandalonePatient(
                patient_id='P001',
                first_name=sample_patient_data['first_name'],
                last_name=sample_patient_data['last_name'],
                email=sample_patient_data['email'],
                phone=sample_patient_data['phone'],
                date_of_birth=sample_patient_data['date_of_birth'],
                gender=Gender.MALE
            )
            
            patient_dict = patient.to_dict()
            
            assert patient_dict['patient_id'] == 'P001'
            assert patient_dict['first_name'] == 'John'
            assert patient_dict['last_name'] == 'Doe'
            assert patient_dict['full_name'] == 'John Doe'
            assert patient_dict['gender'] == 'MALE'
            assert 'age' in patient_dict


class TestPatientService:
    """Test cases for the PatientService."""
    
    def test_create_patient(self, app, sample_patient_data):
        """Test creating a patient through the service."""
        with app.app_context():
            patient = PatientService.create_patient(sample_patient_data)
            
            assert patient.patient_id == 'P001'
            assert patient.first_name == 'John'
            assert patient.last_name == 'Doe'
            assert patient.email == 'john.doe@example.com'
            assert patient.phone == '1234567890'
            assert patient.gender == Gender.MALE
    
    def test_create_patient_missing_required_field(self, app):
        """Test creating a patient with missing required fields."""
        with app.app_context():
            incomplete_data = {
                'first_name': 'John',
                # Missing last_name, phone, date_of_birth, gender
            }
            
            with pytest.raises(ValueError, match="Required field 'last_name' is missing"):
                PatientService.create_patient(incomplete_data)
    
    def test_create_patient_invalid_gender(self, app, sample_patient_data):
        """Test creating a patient with invalid gender."""
        with app.app_context():
            sample_patient_data['gender'] = 'INVALID'
            
            with pytest.raises(ValueError, match="Invalid gender value"):
                PatientService.create_patient(sample_patient_data)
    
    def test_get_patient(self, app, sample_patient_data):
        """Test retrieving a patient by ID."""
        with app.app_context():
            # Create patient
            created_patient = PatientService.create_patient(sample_patient_data)
            
            # Retrieve patient
            retrieved_patient = PatientService.get_patient(created_patient.id)
            
            assert retrieved_patient is not None
            assert retrieved_patient.id == created_patient.id
            assert retrieved_patient.patient_id == created_patient.patient_id
    
    def test_get_patient_by_patient_id(self, app, sample_patient_data):
        """Test retrieving a patient by patient_id."""
        with app.app_context():
            # Create patient
            created_patient = PatientService.create_patient(sample_patient_data)
            
            # Retrieve patient by patient_id
            retrieved_patient = PatientService.get_patient_by_patient_id(created_patient.patient_id)
            
            assert retrieved_patient is not None
            assert retrieved_patient.patient_id == created_patient.patient_id
    
    def test_update_patient(self, app, sample_patient_data):
        """Test updating a patient."""
        with app.app_context():
            # Create patient
            patient = PatientService.create_patient(sample_patient_data)
            
            # Update patient
            update_data = {
                'first_name': 'Jane',
                'email': 'jane.doe@example.com',
                'phone': '5555555555'
            }
            
            updated_patient = PatientService.update_patient(patient.id, update_data)
            
            assert updated_patient is not None
            assert updated_patient.first_name == 'Jane'
            assert updated_patient.email == 'jane.doe@example.com'
            assert updated_patient.phone == '5555555555'
            # Other fields should remain unchanged
            assert updated_patient.last_name == 'Doe'
    
    def test_delete_patient(self, app, sample_patient_data):
        """Test deleting a patient."""
        with app.app_context():
            # Create patient
            patient = PatientService.create_patient(sample_patient_data)
            patient_id = patient.id
            
            # Delete patient
            result = PatientService.delete_patient(patient_id)
            
            assert result is True
            
            # Verify patient is deleted
            deleted_patient = PatientService.get_patient(patient_id)
            assert deleted_patient is None
    
    def test_search_patients(self, app, sample_patient_data):
        """Test searching for patients."""
        with app.app_context():
            # Create multiple patients
            patient1 = PatientService.create_patient(sample_patient_data)
            
            patient2_data = sample_patient_data.copy()
            patient2_data['first_name'] = 'Jane'
            patient2_data['last_name'] = 'Smith'
            patient2_data['email'] = 'jane.smith@example.com'
            patient2_data['phone'] = '9876543210'
            patient2 = PatientService.create_patient(patient2_data)
            
            # Search by first name
            results = PatientService.search_patients({'name': 'John'})
            assert len(results) == 1
            assert results[0].first_name == 'John'
            
            # Search by last name
            results = PatientService.search_patients({'name': 'Smith'})
            assert len(results) == 1
            assert results[0].last_name == 'Smith'
            
            # Search by phone
            results = PatientService.search_patients({'phone': '9876543210'})
            assert len(results) == 1
            assert results[0].phone == '9876543210'
    
    def test_get_all_patients(self, app, sample_patient_data):
        """Test getting all patients."""
        with app.app_context():
            # Create multiple patients
            patient1 = PatientService.create_patient(sample_patient_data)
            
            patient2_data = sample_patient_data.copy()
            patient2_data['first_name'] = 'Jane'
            patient2_data['email'] = 'jane.doe@example.com'
            patient2_data['phone'] = '9876543210'
            patient2 = PatientService.create_patient(patient2_data)
            
            # Get all patients
            all_patients = PatientService.get_all_patients()
            assert len(all_patients) == 2
            
            # Test with limit
            limited_patients = PatientService.get_all_patients(limit=1)
            assert len(limited_patients) == 1
    
    def test_get_patient_count(self, app, sample_patient_data):
        """Test getting patient count."""
        with app.app_context():
            # Initially no patients
            assert PatientService.get_patient_count() == 0
            
            # Create a patient
            PatientService.create_patient(sample_patient_data)
            assert PatientService.get_patient_count() == 1
            
            # Create another patient
            patient2_data = sample_patient_data.copy()
            patient2_data['email'] = 'jane.doe@example.com'
            patient2_data['phone'] = '9876543210'
            PatientService.create_patient(patient2_data)
            assert PatientService.get_patient_count() == 2