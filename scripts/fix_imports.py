import os

# List of files to update
files_to_update = [
    'src/routes/user.py',
    'src/routes/psychologist.py',
    'src/routes/payments.py',
    'src/routes/license.py',
    'src/routes/booking.py',
    'src/routes/availability.py'
]

# Fix for each file
for file_path in files_to_update:
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Replace the import
        updated_content = content.replace(
            'from src.authMiddleware import authenticate_jwt_user, role_required',
            'from src.authMiddleware import authenticate_jwt as authenticate_jwt_user, role_required'
        )
        
        # Only write if changes were made
        if content != updated_content:
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(updated_content)
            print(f"✅ Updated imports in {file_path}")
        else:
            print(f"ℹ️  No changes needed for {file_path}")
            
    except Exception as e:
        print(f"❌ Error updating {file_path}: {str(e)}")

print("\nAll files have been processed. Please restart your server.")
