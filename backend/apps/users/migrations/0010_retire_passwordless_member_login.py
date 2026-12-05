from django.db import migrations

# gym_runtime cannot change users_user identity columns. This function retires
# a passwordless member login after the caller has unlinked that member.
# It keeps the row because platform audit references the actor. A staff
# membership or a remaining member link in any gym leaves the user unchanged.
# The gym loop is required because FORCE RLS hides other gyms from the table
# owner unless app.gym_id is set to that gym.

FORWARD_SQL = r"""
CREATE OR REPLACE FUNCTION app_retire_passwordless_member_login(p_user_id uuid)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
SET row_security = on
AS $fn$
DECLARE
  original_gym text;
  identity_password text;
  identity_platform boolean;
  identity_super boolean;
  identity_mfa boolean;
  gym uuid;
  retired_email text;
  blocked boolean := false;
BEGIN
  original_gym := current_setting('app.gym_id', true);
  IF p_user_id IS NULL THEN
    RETURN false;
  END IF;

  SELECT password, is_platform_admin, is_superuser, mfa_enabled
    INTO identity_password, identity_platform, identity_super, identity_mfa
  FROM public.users_user
  WHERE id = p_user_id
  FOR UPDATE;
  IF NOT FOUND
     OR identity_password IS NULL
     OR left(identity_password, 1) IS DISTINCT FROM '!'
     OR identity_platform IS TRUE
     OR identity_super IS TRUE
     OR identity_mfa IS TRUE
  THEN
    RETURN false;
  END IF;

  FOR gym IN SELECT id FROM public.tenants_gym ORDER BY id LOOP
    PERFORM set_config('app.gym_id', gym::text, true);
    IF EXISTS (
         SELECT 1 FROM public.tenants_gym_membership WHERE user_id = p_user_id
       )
       OR EXISTS (
         SELECT 1 FROM public.members_member WHERE linked_user_id = p_user_id
       )
    THEN
      blocked := true;
      EXIT;
    END IF;
  END LOOP;

  PERFORM set_config('app.gym_id', COALESCE(original_gym, ''), true);
  IF blocked THEN
    RETURN false;
  END IF;

  retired_email := 'retired-' || replace(p_user_id::text, '-', '') || '@member-login.invalid';
  UPDATE public.users_user
  SET email = retired_email,
      normalized_email = retired_email,
      first_name = '',
      last_name = '',
      phone = '',
      is_active = false,
      updated_at = clock_timestamp()
  WHERE id = p_user_id;
  RETURN true;
END;
$fn$;

REVOKE ALL ON FUNCTION app_retire_passwordless_member_login(uuid)
  FROM PUBLIC, gym_runtime, gym_auth_bootstrap;

DO $$
DECLARE
  table_owner name;
BEGIN
  SELECT pg_get_userbyid(c.relowner)
    INTO table_owner
  FROM pg_class c
  JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'public' AND c.relname = 'users_user';
  EXECUTE format(
    'ALTER FUNCTION app_retire_passwordless_member_login(uuid) OWNER TO %I',
    table_owner
  );
END $$;

GRANT EXECUTE ON FUNCTION app_retire_passwordless_member_login(uuid) TO gym_runtime;
"""

REVERSE_SQL = r"""
DROP FUNCTION IF EXISTS app_retire_passwordless_member_login(uuid);
"""


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0009_runtime_password_reset_privilege"),
        ("members", "0028_desk_may_approve_own_payment"),
        ("tenants", "0039_gym_ai_subscription_prices"),
    ]

    operations = [
        migrations.RunSQL(FORWARD_SQL, REVERSE_SQL),
    ]
