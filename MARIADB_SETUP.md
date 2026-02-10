# MariaDB Setup Guide

This guide will help you set up MariaDB for the Hospital Management System and connect it with HeidiSQL for easy database management.

## 🚀 Quick Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup MariaDB Databases
```bash
python setup_mariadb.py
```

### 3. Initialize Application Database
```bash
python manage_db.py setup
```

### 4. Start the Application
```bash
python run.py
```

## 🔧 HeidiSQL Connection

After running the setup, connect to your database using HeidiSQL:

**Connection Settings:**
- **Network type**: MariaDB or MySQL (TCP/IP)
- **Hostname / IP**: `localhost`
- **User**: `root`
- **Password**: `root`
- **Port**: `3306`

**Available Databases:**
- `hospital_dev` - Development database
- `hospital_prod` - Production database  
- `hospital_test` - Testing database

## 📊 Database Structure

Once connected, you'll see these tables:

### Core Tables
- **users** - User accounts and authentication
- **doctors** - Doctor profiles and specializations
- **patients** - Patient information and medical history

### Operational Tables
- **appointments** - Appointment scheduling and status
- **medical_records** - Patient medical records and diagnoses
- **medical_documents** - File attachments and documents

### Financial Tables
- **transactions** - Financial transactions (income/expense)
- **salaries** - Staff salary management
- **patient_billing** - Patient billing and payments

## 🎯 Sample Data

The system includes realistic sample data:

### Users
- **Admin**: `admin` / `admin123`
- **Doctors**: `dr_smith`, `dr_johnson`, `dr_williams` / `doctor123`
- **Patients**: `john_doe`, `jane_smith`, `bob_wilson`, `alice_brown` / `patient123`
- **Reception**: `reception_manager` / `reception123`

### Sample Records
- 3 doctors with different specializations
- 4 patients with medical histories
- 5 appointments (scheduled, completed, cancelled)
- Financial transactions and salary records
- Medical records for completed appointments

## 🔍 Exploring Data in HeidiSQL

### View All Users
```sql
SELECT u.username, u.email, u.role, u.is_active, u.created_at
FROM users u
ORDER BY u.role, u.username;
```

### View Appointments with Details
```sql
SELECT 
    a.id,
    pu.username as patient,
    du.username as doctor,
    a.appointment_date,
    a.status,
    a.fee_amount
FROM appointments a
JOIN patients p ON a.patient_id = p.id
JOIN users pu ON p.id = pu.id
JOIN doctors d ON a.doctor_id = d.id
JOIN users du ON d.id = du.id
ORDER BY a.appointment_date DESC;
```

### View Financial Summary
```sql
SELECT 
    transaction_type,
    COUNT(*) as count,
    SUM(amount) as total_amount
FROM transactions
GROUP BY transaction_type;
```

## 🛠️ Database Management Commands

### CLI Commands
```bash
# Database status
flask db-info

# Create backup
python manage_db.py backup

# Run migrations
flask migrate-db

# Reset database (development only)
flask reset-db
```

### Direct SQL Access
```bash
# Connect to development database
mysql -u root -proot hospital_dev

# Show all tables
SHOW TABLES;

# Describe table structure
DESCRIBE users;
```

## 🔧 Troubleshooting

### Connection Issues
1. **MariaDB not running**: Start MariaDB service
2. **Wrong credentials**: Verify username/password in `config.py`
3. **Port conflicts**: Check if port 3306 is available
4. **Database doesn't exist**: Run `python setup_mariadb.py`

### Permission Issues
```sql
-- Grant all privileges to root user
GRANT ALL PRIVILEGES ON *.* TO 'root'@'localhost' WITH GRANT OPTION;
FLUSH PRIVILEGES;
```

### Reset Database
```bash
# Complete reset (WARNING: Deletes all data)
python manage_db.py reset --force

# Reinitialize with sample data
python manage_db.py setup
```

## 📈 Performance Tips

### Indexing
The system automatically creates indexes on:
- User email and username
- Appointment dates
- Transaction dates

### Connection Pooling
MariaDB handles connection pooling automatically. For production, consider:
- Setting `max_connections` in MariaDB config
- Using connection pooling in SQLAlchemy
- Monitoring connection usage

### Backup Strategy
```bash
# Daily backup (add to cron)
mysqldump -u root -proot hospital_prod > backup_$(date +%Y%m%d).sql

# Restore from backup
mysql -u root -proot hospital_prod < backup_20240109.sql
```

## 🎉 You're All Set!

Your Hospital Management System is now running with MariaDB. You can:

1. **Browse data** in HeidiSQL with full GUI access
2. **Run queries** directly in the SQL editor
3. **Monitor performance** with built-in tools
4. **Backup/restore** easily with mysqldump
5. **Scale** as your data grows

Happy coding! 🏥✨