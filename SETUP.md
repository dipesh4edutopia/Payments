# Psychology Booking System - Setup Guide

## 🚀 Quick Start

### 1. Environment Setup
```bash
# Copy environment template
cp .env.example .env

# Edit .env with your actual values
# Make sure to fill in all required variables
```

### 2. Install Dependencies
```bash
# Install Python dependencies
pip install -r requirements.txt
```

### 3. Database Setup
```bash
# Run database migrations (if using local DB)
# For Supabase, run the SQL files in migrations/ folder in your Supabase SQL editor
```

### 4. Run the Application
```bash
# Development
python src/index.py

# Production
gunicorn -w 4 -b 0.0.0.0:8000 src.index:app
```

## 🔧 Environment Variables

### Required Variables
- `SUPABASE_URL` - Your Supabase project URL
- `SUPABASE_KEY` - Your Supabase anon key
- `SUPABASE_SERVICE_KEY` - Your Supabase service role key
- `JWT_SECRET_KEY` - Secret key for JWT token generation
- `ADMIN_EMAIL` - Admin login email
- `ADMIN_PASSWORD` - Admin login password

### Optional Variables
- `DEBUG` - Enable debug mode (default: False)
- `PAGE_SIZE` - Default pagination size (default: 20)
- `LOG_LEVEL` - Logging level (default: INFO)
- `BHASH_SMS_PASSWORD` - For SMS functionality
- `RAZORPAY_KEY_ID` & `RAZORPAY_KEY_SECRET` - For payment processing

## 🏗️ Project Structure

```
psychology_booking_system/
├── src/
│   ├── config.py                    # Centralized configuration
│   ├── services/                    # Business logic layer
│   │   ├── user_service.py          # User management
│   │   └── booking_service.py       # Booking operations
│   ├── utils/
│   │   └── error_handler.py         # Error handling utilities
│   ├── userController.py            # User API endpoints
│   ├── BookingController.py         # Booking API endpoints
│   ├── psychologistController.py    # Psychologist management
│   ├── availabilityController.py    # Availability management
│   └── index.py                     # Main application entry
├── migrations/                      # Database migrations
├── requirements.txt                 # Python dependencies
├── .env.example                     # Environment template
└── SETUP.md                         # This file
```

## 🔒 Security Notes

1. **Never commit `.env` file** - It contains sensitive credentials
2. **Use strong passwords** - Especially for admin and JWT secrets
3. **Enable HTTPS** - In production environments
4. **Rotate secrets regularly** - Update JWT secrets periodically

## 🐛 Troubleshooting

### Common Issues

1. **Import Errors**
   ```bash
   # Make sure you're in the project root
   export PYTHONPATH="${PYTHONPATH}:$(pwd)"
   ```

2. **Database Connection Issues**
   - Check your Supabase URL and keys
   - Ensure your IP is whitelisted in Supabase
   - Verify the database schema matches migrations

3. **JWT Token Issues**
   - Ensure JWT_SECRET_KEY is set and secure
   - Check JWT_EXPIRATION_HOURS setting

### Validation Script
Run the validation script to check your setup:
```bash
python validate_fixes.py
```

## 📝 Migration Notes

This system has been refactored with:
- ✅ Service layer architecture
- ✅ Centralized configuration management
- ✅ Standardized error handling
- ✅ Fixed database schema mismatches
- ✅ Consolidated requirements management

All improvements are consolidated in the existing `src/` directory structure.
