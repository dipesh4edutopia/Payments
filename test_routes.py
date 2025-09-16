import sys
import os
sys.path.insert(0, '.')

try:
    from src.index import app
    print("=== Available Routes ===")
    routes_found = []
    for rule in app.url_map.iter_rules():
        routes_found.append(str(rule.rule))
        print(f"{rule.rule} -> {rule.endpoint}")
    
    # Check for psychologist-codes routes
    psychologist_routes = [r for r in routes_found if 'psychologist-codes' in r]
    print(f"\n=== Psychologist-codes routes ({len(psychologist_routes)}) ===")
    for route in psychologist_routes:
        print(f"  {route}")
    
    # Check for the specific generate endpoint
    generate_route = '/api/admin/psychologist-codes/generate'
    if generate_route in routes_found:
        print(f"\n✓ Found route: {generate_route}")
    else:
        print(f"\n✗ Route NOT found: {generate_route}")
        print("Available admin routes:")
        admin_routes = [r for r in routes_found if r.startswith('/api/admin/')]
        for route in admin_routes:
            print(f"  {route}")
            
except Exception as e:
    print(f"Error: {e}")
