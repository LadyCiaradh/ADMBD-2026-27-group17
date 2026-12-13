-- PostgreSQL diagnostic logging is configured in docker-compose.yml.
-- This script adds an attributable audit trail for data modifications.

BEGIN;

CREATE TABLE IF NOT EXISTS public.audit_records (
    audit_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    database_name TEXT NOT NULL DEFAULT current_database(),
    actor TEXT NOT NULL,
    operation TEXT NOT NULL,
    table_name TEXT NOT NULL,
    record_id TEXT,
    outcome TEXT NOT NULL DEFAULT 'SUCCESS',
    session_id TEXT,
    details TEXT
);

CREATE OR REPLACE FUNCTION public.audit_payment_change()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
BEGIN
    INSERT INTO public.audit_records (
        actor, operation, table_name, record_id, session_id, details
    ) VALUES (
        session_user,
        TG_OP,
        TG_TABLE_NAME,
        COALESCE(NEW.payment_id, OLD.payment_id)::TEXT,
        pg_backend_pid()::TEXT,
        CASE
            WHEN TG_OP = 'INSERT'
                THEN json_build_object('trip_id', NEW.trip_id, 'status', NEW.status)::TEXT
            WHEN TG_OP = 'UPDATE'
                THEN json_build_object(
                    'trip_id', NEW.trip_id,
                    'old_status', OLD.status,
                    'new_status', NEW.status
                )::TEXT
            ELSE json_build_object('trip_id', OLD.trip_id, 'status', OLD.status)::TEXT
        END
    );

    RETURN COALESCE(NEW, OLD);
END;
$$;

DROP TRIGGER IF EXISTS trg_audit_payment ON public.payment;
CREATE TRIGGER trg_audit_payment
AFTER INSERT OR UPDATE OR DELETE ON public.payment
FOR EACH ROW EXECUTE FUNCTION public.audit_payment_change();

ALTER TABLE public.audit_records OWNER TO tvde_owner;
ALTER FUNCTION public.audit_payment_change() OWNER TO tvde_owner;
GRANT USAGE ON SCHEMA public TO tvde_owner;
REVOKE ALL ON public.audit_records FROM PUBLIC;
REVOKE ALL ON public.audit_records FROM tvde_app_rw, tvde_support_ro, tvde_backup;

GRANT SELECT ON public.audit_records TO tvde_support_ro;

COMMIT;
