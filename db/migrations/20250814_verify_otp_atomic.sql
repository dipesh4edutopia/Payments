-- Atomic OTP verify + code consumption + profile creation
-- Requires users.id to be UUID (see previous migration)
-- Adjust table/column names if your schema differs.

create or replace function public.verify_otp_and_consume_psy_code(
  p_email text,
  p_otp_code text
) returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  v_now timestamptz := now();
  v_user record;
  v_otp record;
  v_code record;
  v_psy record;
  v_psy_name text;
begin
  -- 1) Validate inputs
  if p_email is null or length(trim(p_email)) = 0 then
    raise exception 'email required' using errcode = '22023';
  end if;
  if p_otp_code is null or length(trim(p_otp_code)) = 0 then
    raise exception 'otp_code required' using errcode = '22023';
  end if;

  -- 2) Fetch OTP (unused)
  select * into v_otp
  from otp_codes
  where email = lower(p_email)
    and otp_code = p_otp_code
    and is_used = false
  order by created_at desc
  limit 1;

  if not found then
    return jsonb_build_object('success', false, 'error', 'invalid_or_used_otp');
  end if;

  -- 3) Expiry check
  if v_otp.expires_at <= v_now then
    return jsonb_build_object('success', false, 'error', 'otp_expired');
  end if;

  -- 4) Get user (may be unverified)
  select * into v_user from users where lower(email) = lower(p_email) limit 1;
  if not found then
    -- No user yet: just consume OTP as used and return; client may register later
    update otp_codes set is_used = true where id = v_otp.id;
    return jsonb_build_object('success', true, 'email', p_email, 'verified', false, 'note', 'otp_used_no_user');
  end if;

  -- 5) Mark OTP used and user verified
  update otp_codes set is_used = true where id = v_otp.id;
  update users set is_verified = true, updated_at = v_now where id = v_user.id;

  -- 6) If psychologist, consume pending code and ensure profile
  if v_user.role = 'psychologist' then
    if v_user.pending_psychologist_code is not null then
      select * into v_code
      from psychologist_codes
      where code = v_user.pending_psychologist_code
        and is_used = false
        and is_active = true
        and expires_at > v_now
      limit 1;

      if found then
        v_psy_name := coalesce(v_user.username, split_part(v_user.email, '@', 1));
        update psychologist_codes
        set is_used = true,
            used_at = v_now,
            used_by_user_id = v_user.id,
            psychologist_email = v_user.email,
            psychologist_name = v_psy_name
        where id = v_code.id;

        update users set pending_psychologist_code = null where id = v_user.id;
      end if;
    end if;

    -- ensure psychologists profile exists
    select * into v_psy from psychologists where user_id = v_user.id limit 1;
    if not found then
      insert into psychologists(user_id, name)
      values (v_user.id, coalesce(v_user.username, split_part(v_user.email, '@', 1)));
    end if;
  end if;

  return jsonb_build_object('success', true, 'email', v_user.email, 'verified', true, 'user_id', v_user.id::text);
exception when others then
  return jsonb_build_object('success', false, 'error', sqlstate, 'message', sqlerrm);
end;
$$;

-- Optional: restrict execute to roles or create RLS-safe wrapper. In Supabase, ensure the invoking key/role has EXECUTE.
