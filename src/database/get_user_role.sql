-- Function to get the role of the current user from their metadata
CREATE OR REPLACE FUNCTION get_my_claim(claim TEXT) RETURNS JSONB AS $$
    SELECT coalesce(current_setting('request.jwt.claims', true)::jsonb->claim, nullif(current_setting('request.jwt.claims', true)::jsonb->'user_metadata'->claim, 'null')::jsonb);
$$ LANGUAGE SQL STABLE;

-- Function to check if the current user is an admin
CREATE OR REPLACE FUNCTION is_admin() RETURNS BOOLEAN AS $$
    SELECT get_my_claim('role')::text = '"admin"';
$$ LANGUAGE SQL STABLE;
