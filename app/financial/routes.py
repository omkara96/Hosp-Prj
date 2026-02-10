"""
Financial Blueprint Routes

This module contains financial management routes including
transaction tracking, salary management, and financial reporting.
"""

from flask import render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from app.financial import bp
from app.financial.forms import TransactionForm, PaymentForm, BillingForm, SalaryForm, ExpenseForm
from app.financial.utils import (
    calculate_appointment_fee, create_patient_bill, process_payment,
    get_patient_outstanding_balance, get_overdue_bills, generate_receipt_data,
    process_salary_payment, record_expense, get_expense_summary, get_salary_summary
)
from app.models.financial import Transaction, PatientBilling, PaymentStatus, TransactionType, Salary, SalaryStatus
from app.models.user import Patient, User, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.utils.decorators import admin_required, reception_required, admin_or_reception_required
from app import db


@bp.route('/dashboard')
@login_required
@admin_or_reception_required
def dashboard():
    """Financial management dashboard with enhanced billing insights."""
    # Get financial summary data
    today = datetime.utcnow().date()
    this_month_start = today.replace(day=1)
    
    # Monthly income and expenses
    monthly_income = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == TransactionType.INCOME,
        Transaction.transaction_date >= this_month_start
    ).scalar() or 0
    
    monthly_expenses = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == TransactionType.EXPENSE,
        Transaction.transaction_date >= this_month_start
    ).scalar() or 0
    
    # Outstanding balances
    total_outstanding = db.session.query(db.func.sum(PatientBilling.outstanding_balance)).filter(
        PatientBilling.outstanding_balance > 0
    ).scalar() or 0
    
    # Overdue bills count
    overdue_count = PatientBilling.query.filter(
        PatientBilling.due_date < today,
        PatientBilling.outstanding_balance > 0
    ).count()
    
    # Recent transactions
    recent_transactions = Transaction.query.order_by(Transaction.created_at.desc()).limit(10).all()
    
    # Enhanced billing summary for current month
    from app.financial.utils import get_enhanced_billing_summary
    billing_summary = get_enhanced_billing_summary(
        start_date=datetime.combine(this_month_start, datetime.min.time())
    )
    
    return render_template('financial/dashboard.html', 
                         title='Financial Dashboard',
                         monthly_income=monthly_income,
                         monthly_expenses=monthly_expenses,
                         net_income=monthly_income - monthly_expenses,
                         total_outstanding=total_outstanding,
                         overdue_count=overdue_count,
                         recent_transactions=recent_transactions,
                         billing_summary=billing_summary)


@bp.route('/billing')
@login_required
@admin_or_reception_required
def billing_list():
    """List all patient billing records."""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'all')
    
    query = PatientBilling.query
    
    if status_filter != 'all':
        if status_filter == 'overdue':
            query = query.filter(
                PatientBilling.due_date < datetime.utcnow().date(),
                PatientBilling.outstanding_balance > 0
            )
        else:
            query = query.filter(PatientBilling.payment_status == PaymentStatus[status_filter.upper()])
    
    billing_records = query.order_by(PatientBilling.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('financial/billing_list.html',
                         title='Patient Billing',
                         billing_records=billing_records,
                         status_filter=status_filter)


@bp.route('/billing/create', methods=['GET', 'POST'])
@login_required
@admin_or_reception_required
def create_billing():
    """Create a new patient billing record."""
    form = BillingForm()
    
    # Populate patient choices
    patients = Patient.query.join(Patient.user).all()
    form.patient_id.choices = [(p.id, p.user.username) for p in patients]
    
    # Populate appointment choices (optional)
    form.appointment_id.choices = [(0, 'No specific appointment')] + [
        (a.id, f"Appointment #{a.id} - {a.appointment_date.strftime('%Y-%m-%d %H:%M')}")
        for a in Appointment.query.filter_by(status=AppointmentStatus.COMPLETED).order_by(Appointment.appointment_date.desc()).limit(50).all()
    ]
    
    if form.validate_on_submit():
        billing = create_patient_bill(
            patient_id=form.patient_id.data,
            appointment_id=form.appointment_id.data if form.appointment_id.data and form.appointment_id.data != 0 else None,
            amount=form.total_amount.data,
            description=form.description.data
        )
        
        flash('Billing record created successfully!', 'success')
        return redirect(url_for('financial.billing_detail', id=billing.id))
    
    return render_template('financial/create_billing.html',
                         title='Create Billing Record',
                         form=form)


@bp.route('/billing/<int:id>')
@login_required
@admin_or_reception_required
def billing_detail(id):
    """View billing record details with itemized charges."""
    billing = PatientBilling.query.get_or_404(id)
    
    # Get payment history (transactions related to this billing)
    payment_history = Transaction.query.filter(
        Transaction.reference_id == id,
        Transaction.transaction_type == TransactionType.INCOME
    ).order_by(Transaction.transaction_date.desc()).all()
    
    # Get itemized billing details
    from app.financial.utils import get_itemized_billing_details, get_billing_audit_trail
    itemized_details = get_itemized_billing_details(id)
    
    # Get audit trail for this billing record
    audit_trail = get_billing_audit_trail(id)
    
    return render_template('financial/billing_detail.html',
                         title=f'Billing #{billing.id}',
                         billing=billing,
                         payment_history=payment_history,
                         itemized_details=itemized_details,
                         audit_trail=audit_trail)


@bp.route('/billing/<int:id>/payment', methods=['GET', 'POST'])
@login_required
@admin_or_reception_required
def process_billing_payment(id):
    """Process payment for a billing record with audit trail."""
    billing = PatientBilling.query.get_or_404(id)
    form = PaymentForm()
    form.billing_id.data = id
    
    if form.validate_on_submit():
        # Store old values for audit trail
        old_paid_amount = float(billing.paid_amount)
        old_outstanding = float(billing.outstanding_balance)
        old_status = billing.payment_status.value
        
        success, message, updated_billing = process_payment(
            billing_id=id,
            payment_amount=form.payment_amount.data,
            payment_method=form.payment_method.data,
            processed_by=current_user.id,
            notes=form.notes.data
        )
        
        # Create audit trail for payment
        if success:
            from app.financial.utils import create_billing_audit_entry
            
            new_values = {
                'paid_amount': float(updated_billing.paid_amount),
                'outstanding_balance': float(updated_billing.outstanding_balance),
                'payment_status': updated_billing.payment_status.value
            }
            old_values = {
                'paid_amount': old_paid_amount,
                'outstanding_balance': old_outstanding,
                'payment_status': old_status
            }
            
            payment_notes = f"Payment of ₹{form.payment_amount.data} via {form.payment_method.data}"
            if form.notes.data:
                payment_notes += f" - {form.notes.data}"
            
            create_billing_audit_entry(
                billing_id=id,
                action="PAYMENT",
                old_values=old_values,
                new_values=new_values,
                user_id=current_user.id,
                notes=payment_notes
            )
        
        # Log financial transaction to audit trail
        if hasattr(current_app, 'audit_logger'):
            status = 'SUCCESS' if success else 'FAILED'
            current_app.audit_logger.log_financial_transaction(
                f'PAYMENT_{status}', 
                id, 
                form.payment_amount.data
            )
        
        if success:
            flash(message, 'success')
            return redirect(url_for('financial.billing_detail', id=id))
        else:
            flash(message, 'error')
    
    return render_template('financial/process_payment.html',
                         title=f'Process Payment - Billing #{billing.id}',
                         billing=billing,
                         form=form)


@bp.route('/transactions')
@login_required
@admin_required
def transaction_list():
    """List all financial transactions."""
    page = request.args.get('page', 1, type=int)
    type_filter = request.args.get('type', 'all')
    
    query = Transaction.query
    
    if type_filter != 'all':
        query = query.filter(Transaction.transaction_type == TransactionType[type_filter.upper()])
    
    transactions = query.order_by(Transaction.transaction_date.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('financial/transaction_list.html',
                         title='Financial Transactions',
                         transactions=transactions,
                         type_filter=type_filter)


@bp.route('/transactions/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_transaction():
    """Create a new financial transaction."""
    form = TransactionForm()
    
    if form.validate_on_submit():
        transaction = Transaction(
            transaction_type=TransactionType[form.transaction_type.data],
            category=form.category.data,
            amount=form.amount.data,
            description=form.description.data,
            transaction_date=form.transaction_date.data,
            processed_by=current_user.id
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        flash('Transaction recorded successfully!', 'success')
        return redirect(url_for('financial.transaction_list'))
    
    return render_template('financial/create_transaction.html',
                         title='Record Transaction',
                         form=form)


@bp.route('/api/calculate-fee')
@login_required
def api_calculate_fee():
    """API endpoint to calculate appointment fee."""
    doctor_id = request.args.get('doctor_id', type=int)
    appointment_type = request.args.get('type', 'consultation')
    duration = request.args.get('duration', 30, type=int)
    
    if not doctor_id:
        return jsonify({'error': 'Doctor ID is required'}), 400
    
    fee = calculate_appointment_fee(doctor_id, appointment_type, duration)
    
    return jsonify({
        'fee': float(fee),
        'formatted_fee': f"₹{fee:.2f}"
    })


@bp.route('/api/patient-balance/<int:patient_id>')
@login_required
@reception_required
def api_patient_balance(patient_id):
    """API endpoint to get patient's outstanding balance."""
    balance = get_patient_outstanding_balance(patient_id)
    
    return jsonify({
        'outstanding_balance': float(balance),
        'formatted_balance': f"₹{balance:.2f}"
    })


@bp.route('/receipt/<int:billing_id>/<payment_amount>')
@login_required
@reception_required
def generate_receipt(billing_id, payment_amount):
    """Generate payment receipt."""
    receipt_data = generate_receipt_data(billing_id, float(payment_amount))
    
    if not receipt_data:
        flash('Receipt data not found', 'error')
        return redirect(url_for('financial.billing_list'))
    
    return render_template('financial/receipt.html',
                         title='Payment Receipt',
                         receipt=receipt_data)


@bp.route('/salaries')
@login_required
@admin_required
def salary_list():
    """List all salary records."""
    page = request.args.get('page', 1, type=int)
    pay_period = request.args.get('pay_period', '')
    
    query = Salary.query
    
    if pay_period:
        query = query.filter(Salary.pay_period.contains(pay_period))
    
    salaries = query.order_by(Salary.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('financial/salary_list.html',
                         title='Salary Management',
                         salaries=salaries,
                         pay_period=pay_period)


@bp.route('/salaries/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_salary():
    """Process salary payment for an employee."""
    form = SalaryForm()
    
    # Populate employee choices (staff only)
    staff_users = User.query.filter(
        User.role.in_([UserRole.ADMIN, UserRole.DOCTOR, UserRole.RECEPTION_MANAGER]),
        User.is_active == True
    ).all()
    form.employee_id.choices = [(u.id, f"{u.username} ({u.role.value})") for u in staff_users]
    
    if form.validate_on_submit():
        success, message, salary = process_salary_payment(
            employee_id=form.employee_id.data,
            base_salary=form.base_salary.data,
            bonus=form.bonus.data or 0,
            deductions=form.deductions.data or 0,
            pay_period=form.pay_period.data,
            processed_by=current_user.id
        )
        
        if success:
            flash(message, 'success')
            return redirect(url_for('financial.salary_list'))
        else:
            flash(message, 'error')
    
    return render_template('financial/create_salary.html',
                         title='Process Salary Payment',
                         form=form)


@bp.route('/expenses')
@login_required
@admin_required
def expense_list():
    """List all expense transactions."""
    page = request.args.get('page', 1, type=int)
    category_filter = request.args.get('category', 'all')
    
    query = Transaction.query.filter(Transaction.transaction_type == TransactionType.EXPENSE)
    
    if category_filter != 'all':
        query = query.filter(Transaction.category == category_filter)
    
    expenses = query.order_by(Transaction.transaction_date.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Get expense categories for filter
    expense_categories = db.session.query(Transaction.category).filter(
        Transaction.transaction_type == TransactionType.EXPENSE
    ).distinct().all()
    categories = [cat[0] for cat in expense_categories]
    
    return render_template('financial/expense_list.html',
                         title='Expense Management',
                         expenses=expenses,
                         categories=categories,
                         category_filter=category_filter)


@bp.route('/expenses/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_expense():
    """Record a new expense."""
    form = ExpenseForm()
    
    if form.validate_on_submit():
        expense = record_expense(
            category=form.category.data,
            amount=form.amount.data,
            description=form.description.data,
            vendor=form.vendor.data,
            expense_date=form.expense_date.data,
            receipt_number=form.receipt_number.data,
            processed_by=current_user.id
        )
        
        flash('Expense recorded successfully!', 'success')
        return redirect(url_for('financial.expense_list'))
    
    return render_template('financial/create_expense.html',
                         title='Record Expense',
                         form=form)


@bp.route('/reports/expenses')
@login_required
@admin_required
def expense_report():
    """Generate expense report."""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # Convert string dates to datetime objects
    start_dt = None
    end_dt = None
    
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        except ValueError:
            flash('Invalid start date format', 'error')
    
    if end_date:
        try:
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        except ValueError:
            flash('Invalid end date format', 'error')
    
    expense_summary = get_expense_summary(start_dt, end_dt)
    
    # Get total expenses
    total_expenses = sum(cat['total_amount'] for cat in expense_summary.values())
    
    return render_template('financial/expense_report.html',
                         title='Expense Report',
                         expense_summary=expense_summary,
                         total_expenses=total_expenses,
                         start_date=start_date,
                         end_date=end_date)


@bp.route('/reports/salaries')
@login_required
@admin_required
def salary_report():
    """Generate salary report."""
    pay_period = request.args.get('pay_period', '')
    
    salary_summary = get_salary_summary(pay_period if pay_period else None)
    
    # Get recent salary records
    query = Salary.query
    if pay_period:
        query = query.filter(Salary.pay_period == pay_period)
    
    recent_salaries = query.order_by(Salary.created_at.desc()).limit(10).all()
    
    return render_template('financial/salary_report.html',
                         title='Salary Report',
                         salary_summary=salary_summary,
                         recent_salaries=recent_salaries,
                         pay_period=pay_period)


@bp.route('/reports/enhanced-billing')
@login_required
@admin_required
def enhanced_billing_report():
    """Generate enhanced billing report with itemized breakdown."""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    # Parse dates if provided
    start_datetime = None
    end_datetime = None
    
    if start_date:
        try:
            start_datetime = datetime.strptime(start_date, '%Y-%m-%d')
        except ValueError:
            flash('Invalid start date format. Please use YYYY-MM-DD.', 'error')
            return redirect(url_for('financial.enhanced_billing_report'))
    
    if end_date:
        try:
            end_datetime = datetime.strptime(end_date, '%Y-%m-%d')
            # Set to end of day
            end_datetime = end_datetime.replace(hour=23, minute=59, second=59)
        except ValueError:
            flash('Invalid end date format. Please use YYYY-MM-DD.', 'error')
            return redirect(url_for('financial.enhanced_billing_report'))
    
    # Get enhanced billing summary
    from app.financial.utils import get_enhanced_billing_summary
    billing_summary = get_enhanced_billing_summary(start_datetime, end_datetime)
    
    # Get detailed billing records for the period
    query = PatientBilling.query
    if start_datetime:
        query = query.filter(PatientBilling.billing_date >= start_datetime)
    if end_datetime:
        query = query.filter(PatientBilling.billing_date <= end_datetime)
    
    billing_records = query.order_by(PatientBilling.billing_date.desc()).all()
    
    # Get itemized details for each billing record
    from app.financial.utils import get_itemized_billing_details
    detailed_records = []
    for billing in billing_records:
        itemized_details = get_itemized_billing_details(billing.id)
        if itemized_details:
            detailed_records.append(itemized_details)
    
    return render_template('financial/enhanced_billing_report.html',
                         title='Enhanced Billing Report',
                         billing_summary=billing_summary,
                         detailed_records=detailed_records,
                         start_date=start_date,
                         end_date=end_date)


@bp.route('/api/expense-categories')
@login_required
@admin_required
def api_expense_categories():
    """API endpoint to get expense categories."""
    categories = db.session.query(Transaction.category).filter(
        Transaction.transaction_type == TransactionType.EXPENSE
    ).distinct().all()
    
    return jsonify({
        'categories': [cat[0] for cat in categories]
    })


@bp.route('/analytics')
@login_required
@admin_required
def analytics():
    """Financial analytics dashboard with charts and KPIs."""
    from datetime import datetime, timedelta
    import json
    
    # Date ranges
    today = datetime.utcnow().date()
    this_month_start = today.replace(day=1)
    last_month_start = (this_month_start - timedelta(days=1)).replace(day=1)
    last_month_end = this_month_start - timedelta(days=1)
    
    # Current month data
    monthly_income = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == TransactionType.INCOME,
        Transaction.transaction_date >= this_month_start
    ).scalar() or 0
    
    monthly_expenses = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == TransactionType.EXPENSE,
        Transaction.transaction_date >= this_month_start
    ).scalar() or 0
    
    # Last month data for comparison
    last_month_income = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == TransactionType.INCOME,
        Transaction.transaction_date >= last_month_start,
        Transaction.transaction_date <= last_month_end
    ).scalar() or 0
    
    last_month_expenses = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == TransactionType.EXPENSE,
        Transaction.transaction_date >= last_month_start,
        Transaction.transaction_date <= last_month_end
    ).scalar() or 0
    
    # Calculate growth percentages
    revenue_growth = ((monthly_income - last_month_income) / last_month_income * 100) if last_month_income > 0 else 0
    expense_growth = ((monthly_expenses - last_month_expenses) / last_month_expenses * 100) if last_month_expenses > 0 else 0
    
    # Profit margin
    profit_margin = ((monthly_income - monthly_expenses) / monthly_income * 100) if monthly_income > 0 else 0
    last_month_margin = ((last_month_income - last_month_expenses) / last_month_income * 100) if last_month_income > 0 else 0
    margin_change = profit_margin - last_month_margin
    
    # Outstanding balances
    total_outstanding = db.session.query(db.func.sum(PatientBilling.outstanding_balance)).filter(
        PatientBilling.outstanding_balance > 0
    ).scalar() or 0
    
    outstanding_count = PatientBilling.query.filter(
        PatientBilling.outstanding_balance > 0
    ).count()
    
    # Collection rate (percentage of bills that are fully paid)
    total_bills = PatientBilling.query.count()
    paid_bills = PatientBilling.query.filter(PatientBilling.payment_status == PaymentStatus.PAID).count()
    collection_rate = (paid_bills / total_bills * 100) if total_bills > 0 else 0
    
    # Average appointment value
    avg_appointment_value = db.session.query(db.func.avg(Appointment.fee_amount)).scalar() or 0
    
    # Appointments this month
    appointments_this_month = Appointment.query.filter(
        Appointment.appointment_date >= this_month_start
    ).count()
    
    # Monthly payroll (current month salary expenses)
    monthly_payroll = db.session.query(db.func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == TransactionType.EXPENSE,
        Transaction.category == 'Staff Salary',
        Transaction.transaction_date >= this_month_start
    ).scalar() or 0
    
    # Average days outstanding
    overdue_bills = PatientBilling.query.filter(
        PatientBilling.outstanding_balance > 0,
        PatientBilling.due_date < today
    ).all()
    
    if overdue_bills:
        total_days = sum((today - bill.due_date).days for bill in overdue_bills)
        days_outstanding = total_days / len(overdue_bills)
    else:
        days_outstanding = 0
    
    # Financial health score (simple calculation)
    health_factors = [
        min(100, max(0, 50 + revenue_growth)),  # Revenue growth factor
        min(100, max(0, 100 - expense_growth)) if expense_growth > 0 else 100,  # Expense control
        collection_rate,  # Collection rate
        min(100, profit_margin * 2) if profit_margin > 0 else 0  # Profit margin factor
    ]
    financial_health_score = int(sum(health_factors) / len(health_factors))
    
    # Chart data for last 6 months
    chart_data = []
    chart_labels = []
    revenue_data = []
    expense_data = []
    
    for i in range(5, -1, -1):
        month_start = (today.replace(day=1) - timedelta(days=i*30)).replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        month_income = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.transaction_type == TransactionType.INCOME,
            Transaction.transaction_date >= month_start,
            Transaction.transaction_date <= month_end
        ).scalar() or 0
        
        month_expenses = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.transaction_date >= month_start,
            Transaction.transaction_date <= month_end
        ).scalar() or 0
        
        chart_labels.append(month_start.strftime('%b %Y'))
        revenue_data.append(float(month_income))
        expense_data.append(float(month_expenses))
    
    # Expense distribution data
    expense_summary = get_expense_summary(this_month_start, None)
    expense_categories = list(expense_summary.keys())
    expense_amounts = [expense_summary[cat]['total_amount'] for cat in expense_categories]
    
    # Large transactions (over ₹500)
    large_transactions = Transaction.query.filter(
        Transaction.amount >= 500,
        Transaction.transaction_date >= this_month_start
    ).order_by(Transaction.amount.desc()).limit(5).all()
    
    # Overdue bills for alerts
    overdue_bills_alert = PatientBilling.query.filter(
        PatientBilling.due_date < today,
        PatientBilling.outstanding_balance > 0
    ).order_by(PatientBilling.due_date.asc()).limit(5).all()
    
    return render_template('financial/analytics.html',
                         title='Financial Analytics',
                         monthly_income=monthly_income,
                         monthly_expenses=monthly_expenses,
                         revenue_growth=round(revenue_growth, 1),
                         expense_growth=round(expense_growth, 1),
                         profit_margin=round(profit_margin, 1),
                         margin_change=round(margin_change, 1),
                         total_outstanding=total_outstanding,
                         outstanding_count=outstanding_count,
                         collection_rate=round(collection_rate, 1),
                         financial_health_score=financial_health_score,
                         avg_appointment_value=avg_appointment_value,
                         appointments_this_month=appointments_this_month,
                         monthly_payroll=monthly_payroll,
                         days_outstanding=round(days_outstanding, 1),
                         chart_labels=json.dumps(chart_labels),
                         revenue_data=json.dumps(revenue_data),
                         expense_data=json.dumps(expense_data),
                         expense_categories=json.dumps(expense_categories),
                         expense_amounts=json.dumps(expense_amounts),
                         large_transactions=large_transactions,
                         overdue_bills=overdue_bills_alert)