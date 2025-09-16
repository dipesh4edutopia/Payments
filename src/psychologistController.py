import logging
from flask import request, jsonify
from src.config import get_supabase_client, settings
from src.utils.error_handler import (
    with_error_handling, validate_required_fields, validate_psychologist_exists,
    NotFoundError, ValidationError, DatabaseError, success_response
)

logger = logging.getLogger(__name__)

@with_error_handling
def create_psychologist():
    """Create a new psychologist"""
    supabase = get_supabase_client()
    data = request.get_json()
    
    if not data:
        raise ValidationError("Invalid JSON payload")
    
    validate_required_fields(data, ['name'])
    
    result = supabase.table('psychologists').insert(data).execute()
    
    if result.data:
        logger.info(f"Psychologist created successfully: {result.data[0]['id']}")
        return success_response(result.data[0], "Psychologist created successfully", 201)
    else:
        raise DatabaseError("Failed to create psychologist")

@with_error_handling
def get_psychologist_by_id(psychologist_id):
    """Get psychologist by ID"""
    supabase = get_supabase_client()
    
    if not psychologist_id:
        raise ValidationError("Psychologist ID is required")
    
    psychologist = validate_psychologist_exists(supabase, psychologist_id)
    
    result = supabase.table('psychologists').select('*').eq('id', psychologist_id).execute()
    
    if result.data:
        return success_response(result.data[0])
    else:
        raise NotFoundError("Psychologist", psychologist_id)

@with_error_handling
def update_psychologist(psychologist_id):
    """Update psychologist by ID"""
    supabase = get_supabase_client()
    
    if not psychologist_id:
        raise ValidationError("Psychologist ID is required")
    
    updates = request.get_json()
    if not updates:
        raise ValidationError("Invalid JSON payload")
    
    # Check if psychologist exists
    validate_psychologist_exists(supabase, psychologist_id)
    
    result = supabase.table('psychologists').update(updates).eq('id', psychologist_id).execute()
    
    if result.data:
        logger.info(f"Psychologist {psychologist_id} updated successfully")
        return success_response(result.data[0], "Psychologist updated successfully")
    else:
        raise DatabaseError("Failed to update psychologist")

@with_error_handling
def delete_psychologist(psychologist_id):
    """Delete psychologist by ID"""
    supabase = get_supabase_client()
    
    if not psychologist_id:
        raise ValidationError("Psychologist ID is required")
    
    # Check if psychologist exists
    validate_psychologist_exists(supabase, psychologist_id)
    
    result = supabase.table('psychologists').delete().eq('id', psychologist_id).execute()
    
    logger.info(f"Psychologist {psychologist_id} deleted successfully")
    return success_response(message="Psychologist deleted successfully")

@with_error_handling
def get_psychologists_by_language():
    """Get psychologists by language with pagination"""
    supabase = get_supabase_client()
    
    language = request.args.get('language')
    last_doc_id = request.args.get('lastDocId')
    
    if not language:
        raise ValidationError("Language is required")
    
    # Build query
    query = supabase.table('psychologists').select('*').contains('languages', [language]).limit(settings.page_size)
    
    if last_doc_id:
        # For pagination, we need to implement offset-based pagination since Supabase doesn't have startAfter
        # This is a simplified approach - in production, you might want to use cursor-based pagination
        query = query.gt('id', last_doc_id)
    
    result = query.execute()
    
    last_visible_id = None
    if result.data and len(result.data) > 0:
        last_visible_id = result.data[-1]['id']
    
    logger.info(f"Retrieved {len(result.data)} psychologists for language: {language}")
    
    return success_response(
        data={
            "psychologists": result.data,
            "lastVisibleId": last_visible_id
        },
        message=f"Psychologists retrieved for language: {language}"
    )

@with_error_handling
def get_psychologists_by_type():
    """Get psychologists by type with pagination"""
    supabase = get_supabase_client()
    
    psychologist_type = request.args.get('type')
    last_doc_id = request.args.get('lastDocId')
    
    logger.info(f"Fetching psychologists by type: {psychologist_type}")
    
    if not psychologist_type:
        raise ValidationError("PsychologistType is required")
    
    # Build query
    query = supabase.table('psychologists').select('*').contains('psychologist_type', [psychologist_type]).limit(settings.page_size)
    
    if last_doc_id:
        query = query.gt('id', last_doc_id)
    
    result = query.execute()
    
    # Format results to include id
    formatted_results = []
    for item in result.data:
        formatted_item = {
            "id": item['id'],
            **item
        }
        formatted_results.append(formatted_item)
    
    last_visible_id = None
    if result.data and len(result.data) > 0:
        last_visible_id = result.data[-1]['id']
    
    logger.info(f"Retrieved {len(formatted_results)} psychologists for type: {psychologist_type}")
    
    return success_response(
        data={
            "psychologists": formatted_results,
            "lastVisibleId": last_visible_id
        },
        message=f"Psychologists retrieved for type: {psychologist_type}"
    )

