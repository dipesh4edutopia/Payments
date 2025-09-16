from datetime import datetime
from src.database_config import get_supabase_client

# Get Supabase client
supabase = get_supabase_client()

# Sample psychologist data
psychologist_data = [
    {
        "name": "Smita Gosavi",
        "degree": "Master in Psychology (MA Psychology)",
        "additional_qualification": "Post Graduate Certificate Course in Clinical & Counselling [PGCCC - MIMH - Pune]",
        "mobile_number": "9011094376",
        "languages": ["English", "Hindi", "Marathi"],
        "emergency_call_rate": 1000,
        "session_45_minute_rate": 2000,
        "session_20_minute_rate": 800,
        "psychologist_type": ["Rehabilitation Psychologist"],
        "about_section": "Clinical Skills for Assessing the Person with Mental Disorder, Major and Minor Psychiatric Disorder, Childhood and Adolescent Psychological, Behavioural and Academic Problems & Disorders, Community Mental Health, Intellectual Disability, Autism Spectrum Disorders and ADHD, Psychometry and Testing",
        "skills": [
            "Supportive Therapy",
            "Behavior Therapy",
            "Cognitive Behavior Therapy",
            "Grief Therapy",
            "Marital Therapy",
            "Early Intervention and Special Counselling to Family of Divyang Child (ID; ASD)"
        ],
        "banking_name": "Smita Sanjaygiri Gosavi",
        "bank_name": "HDFC Bank",
        "branch_name": "Nigdi",
        "branch_code": "185",
        "account_number": "50100364073330",
        "ifsc_code": "HDFC0000185",
        "total_earnings": 0,
        "due_payment": 0,
        "monthly_earnings": 0
    },
    {
        "name": "Prajakta Gosavi",
        "degree": "MA - Clinical Psychology",
        "additional_qualification": "",
        "mobile_number": "7588389010",
        "languages": ["English", "Hindi", "Marathi"],
        "emergency_call_rate": 1000,
        "session_45_minute_rate": 2000,
        "session_20_minute_rate": 800,
        "psychologist_type": ["Child Counselor", "Depression Specialist"],
        "about_section": "I am a passionate and dedicated mental health professional committed to creating a safe, non-judgmental space for those I work with. With deep empathy and a genuine desire to understand others, I strive to support individuals through their unique challenges with care and integrity. My practice is grounded in continual self-improvement, professional growth, and a strong work ethic. I believe in the power of listening, connection, and evidence-based support to foster healing and resilience. Each day, I am driven to be better—for my clients, for the field of psychology, and for the belief that mental well-being should be accessible to all.",
        "skills": [
            "Clinical Counselling",
            "Occupational / Workplace Psychology",
            "Addiction Counselling",
            "LGBTQI+ Affirmative Therapy",
            "Crisis Intervention",
            "Trauma Therapy"
        ],
        "banking_name": "Prajakta Rajendragiri Gosavi",
        "bank_name": "Yes Bank",
        "branch_name": "Chinchwad",
        "branch_code": "",
        "account_number": "095191900054499",
        "ifsc_code": "YESB0000951",
        "total_earnings": 0,
        "due_payment": 0,
        "monthly_earnings": 0
    },
    {
        "name": "Madhuri Solanke",
        "degree": "M.A. in Clinical Psychology",
        "additional_qualification": "",
        "mobile_number": "",
        "languages": ["English", "Hindi", "Marathi", "Indian Sign Language"],
        "emergency_call_rate": 1000,
        "session_45_minute_rate": 2000,
        "session_20_minute_rate": 800,
        "psychologist_type": ["Child Counselor", "Depression Specialist"],
        "about_section": "A dedicated Clinical Psychologist with 1.5 years of experience specializing in adult mental health, de-addiction, and tobacco cessation. Proficient in delivering individual and group counselling sessions, employing evidence-based approaches such as motivational interviewing and cognitive-behavioral techniques. Demonstrated ability to work collaboratively within multidisciplinary teams to provide comprehensive care. Experienced in developing and implementing treatment plans tailored to individual needs, with a focus on relapse prevention and sustained recovery. Committed to promoting mental well-being and facilitating positive behavioral changes among clients.",
        "skills": [
            "Clinical Psychology",
            "De-addiction Counselling",
            "Tobacco Cessation",
            "Adult Mental Health",
            "Individual and Group Counselling",
            "Motivational Interviewing",
            "Relapse Prevention",
            "Multidisciplinary Collaboration",
            "Patient Education"
        ],
        "banking_name": "Madhuri Bankatrao Solanke",
        "bank_name": "Bank of Maharashtra",
        "branch_name": "ASHTI",
        "branch_code": "492",
        "account_number": "60321203352",
        "ifsc_code": "MAHB0000492",
        "total_earnings": 0,
        "due_payment": 0,
        "monthly_earnings": 0
    }
]

# Holiday data
holidays = [
    # ---- 2025 ----
    {"date": "2025-01-01", "description": "New Year's Day"},
    {"date": "2025-01-14", "description": "Makar Sankranti / Pongal"},
    {"date": "2025-01-26", "description": "Republic Day"},
    {"date": "2025-03-14", "description": "Holi"},
    {"date": "2025-03-30", "description": "Ram Navami"},
    {"date": "2025-04-10", "description": "Good Friday"},
    {"date": "2025-04-14", "description": "Ambedkar Jayanti"},
    {"date": "2025-04-17", "description": "Mahavir Jayanti"},
    {"date": "2025-05-30", "description": "Eid al-Fitr (tentative)"},
    {"date": "2025-08-15", "description": "Independence Day"},
    {"date": "2025-08-17", "description": "Raksha Bandhan"},
    {"date": "2025-08-26", "description": "Janmashtami"},
    {"date": "2025-10-02", "description": "Gandhi Jayanti"},
    {"date": "2025-10-02", "description": "Durga Ashtami"},
    {"date": "2025-10-20", "description": "Dussehra / Vijayadashami"},
    {"date": "2025-10-31", "description": "Diwali"},
    {"date": "2025-11-01", "description": "Govardhan Puja"},
    {"date": "2025-11-03", "description": "Bhai Dooj"},
    {"date": "2025-12-25", "description": "Christmas"},
    
    # ---- 2026 ----
    {"date": "2026-01-01", "description": "New Year's Day"},
    {"date": "2026-01-15", "description": "Makar Sankranti / Pongal"},
    {"date": "2026-01-26", "description": "Republic Day"},
    {"date": "2026-03-03", "description": "Maha Shivaratri"},
    {"date": "2026-03-14", "description": "Holi"},
    {"date": "2026-04-03", "description": "Ram Navami"},
    {"date": "2026-04-10", "description": "Good Friday"},
    {"date": "2026-04-14", "description": "Ambedkar Jayanti"},
    {"date": "2026-04-27", "description": "Mahavir Jayanti"},
    {"date": "2026-06-19", "description": "Eid al-Fitr (tentative)"},
    {"date": "2026-08-15", "description": "Independence Day"},
    {"date": "2026-08-28", "description": "Janmashtami"},
    {"date": "2026-10-02", "description": "Gandhi Jayanti"},
    {"date": "2026-10-20", "description": "Dussehra / Vijayadashami"},
    {"date": "2026-11-08", "description": "Diwali"},
    {"date": "2026-11-09", "description": "Govardhan Puja"},
    {"date": "2026-11-10", "description": "Bhai Dooj"},
    {"date": "2026-12-25", "description": "Christmas"}
]

def init_psychologists():
    """Initialize psychologists in the database"""
    try:
        result = supabase.table('psychologists').insert(psychologist_data).execute()
        
        if result.data:
            print('✅ Psychologists added successfully!')
            return True
        else:
            print('❌ Error adding psychologists')
            return False
            
    except Exception as error:
        print(f'❌ Error adding psychologists: {error}')
        return False

def add_user():
    """Add a sample user"""
    try:
        user_data = {
            "name": "Dipesh",
            "phone_number": "9000000000",
            "credits": 0,
        }
        
        result = supabase.table('users').insert(user_data).execute()
        
        if result.data:
            print('✅ User added successfully!')
            return True
        else:
            print('❌ Error adding user')
            return False
            
    except Exception as error:
        print(f'❌ Error adding user: {error}')
        return False

def init_bookings():
    """Initialize sample bookings"""
    try:
        # First get a user and psychologist ID
        user_result = supabase.table('users').select('id').limit(1).execute()
        psychologist_result = supabase.table('psychologists').select('id').limit(1).execute()
        
        if not user_result.data or not psychologist_result.data:
            print('❌ Need users and psychologists before creating bookings')
            return False
        
        booking_data = {
            "user_id": user_result.data[0]['id'],
            "psychologist_id": psychologist_result.data[0]['id'],
            "booking_date": "2025-05-01",
            "booking_timeslot": "2025-05-01T10:30:00Z",
            "payment": 2000,
            "status": "Booked",
            "present": False,
            "rating": 5,
            "comments_user": "No Comments",
            "comments_psychologist": "No Comments",
            "cancelled_by_type": "NA",
            "cancelled_by_person_name": "NA",
            "cancelled_timestamp": "2000-01-01T10:30:00Z",
            "rescheduled_by_type": "NA",
            "rescheduled_by_person_name": "NA",
            "rescheduled_timestamp": "2000-01-01T10:30:00Z"
        }
        
        result = supabase.table('bookings').insert(booking_data).execute()
        
        if result.data:
            print('✅ Booking added successfully!')
            return True
        else:
            print('❌ Error adding booking')
            return False
            
    except Exception as error:
        print(f'❌ Error adding booking: {error}')
        return False

def add_admin_transaction():
    """Add sample admin transaction"""
    try:
        # Get a booking ID first
        booking_result = supabase.table('bookings').select('id').limit(1).execute()
        
        if not booking_result.data:
            print('❌ Need bookings before creating admin transactions')
            return False
        
        transaction_data = {
            "booking_id": booking_result.data[0]['id'],
            "booking_amount": 2000,
            "earned_amount": 400,
            "function_text": 'ProcessComplete',
            "created_at": datetime.now().isoformat()
        }
        
        result = supabase.table('admin_transactions').insert(transaction_data).execute()
        
        if result.data:
            print("✅ Admin Transaction Added Successfully")
            return True
        else:
            print('❌ Error adding admin transaction')
            return False
            
    except Exception as error:
        print(f'❌ Failed to add admin transaction: {error}')
        return False

def init_holidays():
    """Initialize holidays in the database"""
    try:
        result = supabase.table('holidays').insert(holidays).execute()
        
        if result.data:
            print('✅ Holidays added successfully!')
            return True
        else:
            print('❌ Error adding holidays')
            return False
            
    except Exception as error:
        print(f'❌ Error adding holidays: {error}')
        return False

def initialize_all_data():
    """Initialize all sample data"""
    print("🚀 Starting data initialization...")
    
    # Initialize in order
    if init_holidays():
        print("✅ Holidays initialized")
    
    if init_psychologists():
        print("✅ Psychologists initialized")
    
    if add_user():
        print("✅ Users initialized")
    
    if init_bookings():
        print("✅ Bookings initialized")
    
    if add_admin_transaction():
        print("✅ Admin transactions initialized")
    
    print("🎉 Data initialization complete!")

if __name__ == "__main__":
    initialize_all_data()

