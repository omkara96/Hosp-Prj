"""
Financial Blueprint Forms

This module contains form classes for financial management
including transaction tracking and salary management forms.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, DecimalField, DateField, TextAreaField, SubmitField, HiddenField
from wtforms.validators import DataRequired, NumberRange, Optional


class TransactionForm(FlaskForm):
    """Form for recording financial transactions."""
    transaction_type = SelectField('Transaction Type', choices=[
        ('INCOME', 'Income'),
        ('EXPENSE', 'Expense')
    ], validators=[DataRequired()])
    category = StringField('Category', validators=[DataRequired()])
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0)])
    description = TextAreaField('Description', validators=[DataRequired()])
    transaction_date = DateField('Transaction Date', validators=[DataRequired()])
    submit = SubmitField('Record Transaction')


class PaymentForm(FlaskForm):
    """Form for processing patient payments."""
    billing_id = HiddenField('Billing ID', validators=[DataRequired()])
    payment_amount = DecimalField('Payment Amount', validators=[DataRequired(), NumberRange(min=0.01)])
    payment_method = SelectField('Payment Method', choices=[
        ('CASH', 'Cash'),
        ('CARD', 'Credit/Debit Card'),
        ('BANK_TRANSFER', 'Bank Transfer'),
        ('INSURANCE', 'Insurance')
    ], validators=[DataRequired()])
    notes = TextAreaField('Payment Notes', validators=[Optional()])
    submit = SubmitField('Process Payment')


class BillingForm(FlaskForm):
    """Form for creating patient billing records."""
    patient_id = SelectField('Patient', coerce=int, validators=[DataRequired()])
    appointment_id = SelectField('Appointment', coerce=int, validators=[Optional()])
    total_amount = DecimalField('Total Amount', validators=[DataRequired(), NumberRange(min=0)])
    description = TextAreaField('Billing Description', validators=[DataRequired()])
    due_date = DateField('Due Date', validators=[Optional()])
    submit = SubmitField('Create Bill')


class SalaryForm(FlaskForm):
    """Form for managing staff salaries."""
    employee_id = SelectField('Employee', coerce=int, validators=[DataRequired()])
    base_salary = DecimalField('Base Salary', validators=[DataRequired(), NumberRange(min=0)])
    bonus = DecimalField('Bonus', validators=[Optional(), NumberRange(min=0)], default=0.00)
    deductions = DecimalField('Deductions', validators=[Optional(), NumberRange(min=0)], default=0.00)
    pay_period = StringField('Pay Period', validators=[DataRequired()], 
                           render_kw={"placeholder": "e.g., 2024-01, Q1-2024"})
    payment_date = DateField('Payment Date', validators=[Optional()])
    submit = SubmitField('Process Salary')


class ExpenseForm(FlaskForm):
    """Form for recording expenses."""
    category = SelectField('Expense Category', choices=[
        ('MEDICAL_EQUIPMENT', 'Medical Equipment'),
        ('UTILITIES', 'Utilities'),
        ('OFFICE_SUPPLIES', 'Office Supplies'),
        ('MAINTENANCE', 'Maintenance'),
        ('INSURANCE', 'Insurance'),
        ('RENT', 'Rent'),
        ('MARKETING', 'Marketing'),
        ('TRAINING', 'Training'),
        ('OTHER', 'Other')
    ], validators=[DataRequired()])
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0)])
    description = TextAreaField('Description', validators=[DataRequired()])
    vendor = StringField('Vendor/Supplier', validators=[Optional()])
    expense_date = DateField('Expense Date', validators=[DataRequired()])
    receipt_number = StringField('Receipt/Invoice Number', validators=[Optional()])
    submit = SubmitField('Record Expense')