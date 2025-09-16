import logging
from flask import request
from src.config import get_supabase_client
from src.utils.error_handler import (
    with_error_handling, 
    validate_required_fields, 
    ValidationError, 
    DatabaseError, 
    NotFoundError,
    success_response
)
from src.availabilityController import _resolve_psychologist_id_from_user
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

def _apply_break_to_existing_slots(supabase, psychologist_id, day_of_week, time_slot):
    """Apply a recurring break to all existing availability slots that match the pattern."""
    # Map day names to weekday numbers (Monday=0, Sunday=6)
    day_mapping = {
        'Monday': 0, 'Tuesday': 1, 'Wednesday': 2, 'Thursday': 3,
        'Friday': 4, 'Saturday': 5, 'Sunday': 6
    }
    
    target_weekday = day_mapping.get(day_of_week)
    if target_weekday is None:
        return 0
    
    # Get all availability slots for this psychologist
    all_slots = supabase.table('availability').select('*').eq('psychologist_id', psychologist_id).execute()
    
    slots_to_update = []
    for slot in all_slots.data:
        slot_datetime = datetime.fromisoformat(slot['time_slot'].replace('Z', '+00:00'))
        slot_time = slot_datetime.strftime('%H:%M')
        
        # Check if this slot matches the break pattern (same weekday and time)
        if slot_datetime.weekday() == target_weekday and slot_time == time_slot:
            slots_to_update.append(slot['id'])
    
    # Update all matching slots to "Break" status
    if slots_to_update:
        for slot_id in slots_to_update:
            supabase.table('availability').update({
                'availability_status': 'Break'
            }).eq('id', slot_id).execute()
    
    return len(slots_to_update)

def _reset_break_slots_to_available(supabase, psychologist_id, day_of_week, time_slot):
    """Reset slots that were marked as Break back to Available when a recurring break is deleted."""
    day_mapping = {
        'Monday': 0, 'Tuesday': 1, 'Wednesday': 2, 'Thursday': 3,
        'Friday': 4, 'Saturday': 5, 'Sunday': 6
    }
    
    target_weekday = day_mapping.get(day_of_week)
    if target_weekday is None:
        return 0
    
    # Get all Break slots for this psychologist
    all_slots = supabase.table('availability').select('*').eq('psychologist_id', psychologist_id).eq('availability_status', 'Break').execute()
    
    slots_to_reset = []
    for slot in all_slots.data:
        slot_datetime = datetime.fromisoformat(slot['time_slot'].replace('Z', '+00:00'))
        slot_time = slot_datetime.strftime('%H:%M')
        
        # Check if this slot matches the break pattern that was deleted
        if slot_datetime.weekday() == target_weekday and slot_time == time_slot:
            slots_to_reset.append(slot['id'])
    
    # Reset matching slots to "Available" status
    if slots_to_reset:
        for slot_id in slots_to_reset:
            supabase.table('availability').update({
                'availability_status': 'Available'
            }).eq('id', slot_id).execute()
    
    return len(slots_to_reset)

@with_error_handling
def add_psychologist_break():
    """Add a recurring break for a psychologist."""
    user = getattr(request, 'user', None)
    supabase = get_supabase_client()
    psychologist_id = _resolve_psychologist_id_from_user(supabase, user)

    data = request.get_json()
    validate_required_fields(data, ['day_of_week', 'time_slot'])

    day_of_week = data.get('day_of_week')
    time_slot = data.get('time_slot')

    break_data = {
        'psychologist_id': psychologist_id,
        'day_of_week': day_of_week,
        'time_slot': time_slot
    }

    result = supabase.table('psychologist_breaks').insert(break_data).execute()

    if result.data:
        # Apply the break to all existing availability slots that match this pattern
        slots_updated = _apply_break_to_existing_slots(supabase, psychologist_id, day_of_week, time_slot)
        
        logger.info(f"Break added for psychologist {psychologist_id} on {day_of_week} at {time_slot}, updated {slots_updated} existing slots")
        return success_response(
            {
                "break": result.data[0],
                "slots_updated": slots_updated
            }, 
            f"Break added successfully. Updated {slots_updated} existing availability slots to 'Break' status.", 
            201
        )
    else:
        raise DatabaseError("Failed to add break. It may already exist.")

@with_error_handling
def get_psychologist_breaks():
    """Get all recurring breaks for the authenticated psychologist."""
    user = getattr(request, 'user', None)
    supabase = get_supabase_client()
    psychologist_id = _resolve_psychologist_id_from_user(supabase, user)

    result = supabase.table('psychologist_breaks').select('*').eq('psychologist_id', psychologist_id).execute()

    return success_response(result.data)

@with_error_handling
def delete_psychologist_break(break_id):
    """Delete a specific recurring break."""
    user = getattr(request, 'user', None)
    supabase = get_supabase_client()
    psychologist_id = _resolve_psychologist_id_from_user(supabase, user)

    # Get the break details before deleting
    break_to_delete = supabase.table('psychologist_breaks').select('*').eq('id', break_id).eq('psychologist_id', psychologist_id).execute()

    if not break_to_delete.data:
        raise NotFoundError("Break", break_id)

    break_data = break_to_delete.data[0]
    day_of_week = break_data['day_of_week']
    time_slot = break_data['time_slot']

    # Delete the break
    supabase.table('psychologist_breaks').delete().eq('id', break_id).execute()

    # Reset affected slots back to "Available" 
    slots_reset = _reset_break_slots_to_available(supabase, psychologist_id, day_of_week, time_slot)

    logger.info(f"Break {break_id} deleted for psychologist {psychologist_id}, reset {slots_reset} slots to Available")
    return success_response(
        data={"slots_reset": slots_reset},
        message=f"Break deleted successfully. Reset {slots_reset} slots from 'Break' to 'Available' status."
    )
