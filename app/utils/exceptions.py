"""
Custom exception classes for the Hospital Management System.
"""

class HospitalManagementError(Exception):
    """Base exception class for all hospital management system errors."""
    def __init__(self, message, error_code=None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)

class ValidationError(HospitalManagementError):
    """Raised when data validation fails."""
    pass

class AuthenticationError(HospitalManagementError):
    """Raised when authentication fails."""
    pass

class AuthorizationError(HospitalManagementError):
    """Raised when user lacks permission for an action."""
    pass

class AppointmentError(HospitalManagementError):
    """Raised when appointment-related operations fail."""
    pass

class AppointmentConflictError(AppointmentError):
    """Raised when appointment scheduling conflicts occur."""
    pass

class AppointmentNotFoundError(AppointmentError):
    """Raised when requested appointment is not found."""
    pass

class UserError(HospitalManagementError):
    """Raised when user-related operations fail."""
    pass

class UserNotFoundError(UserError):
    """Raised when requested user is not found."""
    pass

class DuplicateUserError(UserError):
    """Raised when attempting to create duplicate user."""
    pass

class FinancialError(HospitalManagementError):
    """Raised when financial operations fail."""
    pass

class InsufficientFundsError(FinancialError):
    """Raised when payment amount is insufficient."""
    pass

class PaymentProcessingError(FinancialError):
    """Raised when payment processing fails."""
    pass

class MedicalRecordError(HospitalManagementError):
    """Raised when medical record operations fail."""
    pass

class DatabaseError(HospitalManagementError):
    """Raised when database operations fail."""
    pass

class ConfigurationError(HospitalManagementError):
    """Raised when system configuration is invalid."""
    pass