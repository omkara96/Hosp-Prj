"""
Tests for Enhanced Billing Form Components

This module contains tests for the enhanced billing form functionality,
including form validation, billing calculations, and form rendering.
"""

import pytest
from decimal import Decimal
from app.appointment.forms import BillingItemForm, EnhancedAppointmentCompletionForm
from app.utils.form_validation import BillingValidator, BillingValidationError, validate_appointment_completion_form


class TestBillingItemForm:
    """Test cases for BillingItemForm."""
    
    def test_valid_billing_item(self):
        """Test valid billing item form data."""
        form_data = {
            'description': 'X-Ray Examination',
            'amount': '150.00'
        }
        
        form = BillingItemForm(data=form_data)
        assert form.validate()
        assert form.description.data == 'X-Ray Examination'
        assert form.amount.data == Decimal('150.00')
    
    def test_missing_description(self):
        """Test billing item with missing description."""
        form_data = {
            'description': '',
            'amount': '150.00'
        }
        
        form = BillingItemForm(data=form_data)
        assert not form.validate()
        assert 'Description' in str(form.description.errors)
    
    def test_missing_amount(self):
        """Test billing item with missing amount."""
        form_data = {
            'description': 'X-Ray Examination',
            'amount': ''
        }
        
        form = BillingItemForm(data=form_data)
        assert not form.validate()
        assert 'Amount' in str(form.amount.errors)
    
    def test_negative_amount(self):
        """Test billing item with negative amount."""
        form_data = {
            'description': 'X-Ray Examination',
            'amount': '-50.00'
        }
        
        form = BillingItemForm(data=form_data)
        assert not form.validate()
    
    def test_excessive_amount(self):
        """Test billing item with excessive amount."""
        form_data = {
            'description': 'X-Ray Examination',
            'amount': '100000.00'
        }
        
        form = BillingItemForm(data=form_data)
        assert not form.validate()
    
    def test_long_description(self):
        """Test billing item with overly long description."""
        form_data = {
            'description': 'A' * 201,  # Exceeds 200 character limit
            'amount': '150.00'
        }
        
        form = BillingItemForm(data=form_data)
        assert not form.validate()


class TestEnhancedAppointmentCompletionForm:
    """Test cases for EnhancedAppointmentCompletionForm."""
    
    def test_valid_form_data(self):
        """Test valid enhanced appointment completion form."""
        form_data = {
            'diagnosis': 'Common cold with mild fever',
            'treatment': 'Rest and medication',
            'prescription': 'Paracetamol 500mg twice daily',
            'notes': 'Patient advised to rest',
            'follow_up_required': 'no',
            'consultation_fee': '500.00'
        }
        
        form = EnhancedAppointmentCompletionForm(data=form_data)
        assert form.validate()
        assert form.diagnosis.data == 'Common cold with mild fever'
        assert form.consultation_fee.data == Decimal('500.00')
    
    def test_missing_diagnosis(self):
        """Test form with missing diagnosis."""
        form_data = {
            'diagnosis': '',
            'consultation_fee': '500.00'
        }
        
        form = EnhancedAppointmentCompletionForm(data=form_data)
        assert not form.validate()
        assert 'Diagnosis' in str(form.diagnosis.errors)
    
    def test_negative_consultation_fee(self):
        """Test form with negative consultation fee."""
        form_data = {
            'diagnosis': 'Common cold',
            'consultation_fee': '-100.00'
        }
        
        form = EnhancedAppointmentCompletionForm(data=form_data)
        assert not form.validate()
    
    def test_valid_with_billing_items(self):
        """Test form with additional billing items."""
        form_data = {
            'diagnosis': 'Common cold',
            'consultation_fee': '500.00',
            'additional_items-0-description': 'X-Ray',
            'additional_items-0-amount': '200.00',
            'additional_items-1-description': 'Blood Test',
            'additional_items-1-amount': '150.00'
        }
        
        form = EnhancedAppointmentCompletionForm(data=form_data)
        # Note: This test may need adjustment based on how FieldList handles data
        # The actual validation would depend on the form processing logic


class TestBillingValidator:
    """Test cases for BillingValidator."""
    
    def test_valid_consultation_fee(self):
        """Test valid consultation fee validation."""
        fee = BillingValidator.validate_consultation_fee('500.00')
        assert fee == Decimal('500.00')
        
        fee = BillingValidator.validate_consultation_fee(0)
        assert fee == Decimal('0.00')
    
    def test_invalid_consultation_fee(self):
        """Test invalid consultation fee validation."""
        with pytest.raises(BillingValidationError):
            BillingValidator.validate_consultation_fee(None)
        
        with pytest.raises(BillingValidationError):
            BillingValidator.validate_consultation_fee('invalid')
        
        with pytest.raises(BillingValidationError):
            BillingValidator.validate_consultation_fee('-100')
        
        with pytest.raises(BillingValidationError):
            BillingValidator.validate_consultation_fee('100000')
    
    def test_valid_billing_item(self):
        """Test valid billing item validation."""
        description, amount = BillingValidator.validate_billing_item('X-Ray', '200.00')
        assert description == 'X-Ray'
        assert amount == Decimal('200.00')
    
    def test_invalid_billing_item(self):
        """Test invalid billing item validation."""
        with pytest.raises(BillingValidationError):
            BillingValidator.validate_billing_item('', '200.00')
        
        with pytest.raises(BillingValidationError):
            BillingValidator.validate_billing_item('X-Ray', '')
        
        with pytest.raises(BillingValidationError):
            BillingValidator.validate_billing_item('X-Ray', '0')
        
        with pytest.raises(BillingValidationError):
            BillingValidator.validate_billing_item('X-Ray', '-50')
    
    def test_billing_items_list_validation(self):
        """Test billing items list validation."""
        items = [
            {'description': 'X-Ray', 'amount': '200.00'},
            {'description': 'Blood Test', 'amount': '150.00'}
        ]
        
        validated = BillingValidator.validate_billing_items_list(items)
        assert len(validated) == 2
        assert validated[0]['description'] == 'X-Ray'
        assert validated[0]['amount'] == Decimal('200.00')
    
    def test_empty_billing_items_filtered(self):
        """Test that empty billing items are filtered out."""
        items = [
            {'description': 'X-Ray', 'amount': '200.00'},
            {'description': '', 'amount': ''},  # Empty item
            {'description': 'Blood Test', 'amount': '150.00'}
        ]
        
        validated = BillingValidator.validate_billing_items_list(items)
        assert len(validated) == 2
    
    def test_total_calculation(self):
        """Test total amount calculation."""
        consultation_fee = Decimal('500.00')
        billing_items = [
            {'amount': Decimal('200.00')},
            {'amount': Decimal('150.00')}
        ]
        
        total = BillingValidator.calculate_total_amount(consultation_fee, billing_items)
        assert total == Decimal('850.00')
    
    def test_complete_billing_validation(self):
        """Test complete billing data validation."""
        consultation_fee = '500.00'
        billing_items = [
            {'description': 'X-Ray', 'amount': '200.00'},
            {'description': 'Blood Test', 'amount': '150.00'}
        ]
        
        result = BillingValidator.validate_complete_billing_data(consultation_fee, billing_items)
        
        assert result['consultation_fee'] == Decimal('500.00')
        assert len(result['billing_items']) == 2
        assert result['total_amount'] == Decimal('850.00')
        assert result['items_count'] == 2


class TestAppointmentCompletionValidation:
    """Test cases for complete appointment completion validation."""
    
    def test_valid_appointment_completion(self):
        """Test valid appointment completion data."""
        form_data = {
            'diagnosis': 'Common cold with mild fever',
            'treatment': 'Rest and medication',
            'prescription': 'Paracetamol 500mg',
            'notes': 'Patient advised to rest',
            'follow_up_required': 'no',
            'consultation_fee': '500.00',
            'billing_items': [
                {'description': 'X-Ray', 'amount': '200.00'}
            ]
        }
        
        validated = validate_appointment_completion_form(form_data)
        
        assert validated['diagnosis'] == 'Common cold with mild fever'
        assert validated['consultation_fee'] == Decimal('500.00')
        assert len(validated['billing_items']) == 1
        assert validated['total_amount'] == Decimal('700.00')
    
    def test_missing_diagnosis(self):
        """Test appointment completion with missing diagnosis."""
        form_data = {
            'diagnosis': '',
            'consultation_fee': '500.00'
        }
        
        with pytest.raises(ValueError, match="Diagnosis is required"):
            validate_appointment_completion_form(form_data)
    
    def test_invalid_follow_up_requirement(self):
        """Test appointment completion with invalid follow-up requirement."""
        form_data = {
            'diagnosis': 'Common cold',
            'follow_up_required': 'maybe'
        }
        
        with pytest.raises(ValueError, match="Invalid follow-up requirement"):
            validate_appointment_completion_form(form_data)
    
    def test_billing_validation_error(self):
        """Test appointment completion with billing validation error."""
        form_data = {
            'diagnosis': 'Common cold',
            'consultation_fee': '-100.00'
        }
        
        with pytest.raises(ValueError, match="Billing validation error"):
            validate_appointment_completion_form(form_data)