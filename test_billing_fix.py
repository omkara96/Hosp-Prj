#!/usr/bin/env python3
"""
Test script to verify billing fixes are working correctly for both CANCELLED and NO_SHOW appointments.
Run this after starting the Flask application.
"""

import requests
import json

def test_billing_fix():
    """Test the billing fix functionality."""
    base_url = "http://localhost:5000"
    
    print("Testing billing fix functionality for CANCELLED and NO_SHOW appointments...")
    
    # Test the fix billing endpoint
    try:
        response = requests.get(f"{base_url}/appointment/debug/fix-billing-now")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Fix billing endpoint working: {data}")
        else:
            print(f"❌ Fix billing endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Error testing fix billing endpoint: {e}")
    
    # Test the billing status endpoint
    try:
        response = requests.get(f"{base_url}/appointment/debug/billing-status")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Billing status endpoint working")
            print(f"   Summary: {data['summary']}")
            
            # Check for appointments with billing issues
            problematic_appointments = []
            for appointment in data['appointments']:
                if appointment['status'] in ['CANCELLED', 'NO_SHOW']:
                    for billing in appointment['billing_records']:
                        if billing['payment_status'] != 'CANCELLED' or billing['outstanding_balance'] > 0:
                            problematic_appointments.append({
                                'appointment_id': appointment['id'],
                                'status': appointment['status'],
                                'billing_status': billing['payment_status'],
                                'outstanding': billing['outstanding_balance']
                            })
            
            if problematic_appointments:
                print(f"⚠️  Found {len(problematic_appointments)} appointments with billing issues:")
                for issue in problematic_appointments:
                    print(f"   - Appointment {issue['appointment_id']} ({issue['status']}): "
                          f"Billing status {issue['billing_status']}, Outstanding ${issue['outstanding']}")
            else:
                print("✅ All CANCELLED and NO_SHOW appointments have correct billing status")
                
        else:
            print(f"❌ Billing status endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Error testing billing status endpoint: {e}")

if __name__ == "__main__":
    test_billing_fix()