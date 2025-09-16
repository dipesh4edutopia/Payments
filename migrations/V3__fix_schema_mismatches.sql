-- Migration to fix critical schema mismatches
-- This addresses the bugs found in the codebase where fields are referenced but don't exist

-- Add missing mobile_number field to users table
-- The code references this field but it doesn't exist in the current schema
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS mobile_number character varying(20);

-- Add missing credits field to users table  
-- The code tries to update user credits but this field doesn't exist
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS credits numeric DEFAULT 0;

-- Create index on mobile_number for performance (used in user lookups)
CREATE INDEX IF NOT EXISTS idx_users_mobile_number ON public.users(mobile_number);

-- Create index on email for performance (used frequently in authentication)
CREATE INDEX IF NOT EXISTS idx_users_email ON public.users(email);

-- Add constraint to ensure mobile_number is unique when provided
ALTER TABLE public.users ADD CONSTRAINT unique_mobile_number UNIQUE (mobile_number);

-- Update existing users to have 0 credits by default
UPDATE public.users SET credits = 0 WHERE credits IS NULL;

-- Add comments for documentation
COMMENT ON COLUMN public.users.mobile_number IS 'User mobile/phone number for SMS and contact purposes';
COMMENT ON COLUMN public.users.credits IS 'User account credits for booking payments and refunds';
