from src.index import app

print("\nRegistered Routes:")
print("================")
for rule in app.url_map.iter_rules():
    methods = ','.join(rule.methods)
    print(f"{rule.endpoint}: {rule.rule} [{methods}]")

print("\nMake sure to look for routes starting with 'psychologist_codes.'")
print("If you don't see them, the blueprint might not be properly registered.")
