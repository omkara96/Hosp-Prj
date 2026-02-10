"""
Database Models Package

This package contains all SQLAlchemy database models for the
Hospital Management System including User, Appointment, and Financial models.
"""

from app.models.user import User, Doctor, Patient
from app.models.patient import StandalonePatient
from app.models.appointment import Appointment, AppointmentBillingItem
from app.models.financial import Transaction, Salary, PatientBilling
from app.models.medical import MedicalRecord, MedicalDocument