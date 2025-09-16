-- Migration V4: Improve payment schema consistency and add proper indexing
-- This migration addresses critical issues found in the payment flow analysis

-- 1. Add missing indexes for better performance on payment-related queries
CREATE INDEX IF NOT EXISTS idx_users_plan_expiry ON users(plan_type, expiry_date) WHERE plan_type IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_users_purchase_token ON users(purchase_token) WHERE purchase_token IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_users_product_id ON users(product_id) WHERE product_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_license_codes_user_email_used ON license_codes(user_email, used) WHERE used = true;
CREATE INDEX IF NOT EXISTS idx_license_codes_valid_till ON license_codes(valid_till) WHERE used = true;

-- 2. Add constraints to ensure data consistency
-- Ensure expiry_date is always in the future when plan_type is set
ALTER TABLE users ADD CONSTRAINT check_expiry_date_future 
    CHECK (plan_type IS NULL OR expiry_date IS NULL OR expiry_date > NOW());

-- Ensure Google Play purchases have both purchase_token and product_id
ALTER TABLE users ADD CONSTRAINT check_google_play_consistency 
    CHECK (
        (purchase_token IS NULL AND product_id IS NULL) OR 
        (purchase_token IS NOT NULL AND product_id IS NOT NULL)
    );

-- 3. Add updated_at column to license_codes table if it doesn't exist
ALTER TABLE license_codes ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();

-- 4. Create a trigger to automatically update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply trigger to license_codes table
DROP TRIGGER IF EXISTS update_license_codes_updated_at ON license_codes;
CREATE TRIGGER update_license_codes_updated_at 
    BEFORE UPDATE ON license_codes 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Apply trigger to users table for payment-related updates
DROP TRIGGER IF EXISTS update_users_updated_at ON users;
CREATE TRIGGER update_users_updated_at 
    BEFORE UPDATE ON users 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 5. Add a view for unified premium status checking
CREATE OR REPLACE VIEW user_premium_status AS
SELECT 
    u.id as user_id,
    u.email,
    u.plan_type as google_play_plan,
    u.expiry_date as google_play_expiry,
    u.purchase_token,
    u.product_id,
    lc.license_type as license_plan,
    lc.valid_till as license_expiry,
    lc.license_code,
    lc.redeemed_time,
    CASE 
        -- Admin users
        WHEN u.id = 0 THEN 'admin'
        -- Active Google Play subscription (has purchase indicators and not expired)
        WHEN u.plan_type IS NOT NULL 
             AND u.expiry_date IS NOT NULL 
             AND (u.purchase_token IS NOT NULL OR u.product_id IS NOT NULL)
             AND u.expiry_date > NOW() THEN 'google_play'
        -- Active license code (used and not expired)
        WHEN lc.used = true 
             AND lc.valid_till IS NOT NULL 
             AND lc.valid_till > NOW() THEN 'license'
        ELSE 'none'
    END as premium_source,
    CASE 
        WHEN u.id = 0 THEN true
        WHEN u.plan_type IS NOT NULL 
             AND u.expiry_date IS NOT NULL 
             AND (u.purchase_token IS NOT NULL OR u.product_id IS NOT NULL)
             AND u.expiry_date > NOW() THEN true
        WHEN lc.used = true 
             AND lc.valid_till IS NOT NULL 
             AND lc.valid_till > NOW() THEN true
        ELSE false
    END as is_premium,
    CASE 
        WHEN u.id = 0 THEN null
        WHEN u.plan_type IS NOT NULL 
             AND u.expiry_date IS NOT NULL 
             AND (u.purchase_token IS NOT NULL OR u.product_id IS NOT NULL)
             AND u.expiry_date > NOW() THEN u.expiry_date
        WHEN lc.used = true 
             AND lc.valid_till IS NOT NULL 
             AND lc.valid_till > NOW() THEN lc.valid_till
        ELSE null
    END as effective_expiry,
    CASE 
        WHEN u.id = 0 THEN 'admin'
        WHEN u.plan_type IS NOT NULL 
             AND u.expiry_date IS NOT NULL 
             AND (u.purchase_token IS NOT NULL OR u.product_id IS NOT NULL)
             AND u.expiry_date > NOW() THEN u.plan_type
        WHEN lc.used = true 
             AND lc.valid_till IS NOT NULL 
             AND lc.valid_till > NOW() THEN lc.license_type
        ELSE null
    END as effective_plan_type
FROM users u
LEFT JOIN license_codes lc ON u.email = lc.user_email AND lc.used = true
ORDER BY u.id;

-- 6. Add comments for documentation
COMMENT ON VIEW user_premium_status IS 'Unified view for checking user premium status from both Google Play and license sources';
COMMENT ON INDEX idx_users_plan_expiry IS 'Index for efficient Google Play premium status queries';
COMMENT ON INDEX idx_license_codes_user_email_used IS 'Index for efficient license code premium status queries';

-- 7. Create a function to clean up conflicting premium statuses
CREATE OR REPLACE FUNCTION resolve_premium_conflicts(target_user_id INTEGER)
RETURNS TABLE(
    action_taken TEXT,
    old_source TEXT,
    new_source TEXT,
    expiry_date TIMESTAMP WITH TIME ZONE
) AS $$
DECLARE
    user_record RECORD;
    license_record RECORD;
    google_play_active BOOLEAN := false;
    license_active BOOLEAN := false;
    google_play_expiry TIMESTAMP WITH TIME ZONE;
    license_expiry TIMESTAMP WITH TIME ZONE;
BEGIN
    -- Get user data
    SELECT * INTO user_record FROM users WHERE id = target_user_id;
    
    IF NOT FOUND THEN
        RETURN QUERY SELECT 'error'::TEXT, 'none'::TEXT, 'none'::TEXT, NULL::TIMESTAMP WITH TIME ZONE;
        RETURN;
    END IF;
    
    -- Check Google Play status
    IF user_record.plan_type IS NOT NULL 
       AND user_record.expiry_date IS NOT NULL 
       AND (user_record.purchase_token IS NOT NULL OR user_record.product_id IS NOT NULL)
       AND user_record.expiry_date > NOW() THEN
        google_play_active := true;
        google_play_expiry := user_record.expiry_date;
    END IF;
    
    -- Check license status
    SELECT * INTO license_record 
    FROM license_codes 
    WHERE user_email = user_record.email 
      AND used = true 
      AND valid_till > NOW()
    ORDER BY valid_till DESC 
    LIMIT 1;
    
    IF FOUND THEN
        license_active := true;
        license_expiry := license_record.valid_till;
    END IF;
    
    -- Resolve conflicts
    IF google_play_active AND license_active THEN
        IF license_expiry > google_play_expiry THEN
            -- License expires later, clear Google Play data
            UPDATE users SET 
                purchase_token = NULL,
                product_id = NULL,
                plan_type = license_record.license_type,
                expiry_date = license_expiry
            WHERE id = target_user_id;
            
            RETURN QUERY SELECT 'conflict_resolved_favor_license'::TEXT, 'google_play'::TEXT, 'license'::TEXT, license_expiry;
        ELSE
            -- Google Play expires later, clear license data
            UPDATE license_codes SET 
                used = false,
                user_email = NULL,
                redeemed_time = NULL,
                valid_till = NULL
            WHERE user_email = user_record.email AND used = true;
            
            RETURN QUERY SELECT 'conflict_resolved_favor_google_play'::TEXT, 'license'::TEXT, 'google_play'::TEXT, google_play_expiry;
        END IF;
    ELSIF google_play_active THEN
        RETURN QUERY SELECT 'no_conflict_google_play_active'::TEXT, 'google_play'::TEXT, 'google_play'::TEXT, google_play_expiry;
    ELSIF license_active THEN
        RETURN QUERY SELECT 'no_conflict_license_active'::TEXT, 'license'::TEXT, 'license'::TEXT, license_expiry;
    ELSE
        RETURN QUERY SELECT 'no_active_premium'::TEXT, 'none'::TEXT, 'none'::TEXT, NULL::TIMESTAMP WITH TIME ZONE;
    END IF;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION resolve_premium_conflicts IS 'Function to automatically resolve conflicts between Google Play and license premium statuses';