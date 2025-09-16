-- Function to validate psychologist code
CREATE OR REPLACE FUNCTION is_valid_psychologist_code(p_code TEXT)
RETURNS TABLE (
    is_valid BOOLEAN,
    message TEXT
) AS $$
BEGIN
    -- Check if code exists and is valid
    IF NOT EXISTS (SELECT 1 FROM public.psychologist_codes WHERE code = p_code) THEN
        RETURN QUERY SELECT FALSE, 'Invalid code'::TEXT;
        RETURN;
    END IF;
    
    -- Check if code is already used
    IF EXISTS (SELECT 1 FROM public.psychologist_codes WHERE code = p_code AND is_used = TRUE) THEN
        RETURN QUERY SELECT FALSE, 'Code already used'::TEXT;
        RETURN;
    END IF;
    
    -- Check if code is expired
    IF EXISTS (SELECT 1 FROM public.psychologist_codes WHERE code = p_code AND expires_at <= NOW()) THEN
        RETURN QUERY SELECT FALSE, 'Code expired'::TEXT;
        RETURN;
    END IF;
    
    -- Check if code is active
    IF EXISTS (SELECT 1 FROM public.psychologist_codes WHERE code = p_code AND is_active = FALSE) THEN
        RETURN QUERY SELECT FALSE, 'Code is not active'::TEXT;
        RETURN;
    END IF;
    
    -- Code is valid
    RETURN QUERY SELECT TRUE, 'Valid code'::TEXT;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to generate psychologist codes
CREATE OR REPLACE FUNCTION generate_psychologist_codes(
    p_count INTEGER,
    p_validity_days INTEGER,
    p_created_by UUID
) RETURNS JSONB AS $$
DECLARE
    i INTEGER;
    v_code TEXT;
    v_codes TEXT[] := '{}';
    v_expires_at TIMESTAMPTZ := NOW() + (p_validity_days * INTERVAL '1 day');
    v_chars TEXT := 'ACDEFGHJKLMNPQRSTUVWXYZ23456789';
    v_separators TEXT[] := ARRAY['!','@','#','$','%','^','&','*'];
BEGIN
    -- Validate input
    IF p_count < 1 OR p_count > 1000 THEN
        RETURN jsonb_build_object(
            'success', FALSE,
            'message', 'Count must be between 1 and 1000'
        );
    END IF;
    
    -- Generate codes
    FOR i IN 1..p_count LOOP
        -- Generate a secure code (format: XXXX-XXXX-XXXX)
        LOOP
            -- Generate 3 parts of 4 characters each
            v_code := 
                array_to_string(array(
                    SELECT substr(v_chars, (random() * length(v_chars))::int + 1, 1) 
                    FROM generate_series(1, 4)
                ), '') || 
                v_separators[1 + (random() * (array_length(v_separators, 1) - 1))::int] ||
                array_to_string(array(
                    SELECT substr(v_chars, (random() * length(v_chars))::int + 1, 1) 
                    FROM generate_series(1, 4)
                ), '') ||
                v_separators[1 + (random() * (array_length(v_separators, 1) - 1))::int] ||
                array_to_string(array(
                    SELECT substr(v_chars, (random() * length(v_chars))::int + 1, 1) 
                    FROM generate_series(1, 4)
                ), '');
                
            -- Check if code already exists
            EXIT WHEN NOT EXISTS (
                SELECT 1 FROM public.psychologist_codes WHERE code = v_code
            );
        END LOOP;
        
        -- Insert the code
        INSERT INTO public.psychologist_codes (
            code, 
            created_by, 
            expires_at
        ) VALUES (
            v_code,
            p_created_by,
            v_expires_at
        );
        
        -- Add to the results
        v_codes := array_append(v_codes, v_code);
    END LOOP;
    
    RETURN jsonb_build_object(
        'success', TRUE,
        'message', p_count || ' codes generated successfully',
        'count', p_count,
        'expires_at', v_expires_at,
        'sample_codes', v_codes[1:5]  -- Return first 5 as sample
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
