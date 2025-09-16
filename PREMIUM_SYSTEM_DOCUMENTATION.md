# Premium Authentication System Documentation

## Overview

The psychology booking system now has a unified premium authentication system that handles both license codes and Google Play Store purchases. This system resolves conflicts between multiple premium sources and provides consistent premium feature access.

## Key Components

### 1. PremiumService (`src/services/premium_service.py`)

The core service that handles all premium-related operations:

- **`is_user_premium(user_id)`**: Checks premium status from all sources
- **`redeem_license_code(user_id, license_code)`**: Redeems license codes with conflict resolution
- **`validate_premium_access(user_id, required_plan)`**: Validates access to premium features
- **`get_premium_features_for_user(user_id)`**: Returns available features based on plan

### 2. Premium Middleware (`src/middleware/premium_middleware.py`)

Decorators and middleware for protecting routes:

- **`@require_premium(plan_type, feature)`**: Requires premium access for routes
- **`@premium_info()`**: Adds premium context without enforcing access
- **`@check_booking_limits(limit)`**: Enforces booking limits for non-premium users

### 3. Premium Utilities (`src/utils/premium_utils.py`)

Helper functions for premium management:

- **`get_user_premium_summary(user_id)`**: Comprehensive premium status
- **`check_feature_access(user_id, feature)`**: Feature-specific access checking
- **`get_upgrade_recommendations(user_id)`**: Personalized upgrade suggestions

## Premium Sources

### License Codes
- Stored in `license_codes` table
- Linked to users via email address
- Support different license types: `premium`, `ultra`
- Have configurable validity periods

### Google Play Purchases
- Stored in `users` table with `purchase_token` and `product_id`
- Managed through Play Store billing
- Automatic renewal handling

## Conflict Resolution

When users have both license codes and Google Play purchases:

1. **Expiry Date Comparison**: The system chooses the premium source with the later expiry date
2. **Data Cleanup**: When license is redeemed, Google Play data is cleared to avoid confusion
3. **Logging**: All conflicts are logged for monitoring

## API Endpoints

### License Management

```
POST /api/license/create-license        # Create single license (admin)
POST /api/license/create-licenses       # Create multiple licenses (admin)
POST /api/license/redeem                # Redeem license code
GET  /api/license/check-validity        # Check premium status
GET  /api/license/details/<code>        # Get license details (admin)
GET  /api/licenses                      # List all licenses (admin)
```

### Premium Status Response Format

```json
{
  "is_premium": true,
  "plan_type": "premium",
  "source": "license",
  "expiry_date": "2024-12-31T23:59:59Z",
  "days_remaining": 45,
  "conflict_resolved": "google_play_chosen_longer_validity"
}
```

## Premium Features by Plan

### Premium Plan
- Unlimited bookings
- Priority support
- Advanced scheduling
- Session recordings

### Ultra Plan
- All premium features
- AI insights
- Custom reports
- Multi-therapist access

### Admin
- All features available

## Usage Examples

### Protecting Routes with Premium Access

```python
from src.middleware.premium_middleware import require_premium, premium_info

@app.route('/api/advanced-feature')
@authenticate_jwt_user
@require_premium(plan_type='ultra', feature='ai_insights')
def advanced_feature():
    return jsonify({"message": "Ultra feature accessed"})

@app.route('/api/booking')
@authenticate_jwt_user
@premium_info()
def create_booking():
    # Access premium context via request.premium_status
    is_premium = request.premium_status.get('is_premium', False)
    # Implement different logic based on premium status
```

### Checking Premium Status

```python
from src.services.premium_service import PremiumService

premium_service = PremiumService()
status = premium_service.is_user_premium(user_id)

if status['is_premium']:
    print(f"User has {status['plan_type']} until {status['expiry_date']}")
```

### Redeeming License Codes

```python
try:
    result = premium_service.redeem_license_code(user_id, license_code)
    print(f"License redeemed: {result['license_type']} for {result['days_granted']} days")
except ValidationError as e:
    print(f"Invalid license: {e}")
except AuthenticationError as e:
    print(f"Unauthorized: {e}")
```

## Database Schema Considerations

### Users Table Fields
- `plan_type`: Current premium plan ('premium', 'ultra')
- `expiry_date`: When premium access expires
- `purchase_token`: Google Play purchase token
- `product_id`: Google Play product identifier
- `validity_days`: License validity period

### License Codes Table Fields
- `license_code`: Unique license identifier
- `user_email`: Email of assigned user
- `used`: Whether license has been redeemed
- `valid_till`: License expiry date
- `license_type`: Type of license ('premium', 'ultra')
- `validity_days`: License duration in days

## Error Handling

The system provides comprehensive error handling:

- **ValidationError**: Invalid input data
- **AuthenticationError**: Unauthorized access attempts
- **NotFoundError**: Missing users or licenses
- **DatabaseError**: Database operation failures

## Logging and Monitoring

All premium operations are logged with appropriate levels:

- **INFO**: Successful operations, conflict resolutions
- **WARNING**: Deprecated method usage, conflicts detected
- **ERROR**: Failed operations, database errors

## Migration Notes

### From Old System
1. The old `UserService.is_user_premium()` method is deprecated
2. License redemption now uses `PremiumService.redeem_license_code()`
3. Premium status checking unified through `PremiumService.is_user_premium()`

### Database Updates Required
- Ensure `users` table has premium-related fields
- Verify `license_codes` table structure matches schema
- Consider adding indexes on frequently queried fields

## Testing

### Test Scenarios
1. **License Redemption**: Valid/invalid codes, already used codes
2. **Conflict Resolution**: User with both Google Play and license
3. **Premium Access**: Feature access validation
4. **Expiry Handling**: Expired vs active premium status

### Test Data
```python
# Create test license
{
    "license_code": "TEST-PREMIUM-2024",
    "user_email": "test@example.com",
    "license_type": "premium",
    "validity_days": 365
}
```

## Security Considerations

1. **License Code Validation**: Proper format and existence checking
2. **User Authorization**: Email-based license assignment verification
3. **Admin Protection**: License creation restricted to admin users
4. **Rate Limiting**: API endpoints protected against abuse

## Performance Optimizations

1. **Database Queries**: Optimized joins and indexes
2. **Caching**: Consider caching premium status for frequent checks
3. **Batch Operations**: Efficient multiple license creation
4. **Connection Pooling**: Proper database connection management

## Future Enhancements

1. **License Transfers**: Allow transferring licenses between users
2. **Partial Refunds**: Handle partial premium period refunds
3. **Usage Analytics**: Track premium feature usage
4. **Auto-renewal**: Automatic license renewal system
5. **Tiered Pricing**: More granular premium tiers
