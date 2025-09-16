import sys
import os

# Add the project root to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

# Import the Flask app
from src.index import app

print("=== Available Routes ===")
for rule in app.url_map.iter_rules():
    print(f"{rule.rule} -> {rule.endpoint} [{', '.join(rule.methods)}]")

# Check if psychologist-codes routes exist
psychologist_routes = [rule for rule in app.url_map.iter_rules() if 'psychologist' in str(rule.rule)]
print(f"\n=== Psychologist-related routes ({len(psychologist_routes)}) ===")
for rule in psychologist_routes:
    print(f"{rule.rule} -> {rule.endpoint} [{', '.join(rule.methods)}]")

# Check admin routes
admin_routes = [rule for rule in app.url_map.iter_rules() if 'admin' in str(rule.rule)]
print(f"\n=== Admin routes ({len(admin_routes)}) ===")
for rule in admin_routes:
    print(f"{rule.rule} -> {rule.endpoint} [{', '.join(rule.methods)}]")
