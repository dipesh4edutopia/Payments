#!/bin/bash
# Test the psychologist codes endpoint
echo "Testing psychologist codes endpoint..."
curl -X POST http://127.0.0.1:8080/api/admin/psychologist-codes/generate \
  -H "Content-Type: application/json" \
  -d '{"count": 5}' \
  -v
