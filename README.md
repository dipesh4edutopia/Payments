# Psychology Booking System - Flask & Supabase

A comprehensive booking system for psychology consultations, migrated from React/Firestore to Flask/Supabase.

## 🚀 Features

- **User Management**: Registration, login, credit management
- **Psychologist Management**: Profile management, specialization filtering
- **Availability Management**: Complex scheduling with breaks, holidays, and rolling availability
- **Booking System**: Create, cancel, reschedule bookings with refund logic
- **Payment Integration**: Razorpay webhook handling
- **Admin Dashboard**: Revenue tracking, transaction management
- **SMS Notifications**: Bhash SMS integration
- **JWT Authentication**: Secure API endpoints

## 📁 Project Structure

```
psychology_booking_system/
├── src/
│   ├── authMiddleware.py          # JWT authentication middleware
│   ├── availabilityController.py  # Availability management
│   ├── BookingController.py       # Booking operations
│   ├── database_config.py         # Supabase configuration
│   ├── dataInitialization.py      # Sample data initialization
│   ├── index.py                   # Main Flask application with routes
│   ├── main.py                    # Application entry point
│   ├── psychologistController.py  # Psychologist management
│   ├── userController.py          # User management
│   └── static/                    # Frontend files (if any)
├── .env.example                   # Environment variables template
├── requirements.txt               # Python dependencies
├── supabase_schema.sql           # Database schema
└── README.md                     # This file
```

## 🗄️ Database Schema

The application uses Supabase (PostgreSQL) with the following main tables:

- **users**: User profiles and credits
- **psychologists**: Psychologist profiles and earnings
- **availability**: Time slot availability
- **bookings**: Booking records with status tracking
- **holidays**: Holiday calendar
- **psychologist_breaks**: Break schedules
- **admin_transactions**: Revenue tracking
- **user_refunds**: Refund management
- **razorpay_payments**: Payment records

## 🛠️ Setup Instructions

### 1. Environment Setup

```bash
# Clone or extract the project
cd psychology_booking_system

# Activate virtual environment
source venv/bin/activate

# Install dependencies (already done)
pip install -r requirements.txt
```

### 2. Environment Variables

Create a `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Update the `.env` file with your credentials:

```env
# Supabase Configuration
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_anon_key_here

# JWT Configuration
JWT_SECRET_KEY=your_jwt_secret_key_here

# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
```

### 3. Database Setup

1. Create a new Supabase project
2. Run the SQL schema from `supabase_schema.sql` in your Supabase SQL editor
3. Update the `.env` file with your Supabase credentials

### 4. Initialize Sample Data (Optional)

```bash
# Run data initialization
python src/dataInitialization.py
```

### 5. Run the Application

```bash
# Start the Flask development server
python src/main.py
```

The application will be available at `http://localhost:5000`

## 📚 API Documentation

### Authentication

Most endpoints require JWT authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your_jwt_token>
```

### User Endpoints

- `POST /api/users/login` - User login
- `POST /api/users` - Create user
- `GET /api/users/<phone>` - Get user by phone
- `PUT /api/users/<phone>` - Update user
- `DELETE /api/users/<phone>` - Delete user
- `PATCH /api/users/<user_id>/credits` - Update user credits
- `GET /api/users/<phone>/credits` - Check user credits

### Psychologist Endpoints

- `POST /api/psychologists` - Create psychologist
- `GET /api/psychologists/<id>` - Get psychologist by ID
- `PUT /api/psychologists/<id>` - Update psychologist
- `DELETE /api/psychologists/<id>` - Delete psychologist
- `GET /api/psychologists/type?type=<type>` - Get psychologists by type
- `GET /api/psychologists/language?language=<lang>` - Get psychologists by language

### Availability Endpoints

- `POST /api/availability` - Create availability slot
- `GET /api/availability/<psychologist_id>` - Get availability by psychologist
- `PATCH /api/availability/<id>` - Update availability status
- `DELETE /api/availability/<id>` - Delete availability slot
- `POST /api/availability/populate-n-days` - Populate availability for all psychologists
- `GET /api/availability/next-7-days` - Get 7-day availability
- `PATCH /api/availability/toggle-day` - Toggle full day availability
- `PATCH /api/availability/toggle-segment` - Toggle segment availability
- `PATCH /api/availability/toggle-slot` - Toggle single slot

### Booking Endpoints

- `POST /api/bookings` - Create booking
- `GET /api/bookings/user/<user_id>` - Get user bookings
- `PATCH /api/bookings/cancel-user/<booking_id>` - Cancel booking (user)
- `PATCH /api/bookings/cancel-psy/<booking_id>` - Cancel booking (psychologist)
- `PATCH /api/bookings/reschedule-user/<booking_id>` - Reschedule booking
- `PATCH /api/bookings/mark-present/<booking_id>` - Mark attendance
- `PATCH /api/bookings/add-psy-comment/<booking_id>` - Add psychologist comment
- `PATCH /api/bookings/add-user-comment/<booking_id>` - Add user comment
- `GET /api/bookings/check-refund-eligibility/<booking_id>` - Check refund eligibility
- `GET /api/bookings/check-reschedule-cost/<booking_id>` - Check reschedule cost
- `GET /api/bookings/process-completed-bookings` - Process completed bookings

### Break Management

- `POST /api/break/add` - Add psychologist break
- `GET /api/break` - Get psychologist breaks
- `DELETE /api/break/delete` - Delete psychologist break

### Webhook

- `POST /api/webhook` - Razorpay payment webhook

## 🔧 Key Features Implemented

### 1. Booking Cancellation Logic
- **48-hour rule**: Refunds available if cancelled 48+ hours before session
- **Admin revenue tracking**: Automatic transaction recording
- **Psychologist earnings**: Automatic deduction for cancellations

### 2. Rescheduling System
- **Free rescheduling**: If done 48+ hours in advance
- **Paid rescheduling**: 20% fee if done within 48 hours
- **Revenue sharing**: 50% to psychologist, 50% to admin

### 3. Availability Management
- **Rolling availability**: Automatic slot creation 30 days in advance
- **Break management**: Psychologist-specific break slots
- **Holiday handling**: Automatic unavailability on holidays
- **Bulk operations**: Toggle full day, segments, or individual slots

### 4. Payment Processing
- **Razorpay integration**: Webhook handling for payment confirmation
- **Credit system**: User credit management
- **Refund tracking**: Automatic refund record creation

### 5. Admin Features
- **Revenue tracking**: All transactions recorded
- **Earnings management**: Psychologist earnings calculation
- **Monthly payments**: Due payment tracking

## 🔒 Security Features

- **JWT Authentication**: Secure API access
- **Role-based access**: User vs Psychologist permissions
- **Input validation**: Data sanitization and validation
- **CORS enabled**: Cross-origin request support

## 📱 SMS Integration

The system includes Bhash SMS integration for notifications:
- Session reminders
- Cancellation notifications
- Attendance confirmations

## 🚀 Deployment

### Local Development
```bash
python src/main.py
```

### Production Deployment
1. Set `FLASK_ENV=production` in `.env`
2. Use a production WSGI server like Gunicorn
3. Configure proper environment variables
4. Set up SSL/HTTPS

## 🔄 Migration Notes

This application has been successfully migrated from:
- **Frontend**: React → Flask (API-only, frontend can be added separately)
- **Database**: Firestore → Supabase (PostgreSQL)
- **Authentication**: Firebase Auth → JWT
- **File Structure**: Maintained original controller structure

### Key Differences from Original:
1. **Database queries**: Firestore queries converted to Supabase/PostgreSQL
2. **Authentication**: JWT-based instead of Firebase Auth
3. **Data types**: PostgreSQL data types instead of Firestore documents
4. **Relationships**: Proper foreign key relationships
5. **Indexing**: PostgreSQL indexes for better performance

## 🐛 Troubleshooting

### Common Issues:

1. **Supabase Connection Error**
   - Check SUPABASE_URL and SUPABASE_KEY in `.env`
   - Verify Supabase project is active

2. **JWT Token Issues**
   - Ensure JWT_SECRET_KEY is set
   - Check token expiration (7 days default)

3. **Database Schema Issues**
   - Run the complete `supabase_schema.sql` script
   - Check table permissions in Supabase

4. **CORS Issues**
   - Flask-CORS is enabled for all origins
   - Check if frontend is making requests to correct URL

## 📞 Support

For issues or questions regarding this migration, please check:
1. Environment variables are correctly set
2. Database schema is properly created
3. All dependencies are installed
4. Supabase project is configured correctly

## 🎯 Future Enhancements

- Add frontend React application
- Implement real-time notifications
- Add advanced analytics dashboard
- Integrate video calling for sessions
- Add multi-language support
- Implement advanced scheduling algorithms

