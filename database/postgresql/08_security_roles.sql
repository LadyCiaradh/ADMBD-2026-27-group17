-- PostgreSQL roles and privileges (least privilege).
-- Run as tvde_admin after 01_schema.sql and 02_constraints.sql.
-- No passwords here: scripts/security_setup.py runs this file and sets them from .env.

BEGIN;

-- ==========================================
-- 1. Roles
-- ==========================================
-- tvde_owner       owns the objects (no login)
-- tvde_app_rw      application privileges (no login)
-- tvde_support_ro  read-only privileges (no login)
-- tvde_app, tvde_support, tvde_backup: login accounts
-- tvde_admin remains the only superuser.

DO $$
DECLARE
    r RECORD;
BEGIN
    FOR r IN
        SELECT * FROM (VALUES
            ('tvde_owner',      FALSE),
            ('tvde_app_rw',     FALSE),
            ('tvde_support_ro', FALSE),
            ('tvde_app',        TRUE),
            ('tvde_support',    TRUE),
            ('tvde_backup',     TRUE)
        ) AS t(role_name, can_login)
    LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r.role_name) THEN
            EXECUTE format('CREATE ROLE %I', r.role_name);
        END IF;

        -- Only tvde_admin can create databases/roles, replicate or bypass RLS
        EXECUTE format(
            'ALTER ROLE %I %s NOSUPERUSER NOCREATEDB NOCREATEROLE '
            'NOREPLICATION NOBYPASSRLS INHERIT',
            r.role_name,
            CASE WHEN r.can_login THEN 'LOGIN' ELSE 'NOLOGIN' END
        );
    END LOOP;
END
$$;

GRANT tvde_app_rw     TO tvde_app;
GRANT tvde_support_ro TO tvde_support;
-- Read access to everything, for pg_dump
GRANT pg_read_all_data TO tvde_backup;

-- Session limits
ALTER ROLE tvde_app     CONNECTION LIMIT 20;
ALTER ROLE tvde_support CONNECTION LIMIT 5;
ALTER ROLE tvde_backup  CONNECTION LIMIT 2;

ALTER ROLE tvde_app     SET statement_timeout = '30s';
ALTER ROLE tvde_support SET statement_timeout = '60s';
ALTER ROLE tvde_support SET default_transaction_read_only = on;
ALTER ROLE tvde_backup  SET default_transaction_read_only = on;

ALTER ROLE tvde_app     SET search_path = public;
ALTER ROLE tvde_support SET search_path = public;

-- ==========================================
-- 2. Ownership
-- ==========================================
-- Objects belong to a role nobody can log in as.

DO $$
DECLARE
    obj RECORD;
BEGIN
    FOR obj IN
        SELECT c.relname
        FROM pg_class c
        WHERE c.relnamespace = 'public'::regnamespace
          AND c.relkind IN ('r', 'p', 'v', 'm')
    LOOP
        -- Identity sequences move with the table
        EXECUTE format('ALTER TABLE public.%I OWNER TO tvde_owner', obj.relname);
    END LOOP;

    FOR obj IN
        SELECT p.oid::regprocedure AS signature
        FROM pg_proc p
        WHERE p.pronamespace = 'public'::regnamespace
    LOOP
        EXECUTE format('ALTER FUNCTION %s OWNER TO tvde_owner', obj.signature);
    END LOOP;
END
$$;

-- ==========================================
-- 3. Remove default PUBLIC privileges
-- ==========================================

REVOKE ALL ON DATABASE tvde FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;

-- Clean state, so the script can be run again
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM tvde_app_rw, tvde_support_ro;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM tvde_app_rw, tvde_support_ro;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA public FROM tvde_app_rw, tvde_support_ro;

-- ==========================================
-- 4. Database and schema access
-- ==========================================

GRANT CONNECT ON DATABASE tvde TO tvde_app_rw, tvde_support_ro, tvde_backup;
GRANT USAGE ON SCHEMA public TO tvde_owner, tvde_app_rw, tvde_support_ro, tvde_backup;
-- No CREATE on the schema

-- ==========================================
-- 5. Application privileges
-- ==========================================
-- No DELETE/TRUNCATE: records are deactivated, cancelled or refunded instead.

GRANT SELECT, INSERT, UPDATE ON passenger      TO tvde_app_rw;
GRANT SELECT, INSERT, UPDATE ON driver         TO tvde_app_rw;
GRANT SELECT, INSERT, UPDATE ON vehicle        TO tvde_app_rw;
GRANT SELECT, INSERT, UPDATE ON driver_vehicle TO tvde_app_rw;
GRANT SELECT, INSERT, UPDATE ON trip           TO tvde_app_rw;

-- Only the payment state can change
GRANT SELECT, INSERT ON payment TO tvde_app_rw;
GRANT UPDATE (status, provider_reference, paid_at) ON payment TO tvde_app_rw;

-- Ratings cannot be changed
GRANT SELECT, INSERT ON rating TO tvde_app_rw;

-- Only needed if nextval() is called explicitly
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO tvde_app_rw;

GRANT EXECUTE ON FUNCTION assign_trip(BIGINT, BIGINT, BIGINT) TO tvde_app_rw;

-- ==========================================
-- 6. Support privileges
-- ==========================================

GRANT SELECT ON ALL TABLES IN SCHEMA public TO tvde_support_ro;

-- ==========================================
-- 7. Default privileges for new objects
-- ==========================================

ALTER DEFAULT PRIVILEGES FOR ROLE tvde_owner, tvde_admin IN SCHEMA public
    REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;

ALTER DEFAULT PRIVILEGES FOR ROLE tvde_owner, tvde_admin IN SCHEMA public
    GRANT SELECT ON TABLES TO tvde_support_ro;

COMMIT;
