"""
Run this in Flask shell: flask shell
Then copy and paste this code
"""

from app import db
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import PatientBilling, PaymentStatus
from datetime import datetime

# Find cancelled appointments with billing issues
cancelled_appointments = Appointment.query.filter_by(status=AppointmentStatus.CANCELLED).all()
print(f"Found {len(cancelled_appointments)} cancelled appointments")

total_updated = 0
total_cleared = 0.0

for appointment in cancelled_appointments:
    billing_records = PatientBilling.query.filter_by(appointment_id=appointment.id).all()
    
    for billing in billing_records:
        updated = False
        
        if billing.payment_status != PaymentStatus.CANCELLED:
            print(f"Fixing billing {billing.id}: {billing.payment_status.value} -> CANCELLED")
            billing.payment_status = PaymentStatus.CANCELLED
            updated = True
        
        if billing.outstanding_balance > 0:
            print(f"Clearing balance for billing {billing.id}: ${billing.outstanding_balance} -> $0.00")
            total_cleared += float(billing.outstanding_balance)
            billing.outstanding_balance = 0.00
            updated = True
        
        if updated:
            billing.updated_at = datetime.utcnow()
            total_updated += 1

print(f"\nSummary: {total_updated} records to update, ${total_cleared:.2f} to clear")

# Uncomment the next line to commit the changes
# db.session.commit()

print("Run 'db.session.commit()' to save changes")