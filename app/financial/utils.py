"""
Financial Utilities

This module contains utility functions for financial calculations,
fee management, and billing operations.
"""

from decimal import Decimal
from datetime import datetime, timedelta
from app.models.user import Doctor, User
from app.models.appointment import Appointment
from app.models.financial import PatientBilling, PaymentStatus, Transaction, TransactionType, Salary, SalaryStatus
from app import db


def calculate_appointment_fee(doctor_id, appointment_type='consultation', duration=30):
    """
    Calculate appointment fee based on doctor's consultation fee and appointment type.
    
    Args:
        doctor_id (int): ID of the doctor
        appointment_type (str): Type of appointment (consultation, follow_up, emergency)
        duration (int): Duration of appointment in minutes
        
    Returns:
        Decimal: Calculated fee amount
    """
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return Decimal('0.00')
    
    base_fee = doctor.consultation_fee or Decimal('100.00')
    
    # Fee multipliers based on appointment type
    type_multipliers = {
        'consultation': Decimal('1.0'),
        'follow_up': Decimal('0.7'),
        'emergency': Decimal('1.5'),
        'specialist': Decimal('1.3')
    }
    
    # Duration multiplier (base is 30 minutes)
    duration_multiplier = Decimal(str(duration)) / Decimal('30')
    
    type_multiplier = type_multipliers.get(appointment_type, Decimal('1.0'))
    
    calculated_fee = base_fee * type_multiplier * duration_multiplier
    
    # Round to 2 decimal places
    return calculated_fee.quantize(Decimal('0.01'))


def create_patient_bill(patient_id, appointment_id=None, amount=None, description="Medical services"):
    """
    Create a billing record for a patient with enhanced billing support.
    
    Args:
        patient_id (int): ID of the patient
        appointment_id (int, optional): ID of the related appointment
        amount (Decimal, optional): Bill amount (calculated from appointment if not provided)
        description (str): Description of the bill
        
    Returns:
        PatientBilling: Created billing record
    """
    if appointment_id and not amount:
        appointment = Appointment.query.get(appointment_id)
        if appointment:
            # Use total billing amount including additional items
            amount = appointment.get_total_billing_amount()
    
    if not amount:
        amount = Decimal('0.00')
    
    # Set due date to 30 days from now
    due_date = datetime.utcnow() + timedelta(days=30)
    
    billing = PatientBilling(
        patient_id=patient_id,
        appointment_id=appointment_id,
        total_amount=amount,
        outstanding_balance=amount,
        payment_status=PaymentStatus.PENDING,
        due_date=due_date
    )
    
    db.session.add(billing)
    db.session.commit()
    
    return billing


def process_payment(billing_id, payment_amount, payment_method='CASH', processed_by=None, notes=None):
    """
    Process a payment for a patient billing record.
    
    Args:
        billing_id (int): ID of the billing record
        payment_amount (Decimal): Amount being paid
        payment_method (str): Method of payment
        processed_by (int): ID of user processing the payment
        notes (str, optional): Payment notes
        
    Returns:
        tuple: (success: bool, message: str, billing: PatientBilling)
    """
    billing = PatientBilling.query.get(billing_id)
    if not billing:
        return False, "Billing record not found", None
    
    if payment_amount <= 0:
        return False, "Payment amount must be greater than zero", billing
    
    if payment_amount > billing.outstanding_balance:
        return False, "Payment amount exceeds outstanding balance", billing
    
    # Update billing record
    billing.paid_amount += payment_amount
    billing.outstanding_balance -= payment_amount
    billing.updated_at = datetime.utcnow()
    
    # Update payment status
    if billing.outstanding_balance == 0:
        billing.payment_status = PaymentStatus.PAID
    elif billing.paid_amount > 0:
        billing.payment_status = PaymentStatus.PARTIAL
    
    # Create transaction record
    transaction_description = f"Payment for billing #{billing_id}"
    if notes:
        transaction_description += f" - {notes}"
    
    transaction = Transaction(
        transaction_type=TransactionType.INCOME,
        category=f"Patient Payment - {payment_method}",
        amount=payment_amount,
        description=transaction_description,
        reference_id=billing_id,
        processed_by=processed_by or 1,  # Default to admin if not specified
        transaction_date=datetime.utcnow()
    )
    
    db.session.add(transaction)
    db.session.commit()
    
    return True, "Payment processed successfully", billing


def get_patient_outstanding_balance(patient_id):
    """
    Get total outstanding balance for a patient.
    
    Args:
        patient_id (int): ID of the patient
        
    Returns:
        Decimal: Total outstanding balance
    """
    total = db.session.query(db.func.sum(PatientBilling.outstanding_balance)).filter(
        PatientBilling.patient_id == patient_id,
        PatientBilling.outstanding_balance > 0
    ).scalar()
    
    return total or Decimal('0.00')


def get_overdue_bills():
    """
    Get all overdue billing records.
    
    Returns:
        list: List of overdue PatientBilling records
    """
    today = datetime.utcnow().date()
    
    overdue_bills = PatientBilling.query.filter(
        PatientBilling.due_date < today,
        PatientBilling.outstanding_balance > 0,
        PatientBilling.payment_status != PaymentStatus.PAID
    ).all()
    
    # Update status to overdue
    for bill in overdue_bills:
        if bill.payment_status != PaymentStatus.OVERDUE:
            bill.payment_status = PaymentStatus.OVERDUE
    
    db.session.commit()
    
    return overdue_bills


def generate_receipt_data(billing_id, payment_amount):
    """
    Generate receipt data for a payment.
    
    Args:
        billing_id (int): ID of the billing record
        payment_amount (Decimal): Amount paid
        
    Returns:
        dict: Receipt data
    """
    billing = PatientBilling.query.get(billing_id)
    if not billing:
        return None
    
    receipt_data = {
        'receipt_number': f"RCP-{billing_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        'date': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
        'patient_name': billing.patient.user.username,
        'patient_id': billing.patient_id,
        'billing_id': billing_id,
        'payment_amount': payment_amount,
        'outstanding_balance': billing.outstanding_balance,
        'total_bill': billing.total_amount,
        'payment_status': billing.payment_status.value
    }
    
    if billing.appointment:
        receipt_data.update({
            'appointment_id': billing.appointment_id,
            'doctor_name': billing.appointment.doctor.user.username,
            'appointment_date': billing.appointment.appointment_date.strftime('%Y-%m-%d %H:%M')
        })
    
    return receipt_data


def process_salary_payment(employee_id, base_salary, bonus=0, deductions=0, pay_period=None, processed_by=None):
    """
    Process salary payment for an employee.
    
    Args:
        employee_id (int): ID of the employee
        base_salary (Decimal): Base salary amount
        bonus (Decimal): Bonus amount
        deductions (Decimal): Deductions amount
        pay_period (str): Pay period identifier
        processed_by (int): ID of user processing the salary
        
    Returns:
        tuple: (success: bool, message: str, salary: Salary)
    """
    employee = User.query.get(employee_id)
    if not employee:
        return False, "Employee not found", None
    
    # Calculate net salary
    net_salary = base_salary + bonus - deductions
    
    if net_salary < 0:
        return False, "Net salary cannot be negative", None
    
    # Check if salary already exists for this period
    existing_salary = Salary.query.filter_by(
        employee_id=employee_id,
        pay_period=pay_period
    ).first()
    
    if existing_salary:
        return False, f"Salary already processed for {pay_period}", existing_salary
    
    # Create salary record
    salary = Salary(
        employee_id=employee_id,
        base_salary=base_salary,
        bonus=bonus,
        deductions=deductions,
        net_salary=net_salary,
        pay_period=pay_period,
        payment_date=datetime.utcnow(),
        status=SalaryStatus.PAID
    )
    
    # Create expense transaction
    transaction = Transaction(
        transaction_type=TransactionType.EXPENSE,
        category="Staff Salary",
        amount=net_salary,
        description=f"Salary payment for {employee.username} - {pay_period}",
        reference_id=employee_id,
        processed_by=processed_by or 1,
        transaction_date=datetime.utcnow()
    )
    
    db.session.add(salary)
    db.session.add(transaction)
    db.session.commit()
    
    return True, "Salary processed successfully", salary


def record_expense(category, amount, description, vendor=None, expense_date=None, receipt_number=None, processed_by=None):
    """
    Record an expense transaction.
    
    Args:
        category (str): Expense category
        amount (Decimal): Expense amount
        description (str): Expense description
        vendor (str, optional): Vendor/supplier name
        expense_date (datetime, optional): Date of expense
        receipt_number (str, optional): Receipt/invoice number
        processed_by (int): ID of user recording the expense
        
    Returns:
        Transaction: Created transaction record
    """
    if not expense_date:
        expense_date = datetime.utcnow()
    
    # Create detailed description
    full_description = description
    if vendor:
        full_description += f" - Vendor: {vendor}"
    if receipt_number:
        full_description += f" - Receipt: {receipt_number}"
    
    transaction = Transaction(
        transaction_type=TransactionType.EXPENSE,
        category=category,
        amount=amount,
        description=full_description,
        processed_by=processed_by or 1,
        transaction_date=expense_date
    )
    
    db.session.add(transaction)
    db.session.commit()
    
    return transaction


def get_expense_summary(start_date=None, end_date=None):
    """
    Get expense summary by category.
    
    Args:
        start_date (datetime, optional): Start date for filtering
        end_date (datetime, optional): End date for filtering
        
    Returns:
        dict: Expense summary by category
    """
    query = db.session.query(
        Transaction.category,
        db.func.sum(Transaction.amount).label('total_amount'),
        db.func.count(Transaction.id).label('transaction_count')
    ).filter(Transaction.transaction_type == TransactionType.EXPENSE)
    
    if start_date:
        query = query.filter(Transaction.transaction_date >= start_date)
    if end_date:
        query = query.filter(Transaction.transaction_date <= end_date)
    
    results = query.group_by(Transaction.category).all()
    
    summary = {}
    for category, total_amount, count in results:
        # Normalize salary expense categories to "Employee Salaries"
        display_category = category
        if category == "Staff Salary":
            display_category = "Employee Salaries"
        
        # If we already have this display category, aggregate the amounts
        if display_category in summary:
            summary[display_category]['total_amount'] += float(total_amount)
            summary[display_category]['transaction_count'] += count
        else:
            summary[display_category] = {
                'total_amount': float(total_amount),
                'transaction_count': count
            }
    
    return summary


def get_salary_summary(pay_period=None):
    """
    Get salary summary for a specific pay period or all periods.
    
    Args:
        pay_period (str, optional): Specific pay period to filter
        
    Returns:
        dict: Salary summary
    """
    query = Salary.query
    
    if pay_period:
        query = query.filter(Salary.pay_period == pay_period)
    
    salaries = query.all()
    
    total_base = sum(s.base_salary for s in salaries)
    total_bonus = sum(s.bonus for s in salaries)
    total_deductions = sum(s.deductions for s in salaries)
    total_net = sum(s.net_salary for s in salaries)
    
    return {
        'total_employees': len(salaries),
        'total_base_salary': float(total_base),
        'total_bonus': float(total_bonus),
        'total_deductions': float(total_deductions),
        'total_net_salary': float(total_net)
    }


def get_itemized_billing_details(billing_id):
    """
    Get detailed billing information including itemized charges.
    
    Args:
        billing_id (int): ID of the billing record
        
    Returns:
        dict: Detailed billing information with itemized breakdown
    """
    billing = PatientBilling.query.get(billing_id)
    if not billing:
        return None
    
    billing_details = {
        'billing_id': billing_id,
        'patient_name': billing.patient.user.username,
        'patient_id': billing.patient_id,
        'total_amount': float(billing.total_amount),
        'paid_amount': float(billing.paid_amount),
        'outstanding_balance': float(billing.outstanding_balance),
        'payment_status': billing.payment_status.value,
        'billing_date': billing.billing_date,
        'due_date': billing.due_date,
        'consultation_fee': 0.00,
        'additional_items': [],
        'additional_items_total': 0.00
    }
    
    if billing.appointment:
        billing_details.update({
            'appointment_id': billing.appointment_id,
            'doctor_name': billing.appointment.doctor.user.username,
            'appointment_date': billing.appointment.appointment_date,
            'consultation_fee': float(billing.appointment.fee_amount or 0)
        })
        
        # Get additional billing items
        additional_items = []
        additional_total = Decimal('0.00')
        
        for item in billing.appointment.billing_items:
            item_data = {
                'id': item.id,
                'description': item.description,
                'amount': float(item.amount),
                'created_at': item.created_at
            }
            additional_items.append(item_data)
            additional_total += item.amount
        
        billing_details['additional_items'] = additional_items
        billing_details['additional_items_total'] = float(additional_total)
    
    return billing_details


def get_enhanced_billing_summary(start_date=None, end_date=None):
    """
    Get enhanced billing summary including itemized charges breakdown.
    
    Args:
        start_date (datetime, optional): Start date for filtering
        end_date (datetime, optional): End date for filtering
        
    Returns:
        dict: Enhanced billing summary with itemized breakdown
    """
    query = PatientBilling.query
    
    if start_date:
        query = query.filter(PatientBilling.billing_date >= start_date)
    if end_date:
        query = query.filter(PatientBilling.billing_date <= end_date)
    
    billing_records = query.all()
    
    summary = {
        'total_bills': len(billing_records),
        'total_billed_amount': 0.00,
        'total_paid_amount': 0.00,
        'total_outstanding': 0.00,
        'consultation_fees_total': 0.00,
        'additional_items_total': 0.00,
        'payment_status_breakdown': {
            'PENDING': 0,
            'PARTIAL': 0,
            'PAID': 0,
            'OVERDUE': 0,
            'CANCELLED': 0
        },
        'top_additional_services': {}
    }
    
    for billing in billing_records:
        summary['total_billed_amount'] += float(billing.total_amount)
        summary['total_paid_amount'] += float(billing.paid_amount)
        summary['total_outstanding'] += float(billing.outstanding_balance)
        summary['payment_status_breakdown'][billing.payment_status.value] += 1
        
        if billing.appointment:
            # Add consultation fee
            consultation_fee = float(billing.appointment.fee_amount or 0)
            summary['consultation_fees_total'] += consultation_fee
            
            # Add additional items
            for item in billing.appointment.billing_items:
                item_amount = float(item.amount)
                summary['additional_items_total'] += item_amount
                
                # Track popular additional services
                service_name = item.description
                if service_name in summary['top_additional_services']:
                    summary['top_additional_services'][service_name]['count'] += 1
                    summary['top_additional_services'][service_name]['total_amount'] += item_amount
                else:
                    summary['top_additional_services'][service_name] = {
                        'count': 1,
                        'total_amount': item_amount
                    }
    
    # Sort top additional services by total amount
    summary['top_additional_services'] = dict(
        sorted(summary['top_additional_services'].items(), 
               key=lambda x: x[1]['total_amount'], reverse=True)[:10]
    )
    
    return summary


def create_billing_audit_entry(billing_id, action, old_values=None, new_values=None, user_id=None, notes=None):
    """
    Create an audit trail entry for billing modifications.
    
    Args:
        billing_id (int): ID of the billing record
        action (str): Action performed (CREATE, UPDATE, PAYMENT, CANCEL)
        old_values (dict, optional): Previous values before change
        new_values (dict, optional): New values after change
        user_id (int, optional): ID of user performing the action
        notes (str, optional): Additional notes about the change
        
    Returns:
        Transaction: Created audit transaction record
    """
    # Create a detailed description for the audit trail
    description = f"Billing {action.lower()} - Record #{billing_id}"
    
    if old_values and new_values:
        changes = []
        for key in new_values:
            if key in old_values and old_values[key] != new_values[key]:
                changes.append(f"{key}: {old_values[key]} → {new_values[key]}")
        
        if changes:
            description += f" - Changes: {', '.join(changes)}"
    
    if notes:
        description += f" - Notes: {notes}"
    
    # Create audit transaction (using EXPENSE type with $0 amount for audit purposes)
    audit_transaction = Transaction(
        transaction_type=TransactionType.EXPENSE,
        category="Billing Audit",
        amount=Decimal('0.00'),
        description=description,
        reference_id=billing_id,
        processed_by=user_id or 1,
        transaction_date=datetime.utcnow()
    )
    
    db.session.add(audit_transaction)
    db.session.commit()
    
    return audit_transaction


def get_billing_audit_trail(billing_id):
    """
    Get audit trail for a specific billing record.
    
    Args:
        billing_id (int): ID of the billing record
        
    Returns:
        list: List of audit trail entries
    """
    audit_entries = Transaction.query.filter(
        Transaction.category == "Billing Audit",
        Transaction.reference_id == billing_id
    ).order_by(Transaction.transaction_date.desc()).all()
    
    return audit_entries