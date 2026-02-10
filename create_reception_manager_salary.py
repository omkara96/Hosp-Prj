#!/usr/bin/env python3
"""
Script to create salary records for reception managers.
Run this script to set up initial salary records for reception managers.
"""

import os
import sys
from datetime import datetime

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.user import User, UserRole
from app.models.financial import Salary, SalaryStatus
from app.financial.utils import process_salary_payment

def create_reception_manager_salaries():
    """Create salary records for reception managers who don't have any."""
    app = create_app()
    
    with app.app_context():
        # Find all reception managers
        reception_managers = User.query.filter_by(
            role=UserRole.RECEPTION_MANAGER,
            is_active=True
        ).all()
        
        print(f"Found {len(reception_managers)} reception managers")
        
        for manager in reception_managers:
            # Check if they already have salary records
            existing_salary = Salary.query.filter_by(employee_id=manager.id).first()
            
            if existing_salary:
                print(f"✅ {manager.username} already has salary records")
                continue
            
            # Create initial salary record
            current_month = datetime.now().strftime('%Y-%m')
            base_salary = 4000.00  # Default salary for reception managers
            
            try:
                success, message, salary = process_salary_payment(
                    employee_id=manager.id,
                    base_salary=base_salary,
                    bonus=0,
                    deductions=0,
                    pay_period=current_month,
                    processed_by=1  # Assuming admin user ID is 1
                )
                
                if success:
                    print(f"✅ Created salary record for {manager.username}: ${base_salary}/month")
                else:
                    print(f"❌ Failed to create salary record for {manager.username}: {message}")
                    
            except Exception as e:
                print(f"❌ Error creating salary record for {manager.username}: {str(e)}")
        
        print("\nSalary record creation completed!")
        print("Reception managers can now view their salary information in their profile.")

if __name__ == "__main__":
    create_reception_manager_salaries()