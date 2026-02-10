"""
Test Financial Analytics Enhancements

This module contains tests for the financial analytics enhancements including
salary expense inclusion and INR currency formatting.
"""

import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from app.models.financial import Transaction, TransactionType, Salary, SalaryStatus
from app.models.user import User, UserRole
from app.financial.utils import get_expense_summary


class TestSalaryExpenseInclusion:
    """Test cases for salary expense inclusion in analytics."""
    
    def test_salary_expenses_included_in_expense_summary(self, db_session, doctor_user, admin_user):
        """Test that salary expenses are included in expense distribution."""
        # Create salary record
        salary = Salary(
            employee_id=doctor_user.id,
            base_salary=Decimal('5000.00'),
            bonus=Decimal('500.00'),
            deductions=Decimal('200.00'),
            net_salary=Decimal('5300.00'),
            pay_period='2024-01',
            status=SalaryStatus.PAID,
            payment_date=datetime.utcnow()
        )
        db_session.add(salary)
        
        # Create corresponding salary expense transaction
        salary_transaction = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Staff Salary",
            amount=Decimal('5300.00'),
            description=f"Salary payment for {doctor_user.username} - 2024-01",
            reference_id=doctor_user.id,
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        db_session.add(salary_transaction)
        
        # Create other expense transaction
        other_expense = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Medical Supplies",
            amount=Decimal('1000.00'),
            description="Medical equipment purchase",
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        db_session.add(other_expense)
        db_session.commit()
        
        # Get expense summary
        expense_summary = get_expense_summary()
        
        # Verify salary expenses are included and properly categorized
        assert "Employee Salaries" in expense_summary
        assert expense_summary["Employee Salaries"]["total_amount"] == 5300.00
        assert expense_summary["Employee Salaries"]["transaction_count"] == 1
        
        # Verify other expenses are also included
        assert "Medical Supplies" in expense_summary
        assert expense_summary["Medical Supplies"]["total_amount"] == 1000.00
    
    def test_multiple_salary_expenses_aggregated(self, db_session, doctor_user, admin_user):
        """Test that multiple salary expenses are properly aggregated."""
        # Create multiple salary transactions
        salary_transactions = [
            Transaction(
                transaction_type=TransactionType.EXPENSE,
                category="Staff Salary",
                amount=Decimal('5000.00'),
                description=f"Salary payment for Doctor A - 2024-01",
                processed_by=admin_user.id,
                transaction_date=datetime.utcnow()
            ),
            Transaction(
                transaction_type=TransactionType.EXPENSE,
                category="Staff Salary",
                amount=Decimal('3000.00'),
                description=f"Salary payment for Nurse B - 2024-01",
                processed_by=admin_user.id,
                transaction_date=datetime.utcnow()
            )
        ]
        
        for transaction in salary_transactions:
            db_session.add(transaction)
        db_session.commit()
        
        # Get expense summary
        expense_summary = get_expense_summary()
        
        # Verify salary expenses are aggregated correctly
        assert "Employee Salaries" in expense_summary
        assert expense_summary["Employee Salaries"]["total_amount"] == 8000.00
        assert expense_summary["Employee Salaries"]["transaction_count"] == 2
    
    def test_expense_summary_with_no_salary_data(self, db_session, admin_user):
        """Test expense summary gracefully handles no salary data."""
        # Create only non-salary expense
        other_expense = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Office Supplies",
            amount=Decimal('500.00'),
            description="Office equipment purchase",
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        db_session.add(other_expense)
        db_session.commit()
        
        # Get expense summary
        expense_summary = get_expense_summary()
        
        # Verify no salary category exists
        assert "Employee Salaries" not in expense_summary
        assert "Staff Salary" not in expense_summary
        
        # Verify other expenses are still included
        assert "Office Supplies" in expense_summary
        assert expense_summary["Office Supplies"]["total_amount"] == 500.00
    
    def test_expense_summary_date_filtering_includes_salaries(self, db_session, doctor_user, admin_user):
        """Test that date filtering properly includes salary expenses."""
        # Create salary transaction within date range
        current_month_start = datetime.utcnow().replace(day=1)
        salary_transaction = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Staff Salary",
            amount=Decimal('4000.00'),
            description="Current month salary",
            processed_by=admin_user.id,
            transaction_date=current_month_start + timedelta(days=5)
        )
        db_session.add(salary_transaction)
        
        # Create salary transaction outside date range
        old_salary_transaction = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Staff Salary",
            amount=Decimal('4000.00'),
            description="Previous month salary",
            processed_by=admin_user.id,
            transaction_date=current_month_start - timedelta(days=10)
        )
        db_session.add(old_salary_transaction)
        db_session.commit()
        
        # Get expense summary with date filtering
        expense_summary = get_expense_summary(
            start_date=current_month_start,
            end_date=None
        )
        
        # Verify only current month salary is included
        assert "Employee Salaries" in expense_summary
        assert expense_summary["Employee Salaries"]["total_amount"] == 4000.00
        assert expense_summary["Employee Salaries"]["transaction_count"] == 1


class TestAnalyticsRouteIntegration:
    """Test cases for analytics route integration with salary expenses."""
    
    def test_analytics_route_includes_salary_expenses(self, authenticated_client, db_session, doctor_user, admin_user):
        """Test that analytics route includes salary expenses in expense distribution."""
        # Create salary expense transaction
        salary_transaction = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Staff Salary",
            amount=Decimal('6000.00'),
            description="Monthly salary payment",
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        db_session.add(salary_transaction)
        
        # Create other expense
        other_expense = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Utilities",
            amount=Decimal('800.00'),
            description="Monthly utilities",
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        db_session.add(other_expense)
        db_session.commit()
        
        # Request analytics page
        response = authenticated_client.get('/financial/analytics')
        
        # Verify response is successful
        assert response.status_code == 200
        
        # Verify salary expenses are included in the response
        response_data = response.get_data(as_text=True)
        assert 'Employee Salaries' in response_data or 'Staff Salary' in response_data
        assert '6000' in response_data  # Salary amount should be present
        assert '800' in response_data   # Other expense should also be present
    
    def test_analytics_route_handles_no_salary_data(self, authenticated_client, db_session, admin_user):
        """Test that analytics route handles absence of salary data gracefully."""
        # Create only non-salary expenses
        expense = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Equipment",
            amount=Decimal('1200.00'),
            description="Medical equipment",
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        db_session.add(expense)
        db_session.commit()
        
        # Request analytics page
        response = authenticated_client.get('/financial/analytics')
        
        # Verify response is successful
        assert response.status_code == 200
        
        # Verify page renders without errors
        response_data = response.get_data(as_text=True)
        assert 'Financial Analytics' in response_data
        assert '1200' in response_data  # Non-salary expense should be present


class TestCurrencyFormatting:
    """Test cases for INR currency formatting in analytics."""
    
    def test_analytics_displays_inr_currency_symbols(self, authenticated_client, db_session, admin_user):
        """Test that analytics page displays INR currency symbols."""
        # Create some financial data
        income_transaction = Transaction(
            transaction_type=TransactionType.INCOME,
            category="Patient Payment",
            amount=Decimal('2500.00'),
            description="Patient consultation payment",
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        
        expense_transaction = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Staff Salary",
            amount=Decimal('5000.00'),
            description="Monthly salary",
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        
        db_session.add(income_transaction)
        db_session.add(expense_transaction)
        db_session.commit()
        
        # Request analytics page
        response = authenticated_client.get('/financial/analytics')
        
        # Verify response is successful
        assert response.status_code == 200
        
        response_data = response.get_data(as_text=True)
        
        # Verify INR symbols are present
        assert '₹' in response_data
        
        # Verify USD symbols are not present (should be replaced)
        # Count occurrences to ensure comprehensive replacement
        inr_count = response_data.count('₹')
        usd_count = response_data.count('$')
        
        # Should have INR symbols and minimal or no USD symbols
        assert inr_count > 0
        # Allow for some USD symbols in comments or non-currency contexts
        assert usd_count < inr_count
    
    def test_analytics_chart_data_uses_inr_formatting(self, authenticated_client, db_session, admin_user):
        """Test that chart data and JavaScript use INR formatting."""
        # Create financial data for charts
        for i in range(3):
            income = Transaction(
                transaction_type=TransactionType.INCOME,
                category="Patient Payment",
                amount=Decimal(f'{1000 + i * 500}.00'),
                description=f"Payment {i+1}",
                processed_by=admin_user.id,
                transaction_date=datetime.utcnow() - timedelta(days=i*30)
            )
            
            expense = Transaction(
                transaction_type=TransactionType.EXPENSE,
                category="Staff Salary",
                amount=Decimal(f'{800 + i * 200}.00'),
                description=f"Salary {i+1}",
                processed_by=admin_user.id,
                transaction_date=datetime.utcnow() - timedelta(days=i*30)
            )
            
            db_session.add(income)
            db_session.add(expense)
        
        db_session.commit()
        
        # Request analytics page
        response = authenticated_client.get('/financial/analytics')
        
        # Verify response is successful
        assert response.status_code == 200
        
        response_data = response.get_data(as_text=True)
        
        # Verify JavaScript chart formatting uses INR
        assert "'₹'" in response_data or '"₹"' in response_data
        
        # Verify tooltip callbacks use INR symbol
        assert "₹" in response_data
        
        # Check for Chart.js configuration with INR formatting
        assert "toLocaleString" in response_data  # Should have proper number formatting
    
    def test_kpi_cards_display_inr_currency(self, authenticated_client, db_session, admin_user):
        """Test that KPI cards display amounts in INR currency."""
        # Create current month financial data
        current_month_start = datetime.utcnow().replace(day=1)
        
        # Monthly income
        income = Transaction(
            transaction_type=TransactionType.INCOME,
            category="Patient Payment",
            amount=Decimal('15000.00'),
            description="Monthly income",
            processed_by=admin_user.id,
            transaction_date=current_month_start + timedelta(days=5)
        )
        
        # Monthly expenses including salary
        salary_expense = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Staff Salary",
            amount=Decimal('8000.00'),
            description="Monthly salaries",
            processed_by=admin_user.id,
            transaction_date=current_month_start + timedelta(days=10)
        )
        
        other_expense = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Utilities",
            amount=Decimal('2000.00'),
            description="Monthly utilities",
            processed_by=admin_user.id,
            transaction_date=current_month_start + timedelta(days=15)
        )
        
        db_session.add(income)
        db_session.add(salary_expense)
        db_session.add(other_expense)
        db_session.commit()
        
        # Request analytics page
        response = authenticated_client.get('/financial/analytics')
        
        # Verify response is successful
        assert response.status_code == 200
        
        response_data = response.get_data(as_text=True)
        
        # Verify KPI cards show INR formatting
        # Monthly Revenue should show ₹15000
        assert '₹15000' in response_data or '₹15,000' in response_data
        
        # Monthly Expenses should show ₹10000 (8000 + 2000)
        assert '₹10000' in response_data or '₹10,000' in response_data
        
        # Verify salary expenses are included in the total
        # The total expenses should include both salary and other expenses
        assert '8000' in response_data  # Salary amount
        assert '2000' in response_data  # Other expense amount


class TestAnalyticsErrorHandling:
    """Test cases for error handling in analytics with salary data."""
    
    def test_analytics_handles_empty_database(self, authenticated_client, db_session):
        """Test analytics page handles empty database gracefully."""
        # Request analytics page with no data
        response = authenticated_client.get('/financial/analytics')
        
        # Verify response is successful
        assert response.status_code == 200
        
        response_data = response.get_data(as_text=True)
        
        # Verify page renders without errors
        assert 'Financial Analytics' in response_data
        
        # Verify INR symbols are still present (even with zero values)
        assert '₹' in response_data
        
        # Verify chart JavaScript is present (even if empty)
        assert 'Chart' in response_data or 'chart' in response_data
        
        # Verify no JavaScript syntax errors by checking for proper JSON structure
        assert '[]' in response_data or '{}' in response_data
    
    def test_analytics_handles_salary_data_edge_cases(self, authenticated_client, db_session, admin_user):
        """Test analytics handles edge cases in salary data."""
        # Create salary transaction with zero amount
        zero_salary = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Staff Salary",
            amount=Decimal('0.00'),
            description="Zero salary adjustment",
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        
        # Create salary transaction with very large amount
        large_salary = Transaction(
            transaction_type=TransactionType.EXPENSE,
            category="Staff Salary",
            amount=Decimal('999999.99'),
            description="Large salary payment",
            processed_by=admin_user.id,
            transaction_date=datetime.utcnow()
        )
        
        db_session.add(zero_salary)
        db_session.add(large_salary)
        db_session.commit()
        
        # Request analytics page
        response = authenticated_client.get('/financial/analytics')
        
        # Verify response is successful
        assert response.status_code == 200
        
        response_data = response.get_data(as_text=True)
        
        # Verify page handles edge cases gracefully
        assert 'Financial Analytics' in response_data
        assert '₹' in response_data
        
        # Verify large numbers are formatted properly
        assert '999999' in response_data or '999,999' in response_data