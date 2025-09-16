-- Enable RLS on psychologist_codes table if not already enabled
ALTER TABLE public.psychologist_codes ENABLE ROW LEVEL SECURITY;

-- Drop existing policies if they exist
DROP POLICY IF EXISTS "Enable read access for authenticated users" ON public.psychologist_codes;
DROP POLICY IF EXISTS "Enable all access for admins" ON public.psychologist_codes;

-- Create policy to allow all authenticated users to read unused codes
CREATE POLICY "Enable read access for authenticated users" 
ON public.psychologist_codes
FOR SELECT
TO authenticated
USING (is_used = false AND is_active = true AND expires_at > NOW());

-- Create policy to allow admins full access to all operations
CREATE POLICY "Enable all access for admins" 
ON public.psychologist_codes
FOR ALL
TO authenticated
USING (is_admin())
WITH CHECK (is_admin());

-- Grant necessary permissions
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.psychologist_codes TO authenticated;
