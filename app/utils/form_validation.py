"""
Form Validation Utilities

This module contains utilities for enhanced form validation,
particularly for billing and appointment forms.
"""

from decimal import Decimal, InvalidOperation
from typing import List, Dict, Any, Optional, Tuple
import re


class BillingValidationError(Exception):
    """Custom exception for billing validation errors."""
    pass


class BillingValidator:
    """Validator for billing-related form data."""
    
    MAX_AMOUNT = Decimal('99999.99')
    MIN_AMOUNT = Decimal('0.00')
    MAX_DESCRIPTION_LENGTH = 200
    MAX_BILLING_ITEMS = 10
    
    @classmethod
    def validate_consultation_fee(cls, fee: Any) -> Decimal:
        """
        Validate consultation fee amount.
        
        Args:
            fee: The fee amount to validate
            
        Returns:
            Decimal: The validated fee amount
            
        Raises:
            BillingValidationError: If validation fails
        """
        if fee is None:
            raise BillingValidationError("Consultation fee is required.")
        
        try:
            fee_decimal = Decimal(str(fee))
        except (InvalidOperation, ValueError):
            raise BillingValidationError("Consultation fee must be a valid number.")
        
        if fee_decimal < cls.MIN_AMOUNT:
            raise BillingValidationError("Consultation fee cannot be negative.")
        
        if fee_decimal > cls.MAX_AMOUNT:
            raise BillingValidationError(f"Consultation fee cannot exceed ₹{cls.MAX_AMOUNT}.")
        
        # Round to 2 decimal places
        return fee_decimal.quantize(Decimal('0.01'))
    
    @classmethod
    def validate_billing_item(cls, description: str, amount: Any) -> Tuple[str, Decimal]:
        """
        Validate a single billing item.
        
        Args:
            description: Item description
            amount: Item amount
            
        Returns:
            Tuple[str, Decimal]: Validated description and amount
            
        Raises:
            BillingValidationError: If validation fails
        """
        # Validate description
        if not description or not description.strip():
            raise BillingValidationError("Billing item description is required.")
        
        description = description.strip()
        if len(description) > cls.MAX_DESCRIPTION_LENGTH:
            raise BillingValidationError(
                f"Billing item description cannot exceed {cls.MAX_DESCRIPTION_LENGTH} characters."
            )
        
        # Validate amount
        if amount is None:
            raise BillingValidationError("Billing item amount is required.")
        
        try:
            amount_decimal = Decimal(str(amount))
        except (InvalidOperation, ValueError):
            raise BillingValidationError("Billing item amount must be a valid number.")
        
        if amount_decimal <= cls.MIN_AMOUNT:
            raise BillingValidationError("Billing item amount must be greater than zero.")
        
        if amount_decimal > cls.MAX_AMOUNT:
            raise BillingValidationError(f"Billing item amount cannot exceed ₹{cls.MAX_AMOUNT}.")
        
        # Round to 2 decimal places
        return description, amount_decimal.quantize(Decimal('0.01'))
    
    @classmethod
    def validate_billing_items_list(cls, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Validate a list of billing items.
        
        Args:
            items: List of billing item dictionaries
            
        Returns:
            List[Dict[str, Any]]: Validated billing items
            
        Raises:
            BillingValidationError: If validation fails
        """
        if len(items) > cls.MAX_BILLING_ITEMS:
            raise BillingValidationError(f"Maximum {cls.MAX_BILLING_ITEMS} billing items allowed.")
        
        validated_items = []
        
        for i, item in enumerate(items):
            description = item.get('description', '').strip()
            amount = item.get('amount')
            
            # Skip empty items (both description and amount are empty)
            if not description and (amount is None or amount == '' or amount == 0):
                continue
            
            # Validate non-empty items
            try:
                validated_description, validated_amount = cls.validate_billing_item(description, amount)
                validated_items.append({
                    'description': validated_description,
                    'amount': validated_amount
                })
            except BillingValidationError as e:
                raise BillingValidationError(f"Billing item {i + 1}: {str(e)}")
        
        return validated_items
    
    @classmethod
    def calculate_total_amount(cls, consultation_fee: Decimal, billing_items: List[Dict[str, Any]]) -> Decimal:
        """
        Calculate total billing amount.
        
        Args:
            consultation_fee: The consultation fee
            billing_items: List of validated billing items
            
        Returns:
            Decimal: Total amount
        """
        total = consultation_fee
        
        for item in billing_items:
            total += item['amount']
        
        return total.quantize(Decimal('0.01'))
    
    @classmethod
    def validate_complete_billing_data(cls, consultation_fee: Any, billing_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validate complete billing data for appointment completion.
        
        Args:
            consultation_fee: The consultation fee
            billing_items: List of billing item dictionaries
            
        Returns:
            Dict[str, Any]: Validated billing data
            
        Raises:
            BillingValidationError: If validation fails
        """
        # Validate consultation fee
        validated_fee = cls.validate_consultation_fee(consultation_fee)
        
        # Validate billing items
        validated_items = cls.validate_billing_items_list(billing_items)
        
        # Calculate total
        total_amount = cls.calculate_total_amount(validated_fee, validated_items)
        
        return {
            'consultation_fee': validated_fee,
            'billing_items': validated_items,
            'total_amount': total_amount,
            'items_count': len(validated_items)
        }


class FormFieldValidator:
    """General form field validation utilities."""
    
    @staticmethod
    def validate_required_field(value: Any, field_name: str) -> str:
        """
        Validate that a required field has a value.
        
        Args:
            value: The field value
            field_name: Name of the field for error messages
            
        Returns:
            str: The validated value
            
        Raises:
            ValueError: If validation fails
        """
        if not value or (isinstance(value, str) and not value.strip()):
            raise ValueError(f"{field_name} is required.")
        
        return value.strip() if isinstance(value, str) else value
    
    @staticmethod
    def validate_text_length(value: str, field_name: str, max_length: int, min_length: int = 0) -> str:
        """
        Validate text field length.
        
        Args:
            value: The text value
            field_name: Name of the field for error messages
            max_length: Maximum allowed length
            min_length: Minimum required length
            
        Returns:
            str: The validated value
            
        Raises:
            ValueError: If validation fails
        """
        if value is None:
            value = ""
        
        value = value.strip()
        
        if len(value) < min_length:
            raise ValueError(f"{field_name} must be at least {min_length} characters long.")
        
        if len(value) > max_length:
            raise ValueError(f"{field_name} cannot exceed {max_length} characters.")
        
        return value
    
    @staticmethod
    def sanitize_html_input(value: str) -> str:
        """
        Basic HTML sanitization for text inputs.
        
        Args:
            value: The input value
            
        Returns:
            str: Sanitized value
        """
        if not value:
            return ""
        
        # Remove potentially dangerous HTML tags
        dangerous_tags = ['<script', '<iframe', '<object', '<embed', '<form']
        sanitized = value
        
        for tag in dangerous_tags:
            sanitized = re.sub(f'{tag}[^>]*>', '', sanitized, flags=re.IGNORECASE)
        
        return sanitized.strip()


def validate_appointment_completion_form(form_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate complete appointment completion form data.
    
    Args:
        form_data: Dictionary containing form data
        
    Returns:
        Dict[str, Any]: Validated form data
        
    Raises:
        ValueError: If validation fails
    """
    validated_data = {}
    errors = []
    
    try:
        # Validate required medical fields
        validated_data['diagnosis'] = FormFieldValidator.validate_required_field(
            form_data.get('diagnosis'), 'Diagnosis'
        )
        validated_data['diagnosis'] = FormFieldValidator.validate_text_length(
            validated_data['diagnosis'], 'Diagnosis', 1000, 1
        )
        validated_data['diagnosis'] = FormFieldValidator.sanitize_html_input(validated_data['diagnosis'])
    except ValueError as e:
        errors.append(str(e))
    
    # Validate optional medical fields
    for field in ['treatment', 'prescription', 'notes', 'follow_up_notes']:
        try:
            value = form_data.get(field, '')
            if value:
                validated_data[field] = FormFieldValidator.validate_text_length(
                    value, field.replace('_', ' ').title(), 1000
                )
                validated_data[field] = FormFieldValidator.sanitize_html_input(validated_data[field])
            else:
                validated_data[field] = ''
        except ValueError as e:
            errors.append(f"{field.replace('_', ' ').title()}: {str(e)}")
    
    # Validate follow-up requirement
    follow_up_required = form_data.get('follow_up_required', 'no')
    if follow_up_required not in ['yes', 'no']:
        errors.append("Invalid follow-up requirement value.")
    else:
        validated_data['follow_up_required'] = follow_up_required
        
        # Validate follow-up notes if follow-up is required
        if follow_up_required == 'yes':
            follow_up_notes = validated_data.get('follow_up_notes', '').strip()
            if not follow_up_notes:
                errors.append("Follow-up notes are required when follow-up is marked as required.")
    
    # Validate billing data if present
    consultation_fee = form_data.get('consultation_fee')
    billing_items = form_data.get('billing_items', [])
    
    if consultation_fee is not None or billing_items:
        try:
            billing_data = BillingValidator.validate_complete_billing_data(
                consultation_fee, billing_items
            )
            validated_data.update(billing_data)
        except BillingValidationError as e:
            errors.append(f"Billing validation error: {str(e)}")
    
    # If there are validation errors, raise them all at once
    if errors:
        raise ValueError("; ".join(errors))
    
    return validated_data


class FormValidationResult:
    """Result object for form validation operations."""
    
    def __init__(self, is_valid: bool = True, errors: Optional[List[str]] = None, 
                 warnings: Optional[List[str]] = None, data: Optional[Dict[str, Any]] = None):
        self.is_valid = is_valid
        self.errors = errors or []
        self.warnings = warnings or []
        self.data = data or {}
    
    def add_error(self, error: str):
        """Add an error to the result."""
        self.errors.append(error)
        self.is_valid = False
    
    def add_warning(self, warning: str):
        """Add a warning to the result."""
        self.warnings.append(warning)
    
    def has_errors(self) -> bool:
        """Check if there are any errors."""
        return len(self.errors) > 0
    
    def has_warnings(self) -> bool:
        """Check if there are any warnings."""
        return len(self.warnings) > 0


def validate_appointment_completion_form_comprehensive(form_data: Dict[str, Any]) -> FormValidationResult:
    """
    Comprehensive validation for appointment completion form with detailed error reporting.
    
    Args:
        form_data: Dictionary containing form data
        
    Returns:
        FormValidationResult: Validation result with errors, warnings, and validated data
    """
    result = FormValidationResult()
    
    # Validate medical fields
    try:
        # Required diagnosis field
        diagnosis = FormFieldValidator.validate_required_field(
            form_data.get('diagnosis'), 'Diagnosis'
        )
        diagnosis = FormFieldValidator.validate_text_length(diagnosis, 'Diagnosis', 1000, 1)
        result.data['diagnosis'] = FormFieldValidator.sanitize_html_input(diagnosis)
    except ValueError as e:
        result.add_error(str(e))
    
    # Optional medical fields with length validation
    medical_fields = {
        'treatment': 'Treatment',
        'prescription': 'Prescription', 
        'notes': 'Additional Notes',
        'follow_up_notes': 'Follow-up Notes'
    }
    
    for field_key, field_name in medical_fields.items():
        try:
            value = form_data.get(field_key, '').strip()
            if value:
                validated_value = FormFieldValidator.validate_text_length(value, field_name, 1000)
                result.data[field_key] = FormFieldValidator.sanitize_html_input(validated_value)
            else:
                result.data[field_key] = ''
        except ValueError as e:
            result.add_error(f"{field_name}: {str(e)}")
    
    # Validate follow-up requirement
    follow_up_required = form_data.get('follow_up_required', 'no')
    if follow_up_required not in ['yes', 'no']:
        result.add_error("Invalid follow-up requirement selection.")
    else:
        result.data['follow_up_required'] = follow_up_required
        
        # Check follow-up notes consistency
        if follow_up_required == 'yes':
            follow_up_notes = result.data.get('follow_up_notes', '').strip()
            if not follow_up_notes:
                result.add_error("Follow-up notes are required when follow-up is marked as needed.")
        elif follow_up_required == 'no' and result.data.get('follow_up_notes', '').strip():
            result.add_warning("Follow-up notes provided but follow-up is not marked as required.")
    
    # Validate billing data
    consultation_fee = form_data.get('consultation_fee')
    billing_items = form_data.get('billing_items', [])
    
    try:
        if consultation_fee is not None or billing_items:
            billing_data = BillingValidator.validate_complete_billing_data(
                consultation_fee, billing_items
            )
            result.data.update(billing_data)
            
            # Add warnings for significant billing changes
            original_fee = form_data.get('original_fee', 0)
            if consultation_fee and abs(float(consultation_fee) - float(original_fee)) > 100:
                result.add_warning(f"Consultation fee changed significantly from original amount (₹{original_fee}).")
            
            if len(billing_items) > 5:
                result.add_warning("Large number of additional billing items added.")
                
    except BillingValidationError as e:
        result.add_error(f"Billing error: {str(e)}")
    
    return result