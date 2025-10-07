import jwt
from datetime import datetime, timedelta
from flask import request, jsonify
from src.config import get_supabase_client, settings
from src.utils.error_handler import with_error_handling, ValidationError, success_response, NotFoundError, DatabaseError
import logging

logger = logging.getLogger(__name__)

def _resolve_psychologist_id_from_user(supabase, user):
    """Resolve psychologist UUID linked to the authenticated user.
    Falls back to asking the user to create/select a psychologist profile.
    """
    if not user:
        raise ValidationError("Authentication required")
    # user id can be stored under multiple keys by middleware
    user_id = user.get('id') or user.get('user_id') or user.get('userId')
    if not user_id:
        raise ValidationError("Authenticated user id missing in token")

    # Attempt to find a psychologist profile linked to this user
    try:
        res = supabase.table('psychologists').select('id').eq('user_id', str(user_id)).limit(1).execute()
    except Exception as e:
        # Surface a friendly message if schema/linkage not present
        raise ValidationError("Unable to resolve psychologist profile for this account. Please ensure your psychologist profile is created and linked to your user.")

    if res.data:
        return res.data[0]['id']
    else:
        raise ValidationError("No psychologist profile linked to this account. Please create your psychologist profile first.")

@with_error_handling
def create_availability():
    """
    Create availability slot
    
    Request body should contain:
    - time_slot: ISO 8601 timestamp with timezone (e.g., '2025-08-15T10:00:00+05:30')
    - availability_status: One of 'Available', 'Unavailable', 'Break'
    """
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    # Validate required fields
    required_fields = ['time_slot', 'availability_status']
    for field in required_fields:
        if field not in data:
            raise ValidationError(f"{field} is required")
    
    # Validate availability_status
    valid_statuses = ['Available', 'Unavailable', 'Break']
    if data['availability_status'] not in valid_statuses:
        raise ValidationError(f"Invalid status. Must be one of: {', '.join(valid_statuses)}")
    
    try:
        # Parse and validate the timestamp
        time_slot = datetime.fromisoformat(data['time_slot'].replace('Z', '+00:00'))
        data['time_slot'] = time_slot.isoformat()
    except (ValueError, TypeError) as e:
        raise ValidationError("Invalid time_slot format. Use ISO 8601 format (e.g., '2025-08-15T10:00:00+05:30')")
    
    # Add psychologist_id from authenticated user (set by auth middleware)
    user = getattr(request, 'user', None)
    if not user or not user.get('is_authenticated'):
        raise ValidationError("Authentication required")
    if user.get('role') != 'psychologist':
        raise ValidationError("Only psychologists can create availability")

    # Use JWT psychologist_id if present; otherwise resolve from user -> psychologist profile
    supabase = get_supabase_client()
    psychologist_id = user.get('psychologist_id') or _resolve_psychologist_id_from_user(supabase, user)
    data['psychologist_id'] = str(psychologist_id)
    
    # Insert into database
    supabase = get_supabase_client()
    result = supabase.table('availability').insert(data).execute()
    
    if result.data:
        logger.info(f"Availability slot created: {result.data[0]['id']}")
        return success_response(
            data=result.data[0],
            message="Availability slot created successfully",
            status_code=201
        )
    else:
        raise DatabaseError("Failed to create availability slot")

@with_error_handling
def get_availability_by_psychologist(psychologist_id):
    """
    Get availability by psychologist ID
    
    Query Parameters:
    - start_date: Optional ISO date string (YYYY-MM-DD)
    - end_date: Optional ISO date string (YYYY-MM-DD)
    - status: Optional filter by status ('Available', 'Unavailable', 'Break')
    """
    if not psychologist_id:
        raise ValidationError("Psychologist ID is required")
    
    # Get query parameters
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    status = request.args.get('status')
    
    # Build query
    supabase = get_supabase_client()
    query = supabase.table('availability') \
        .select('*') \
        .eq('psychologist_id', psychologist_id) \
        .order('time_slot')
    
    # Add date range filter if provided
    if start_date:
        try:
            start_dt = datetime.fromisoformat(f"{start_date}T00:00:00+00:00")
            query = query.gte('time_slot', start_dt.isoformat())
        except ValueError:
            raise ValidationError("Invalid start_date format. Use YYYY-MM-DD")
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(f"{end_date}T23:59:59+00:00")
            query = query.lte('time_slot', end_dt.isoformat())
        except ValueError:
            raise ValidationError("Invalid end_date format. Use YYYY-MM-DD")
    
    # Add status filter if provided
    if status:
        if status not in ['Available', 'Unavailable', 'Break']:
            raise ValidationError("Invalid status. Must be one of: Available, Unavailable, Break")
        query = query.eq('availability_status', status)
    
    # Execute query
    result = query.execute()
    
    logger.info(f"Retrieved {len(result.data)} availability slots for psychologist {psychologist_id}")
    return success_response(
        data={
            'psychologist_id': psychologist_id,
            'count': len(result.data),
            'availability_slots': result.data
        },
        message="Availability retrieved successfully"
    )

@with_error_handling
def update_availability_status(availability_id):
    """
    Update availability status
    
    Request body should contain:
    - availability_status: One of 'Available', 'Unavailable', 'Break'
    """
    if not availability_id:
        raise ValidationError("Availability ID is required")
    
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    # Validate status
    valid_statuses = ['Available', 'Unavailable', 'Break']
    new_status = data.get('availability_status')
    if not new_status:
        raise ValidationError("availability_status is required")
    
    if new_status not in valid_statuses:
        raise ValidationError(f"Invalid status. Must be one of: {', '.join(valid_statuses)}")
    
    # Use authenticated psychologist from middleware
    user = getattr(request, 'user', None)
    if not user or user.get('role') != 'psychologist':
        raise ValidationError("Only authenticated psychologists can update availability")
    supabase = get_supabase_client()
    psychologist_id = user.get('psychologist_id') or _resolve_psychologist_id_from_user(supabase, user)
    
    supabase = get_supabase_client()
    
    # Check if availability slot exists and belongs to the psychologist
    availability_result = supabase.table('availability') \
        .select('*') \
        .eq('id', availability_id) \
        .eq('psychologist_id', psychologist_id) \
        .execute()
    
    if not availability_result.data:
        raise NotFoundError("Availability slot not found or not authorized")
    
    # Update status in database
    update_data = {
        'availability_status': new_status,
        'updated_at': datetime.utcnow().isoformat() + 'Z'
    }
    
    result = supabase.table('availability') \
        .update(update_data) \
        .eq('id', availability_id) \
        .execute()
    
    if result.data:
        logger.info(f"Availability status updated: {availability_id} -> {new_status}")
        return success_response(
            data=result.data[0],
            message="Availability status updated successfully"
        )
    else:
        raise DatabaseError("Failed to update availability status")

@with_error_handling
def delete_availability(availability_id):
    """
    Delete an availability slot
    
    Only the psychologist who owns the availability slot can delete it.
    """
    if not availability_id:
        raise ValidationError("Availability ID is required")
    
    # Use authenticated psychologist from middleware
    user = getattr(request, 'user', None)
    if not user or user.get('role') != 'psychologist':
        raise ValidationError("Only authenticated psychologists can delete availability")
    psychologist_id = user.get('psychologist_id') or _resolve_psychologist_id_from_user(get_supabase_client(), user)
    
    supabase = get_supabase_client()
    
    # Check if availability slot exists and belongs to the psychologist
    availability_result = supabase.table('availability') \
        .select('*') \
        .eq('id', availability_id) \
        .eq('psychologist_id', psychologist_id) \
        .execute()
    
    if not availability_result.data:
        raise NotFoundError("Availability slot not found or not authorized")
    
    # Delete the availability slot
    result = supabase.table('availability') \
        .delete() \
        .eq('id', availability_id) \
        .execute()
    
    logger.info(f"Availability slot deleted: {availability_id}")
    return success_response(
        message="Availability slot deleted successfully"
    )


@with_error_handling
def create_availability_slots_for_all_psychologists():
    """Create availability slots for all psychologists for N days"""
    data = request.get_json()
    days = data.get('days', 30) if data else 30  # Default to 30 days
    
    if days <= 0 or days > 365:
        raise ValidationError("Days must be between 1 and 365")
    
    supabase = get_supabase_client()
    
    # Get all psychologists
    psychologists_result = supabase.table('psychologists').select('id').execute()
    if not psychologists_result.data:
        raise NotFoundError("Psychologists", "any")
    
    # Get all holidays for the date range to avoid multiple queries
    current_date = datetime.now().date()
    end_date = current_date + timedelta(days=days)
    holidays_result = supabase.table('holidays').select('date').gte('date', current_date.isoformat()).lte('date', end_date.isoformat()).execute()
    holiday_dates = {holiday['date'] for holiday in holidays_result.data} if holidays_result.data else set()
    
    # Get existing slots to avoid duplicates (batch query)
    existing_slots_result = supabase.table('availability').select('psychologist_id,time_slot').gte('time_slot', current_date.isoformat()).execute()
    existing_slots = {(slot['psychologist_id'], slot['time_slot']) for slot in existing_slots_result.data} if existing_slots_result.data else set()
    
    # Prepare batch insert data
    batch_slots = []
    total_slots_created = 0
    
    for psychologist in psychologists_result.data:
        psychologist_id = psychologist['id']
        
        # Create slots for specified number of days
        for day in range(days):
            target_date = current_date + timedelta(days=day)
            
            # Skip weekends (Saturday=5, Sunday=6)
            if target_date.weekday() >= 5:
                continue
            
            # Skip holidays
            if target_date.isoformat() in holiday_dates:
                continue
            
            # Create slots from 9:00 AM to 6:00 PM (30-minute intervals)
            start_time = datetime.combine(target_date, datetime.min.time().replace(hour=9))
            end_time = datetime.combine(target_date, datetime.min.time().replace(hour=18))
            
            current_time = start_time
            while current_time < end_time:
                slot_key = (psychologist_id, current_time.isoformat())
                
                # Check if slot already exists
                if slot_key not in existing_slots:
                    batch_slots.append({
                        "psychologist_id": psychologist_id,
                        "time_slot": current_time.isoformat(),
                        "availability_status": "Available"
                    })
                    total_slots_created += 1
                
                current_time += timedelta(minutes=30)
    
    # Batch insert in chunks to avoid timeout, using upsert to handle duplicates
    chunk_size = 100
    for i in range(0, len(batch_slots), chunk_size):
        chunk = batch_slots[i:i + chunk_size]
        if chunk:
            try:
                # Use upsert to handle duplicates gracefully
                supabase.table('availability').upsert(chunk, on_conflict='psychologist_id,time_slot').execute()
                logger.info(f"Upserted batch {i//chunk_size + 1}: {len(chunk)} slots")
            except Exception as e:
                logger.error(f"Error upserting batch {i//chunk_size + 1}: {str(e)}")
                # Fallback: try individual inserts with ignore_duplicates
                for slot in chunk:
                    try:
                        supabase.table('availability').insert(slot).execute()
                    except Exception:
                        # Skip duplicates silently
                        pass
    
    logger.info(f"Created {total_slots_created} availability slots for {len(psychologists_result.data)} psychologists over {days} days")
    return success_response(
        data={
            'slots_created': total_slots_created,
            'psychologists_count': len(psychologists_result.data),
            'days': days
        },
        message=f"Created {total_slots_created} availability slots for all psychologists",
        status_code=201
    )

@with_error_handling
def get_availability_for_psychologist():
    """Get availability for a specific psychologist from JWT token"""
    # Determine psychologist_id based on role
    user = getattr(request, 'user', None)
    if not user:
        raise ValidationError("Authentication required")
    role = user.get('role')
    psychologist_id = None
    if role == 'psychologist':
        # Resolve psychologist id if not in token
        supabase = get_supabase_client()
        psychologist_id = user.get('psychologist_id') or _resolve_psychologist_id_from_user(supabase, user)
    else:
        psychologist_id = request.args.get('psychologist_id')
        if not psychologist_id:
            raise ValidationError("psychologist_id query parameter is required for this view")
    
    supabase = get_supabase_client()
    
    # Get start_date from query args or default to today
    start_date_str = request.args.get('start_date')
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        except ValueError:
            raise ValidationError("Invalid start_date format. Use YYYY-MM-DD.")
    else:
        start_date = datetime.now().date()

    end_date = start_date + timedelta(days=7)

    # Get availability for the psychologist for the specified 7-day range
    result = supabase.table('availability').select('*').eq('psychologist_id', psychologist_id).gte('time_slot', start_date.isoformat()).lt('time_slot', end_date.isoformat()).order('time_slot').execute()
    
    logger.info(f"Retrieved {len(result.data)} availability slots for psychologist {psychologist_id}")
    return success_response(
        data={
            'availability_slots': result.data,
            'psychologist_id': psychologist_id,
            'date_range': {'start': start_date.isoformat(), 'end': end_date.isoformat()}
        },
    )


@with_error_handling
def get_psychologist_breaks():
    """Get psychologist breaks"""
    psychologist_id = request.args.get('psychologist_id')
    
    if not psychologist_id:
        raise ValidationError("Psychologist ID is required")
    
    supabase = get_supabase_client()
    result = supabase.table('psychologist_breaks').select('*').eq('psychologist_id', psychologist_id).execute()
    
    logger.info(f"Retrieved {len(result.data)} breaks for psychologist {psychologist_id}")
    return success_response(
        data={'breaks': result.data, 'psychologist_id': psychologist_id},
        message="Psychologist breaks retrieved successfully"
    )

@with_error_handling
def add_psychologist_break():
    """Add psychologist break"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    required_fields = ['psychologist_id', 'start_time', 'end_time', 'break_date']
    for field in required_fields:
        if not data.get(field):
            raise ValidationError(f"{field} is required")
    
    supabase = get_supabase_client()
    result = supabase.table('psychologist_breaks').insert(data).execute()
    
    if result.data:
        logger.info(f"Break added for psychologist {data['psychologist_id']} on {data['break_date']}")
        return success_response(
            data=result.data[0],
            message="Break added successfully",
            status_code=201
        )
    else:
        raise DatabaseError("Failed to add break")

@with_error_handling
def delete_psychologist_break():
    """Delete psychologist break"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    break_id = data.get('break_id')
    if not break_id:
        raise ValidationError("break_id is required")
    
    supabase = get_supabase_client()
    
    # Check if break exists
    break_result = supabase.table('psychologist_breaks').select('*').eq('id', break_id).execute()
    if not break_result.data:
        raise NotFoundError("Break", break_id)
    
    result = supabase.table('psychologist_breaks').delete().eq('id', break_id).execute()
    
    logger.info(f"Break deleted: {break_id}")
    return success_response(
        message="Break deleted successfully"
    )


@with_error_handling
def toggle_availability_slot():
    """Toggle availability of a specific slot"""
    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")
        
    slot_id = data.get('slot_id')
    if not slot_id:
        raise ValidationError("slot_id is required")
        
    # Auth: only the owning psychologist can toggle
    user = getattr(request, 'user', None)
    if not user or user.get('role') != 'psychologist':
        raise ValidationError("Only authenticated psychologists can toggle slots")
    supabase = get_supabase_client()
    psychologist_id = user.get('psychologist_id') or _resolve_psychologist_id_from_user(supabase, user)

    supabase = get_supabase_client()
    
    # Get current slot (owned by this psychologist)
    slot_result = supabase.table('availability').select('*').eq('id', slot_id).eq('psychologist_id', psychologist_id).execute()
    if not slot_result.data:
        raise NotFoundError("Availability slot not found or not authorized", slot_id)
        
    current_status = slot_result.data[0]['availability_status']
    new_status = data.get('status')

    if not new_status:
        raise ValidationError("A new 'status' is required in the request body")

    # Ensure status matches the database check constraint (e.g., 'Available', 'Unavailable')
    new_status = new_status.title()
        
    # Update slot
    result = supabase.table('availability').update({"availability_status": new_status}).eq('id', slot_id).eq('psychologist_id', psychologist_id).execute()
        
    if result.data:
        logger.info(f"Slot {slot_id} toggled from {current_status} to {new_status}")
        return success_response(
            data={
                'slot_id': slot_id,
                'previous_status': current_status,
                'new_status': new_status
            },
            message=f"Slot {slot_id} toggled to {new_status}"
        )
    else:
        raise DatabaseError("Failed to toggle slot")

@with_error_handling
def toggle_availability_segment():
    """Toggle availability for a segment (morning, afternoon, evening)"""
    user = getattr(request, 'user', None)
    supabase = get_supabase_client()
    psychologist_id = _resolve_psychologist_id_from_user(supabase, user)

    data = request.get_json()
    target_date = data.get('date')
    segment = data.get('segment')
    new_status = data.get('status')

    if not all([target_date, segment, new_status]):
        raise ValidationError("'date', 'segment', and 'status' are required.")

    if new_status not in ['Available', 'Unavailable', 'Break']:
        raise ValidationError("Status must be 'Available', 'Unavailable', or 'Break'.")

    segments = {
        "morning": ("09:00:00", "12:00:00"),
        "afternoon": ("12:00:00", "18:00:00"),
        "evening": ("18:00:00", "21:00:00")
    }

    segment_times = segments.get(segment.lower())
    if not segment_times:
        raise ValidationError("Invalid segment. Use 'morning', 'afternoon', or 'evening'.")

    segment_start = f"{target_date}T{segment_times[0]}"
    segment_end = f"{target_date}T{segment_times[1]}"

    result = (
        supabase.table('availability')
        .update({"availability_status": new_status})
        .eq('psychologist_id', psychologist_id)
        .gte('time_slot', segment_start)
        .lt('time_slot', segment_end)
        .execute()
    )

    slots_updated = len(result.data) if result.data else 0
    logger.info(f"Set {segment} for psychologist {psychologist_id} on {target_date} to {new_status}, updating {slots_updated} slots.")
    
    return success_response(
        data={
            'psychologist_id': psychologist_id,
            'date': target_date,
            'segment': segment,
            'new_status': new_status,
            'slots_updated': slots_updated
        },
        message=f"Successfully set {segment} for {target_date} to {new_status}."
    )

@with_error_handling
def toggle_availability_full_day():
    """Sets the availability for an entire day to a specific status."""
    user = getattr(request, 'user', None)
    supabase = get_supabase_client()
    psychologist_id = _resolve_psychologist_id_from_user(supabase, user)

    data = request.get_json()
    if not data:
        raise ValidationError("Invalid JSON payload")

    target_date = data.get('date')
    new_status = data.get('status')

    if not target_date or not new_status:
        raise ValidationError("Both 'date' and 'status' are required.")

    if new_status not in ['Available', 'Unavailable', 'Break']:
        raise ValidationError("Status must be 'Available', 'Unavailable', or 'Break'.")

    # Define the start and end of the target day
    day_start = f"{target_date}T00:00:00"
    day_end = f"{target_date}T23:59:59"

    # Update all slots for the psychologist on that day
    result = (
        supabase.table('availability')
        .update({"availability_status": new_status})
        .eq('psychologist_id', psychologist_id)
        .gte('time_slot', day_start)
        .lte('time_slot', day_end)
        .execute()
    )

    slots_updated = len(result.data)
    logger.info(f"Set availability for psychologist {psychologist_id} on {target_date} to {new_status}, updating {slots_updated} slots.")

    return success_response(
        data={
            'psychologist_id': psychologist_id,
            'date': target_date,
            'new_status': new_status,
            'slots_updated': slots_updated
        },
        message=f"Successfully set availability for {target_date} to {new_status}."
    )

@with_error_handling
def daily_maintain_60_day_rolling_window():
    """
    Daily cron job: Maintain rolling 60-day availability window for all psychologists
    
    Logic:
    - For existing psychologists: Extend slots to maintain 60-day window from today
    - For new psychologists: Create full 60 days of slots
    - Always maintain 60 days from current date
    """
    try:
        supabase = get_supabase_client()
        today = datetime.now().date()
        target_end_date = today + timedelta(days=60)  # Always 60 days from today
        
        logger.info(f"Starting daily 60-day rolling window maintenance for {today} to {target_end_date}")
        
        # Get holidays for the entire period to avoid multiple queries
        holidays_result = supabase.table('holidays')\
            .select('date')\
            .gte('date', today.isoformat())\
            .lte('date', target_end_date.isoformat())\
            .execute()
        
        holiday_dates = {holiday['date'] for holiday in holidays_result.data} if holidays_result.data else set()
        logger.info(f"Found {len(holiday_dates)} holidays in period: {sorted(holiday_dates)}")
        
        # Get all active psychologists
        psychologists_result = supabase.table('psychologists')\
            .select('id, name, created_at')\
            .eq('active', True)\
            .execute()
        
        if not psychologists_result.data:
            logger.warning("No active psychologists found")
            return success_response(
                data={'psychologists_processed': 0, 'total_slots_created': 0},
                message="No active psychologists found"
            )
        
        total_slots_created = 0
        psychologists_processed = []
        
        for psychologist in psychologists_result.data:
            psychologist_id = psychologist['id']
            psychologist_name = psychologist.get('name', 'Unknown')
            
            try:
                # Get existing future slots for this psychologist (from today onwards)
                existing_slots_result = supabase.table('availability')\
                    .select('time_slot')\
                    .eq('psychologist_id', psychologist_id)\
                    .gte('time_slot', today.isoformat())\
                    .order('time_slot')\
                    .execute()
                
                existing_slots = existing_slots_result.data if existing_slots_result.data else []
                
                # Find the last date they have slots
                if existing_slots:
                    # Extract dates from existing slots and find the maximum
                    existing_dates = set()
                    for slot in existing_slots:
                        slot_date = datetime.fromisoformat(slot['time_slot']).date()
                        existing_dates.add(slot_date)
                    
                    last_slot_date = max(existing_dates) if existing_dates else today - timedelta(days=1)
                    logger.info(f"Psychologist {psychologist_name} has slots until {last_slot_date}")
                else:
                    # No existing slots - new psychologist or needs full creation
                    last_slot_date = today - timedelta(days=1)
                    logger.info(f"Psychologist {psychologist_name} has no future slots - will create full 60 days")
                
                # Determine what dates need slots created
                if last_slot_date < target_end_date:
                    # Need to create slots from (last_slot_date + 1) to target_end_date
                    creation_start_date = max(last_slot_date + timedelta(days=1), today)
                    
                    slots_created = create_slots_for_date_range_with_holidays(
                        psychologist_id=psychologist_id,
                        start_date=creation_start_date,
                        end_date=target_end_date,
                        holiday_dates=holiday_dates,
                        existing_slots=existing_slots
                    )
                    
                    total_slots_created += slots_created
                    
                    psychologists_processed.append({
                        'id': psychologist_id,
                        'name': psychologist_name,
                        'slots_created': slots_created,
                        'previous_coverage_until': last_slot_date.isoformat(),
                        'new_coverage_until': target_end_date.isoformat()
                    })
                    
                    logger.info(f"Created {slots_created} slots for {psychologist_name} (from {creation_start_date} to {target_end_date})")
                else:
                    logger.info(f"Psychologist {psychologist_name} already has adequate coverage until {last_slot_date}")
                    
            except Exception as e:
                logger.error(f"Error processing psychologist {psychologist_name} ({psychologist_id}): {str(e)}")
                continue
        
        logger.info(f"Daily rolling window maintenance completed: {total_slots_created} slots created for {len(psychologists_processed)} psychologists")
        
        return success_response(
            data={
                'total_slots_created': total_slots_created,
                'psychologists_processed': len(psychologists_processed),
                'total_psychologists': len(psychologists_result.data),
                'holidays_excluded': len(holiday_dates),
                'coverage_period': {
                    'start': today.isoformat(),
                    'end': target_end_date.isoformat(),
                    'days': 60
                },
                'processed_details': psychologists_processed
            },
            message=f"Daily 60-day rolling window maintenance completed: {total_slots_created} slots created",
            status_code=200
        )
        
    except Exception as e:
        logger.error(f"Daily rolling window maintenance failed: {str(e)}")
        raise DatabaseError(f"Daily rolling window maintenance failed: {str(e)}")

def create_slots_for_date_range_with_holidays(psychologist_id, start_date, end_date, holiday_dates, existing_slots=None):
    """
    Create availability slots for a psychologist for a specific date range
    Respects holidays, weekends, and existing slots
    """
    supabase = get_supabase_client()
    
    # Convert existing slots to a set of datetime strings for quick lookup
    existing_slot_times = set()
    if existing_slots:
        for slot in existing_slots:
            existing_slot_times.add(slot['time_slot'])
    
    batch_slots = []
    slots_created = 0
    current_date = start_date
    
    while current_date <= end_date:
        # Skip weekends (Saturday=5, Sunday=6)
        if current_date.weekday() >= 5:
            current_date += timedelta(days=1)
            continue
        
        # Skip holidays
        if current_date.isoformat() in holiday_dates:
            logger.debug(f"Skipping holiday: {current_date}")
            current_date += timedelta(days=1)
            continue
        
        # Create slots from 9:00 AM to 6:00 PM (30-minute intervals)
        start_time = datetime.combine(current_date, datetime.min.time().replace(hour=9))
        end_time = datetime.combine(current_date, datetime.min.time().replace(hour=18))
        
        current_time = start_time
        while current_time < end_time:
            slot_timestamp = current_time.isoformat()
            
            # Check if slot already exists
            if slot_timestamp not in existing_slot_times:
                batch_slots.append({
                    "psychologist_id": psychologist_id,
                    "time_slot": slot_timestamp,
                    "availability_status": "Available"
                })
                slots_created += 1
            
            current_time += timedelta(minutes=30)
        
        current_date += timedelta(days=1)
    
    # Insert slots in batches to avoid timeout
    if batch_slots:
        chunk_size = 100
        for i in range(0, len(batch_slots), chunk_size):
            chunk = batch_slots[i:i + chunk_size]
            try:
                # Use upsert to handle any potential duplicates gracefully
                supabase.table('availability').upsert(chunk, on_conflict='psychologist_id,time_slot').execute()
                logger.debug(f"Inserted batch {i//chunk_size + 1}: {len(chunk)} slots for psychologist {psychologist_id}")
            except Exception as e:
                logger.error(f"Error inserting batch for psychologist {psychologist_id}: {str(e)}")
                # Try individual inserts as fallback
                for slot in chunk:
                    try:
                        supabase.table('availability').insert(slot).execute()
                    except Exception:
                        # Skip duplicates silently
                        pass
    
    return slots_created
