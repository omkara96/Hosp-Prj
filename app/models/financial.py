"""
Financial Models

This module contains financial management database models including
transactions, salary management, and patient billing.
"""

from datetime import datetime
from enum import Enum
from app import db


class TransactionType(Enum):
    """Enumeration for transaction types."""
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"


class PaymentStatus(Enum):
    """Enumeration for payment status."""
    PENDING = "PENDING"
    PARTIAL = "PARTIAL"
    PAID = "PAID"
    OVERDUE = "OVERDUE"
    CANCELLED = "CANCELLED"


class SalaryStatus(Enum):
    """Enumeration for salary payment status."""
    PENDING = "PENDING"
    PAID = "PAID"


class Transaction(db.Model):
    """Financial transaction model for tracking income and expenses."""
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    transaction_type = db.Column(db.Enum(TransactionType), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    description = db.Column(db.Text, nullable=False)
    reference_id = db.Column(db.Integer)  # Generic reference to other records
    processed_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    transaction_date = db.Column(db.DateTime, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    processed_by_user = db.relationship('User', backref='processed_transactions')
    
    def __repr__(self):
        return f'<Transaction {self.id}: {self.transaction_type.value} - {self.amount}>'


class Salary(db.Model):
    """Staff salary management model."""
    __tablename__ = 'salaries'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    base_salary = db.Column(db.Numeric(12, 2), nullable=False)
    bonus = db.Column(db.Numeric(12, 2), default=0.00)
    deductions = db.Column(db.Numeric(12, 2), default=0.00)
    net_salary = db.Column(db.Numeric(12, 2), nullable=False)
    pay_period = db.Column(db.String(50), nullable=False)  # e.g., "2024-01", "Q1-2024"
    payment_date = db.Column(db.DateTime)
    status = db.Column(db.Enum(SalaryStatus), default=SalaryStatus.PENDING, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    employee = db.relationship('User', backref='salary_records')
    
    def __repr__(self):
        return f'<Salary {self.id}: {self.employee.username} - {self.pay_period}>'


class PatientBilling(db.Model):
    """Patient billing and payment tracking model."""
    __tablename__ = 'patient_billing'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'))
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    paid_amount = db.Column(db.Numeric(10, 2), default=0.00, nullable=False)
    outstanding_balance = db.Column(db.Numeric(10, 2), nullable=False)
    payment_status = db.Column(db.Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    billing_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    due_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    patient = db.relationship('Patient', backref='billing_records')
    appointment = db.relationship('Appointment', backref='billing_records')
    
    def __repr__(self):
        return f'<PatientBilling {self.id}: {self.patient.user.username} - {self.total_amount}>'