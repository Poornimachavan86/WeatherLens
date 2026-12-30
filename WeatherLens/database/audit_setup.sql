CREATE TABLE IF NOT EXISTS audit_logs (
  id BIGSERIAL PRIMARY KEY, at TIMESTAMPTZ NOT NULL DEFAULT now(),
  actor TEXT NOT NULL, action TEXT NOT NULL);
-- Replace app_role with the PGUSER of your dashboard
GRANT SELECT, INSERT ON audit_logs TO app_role;
GRANT USAGE ON SEQUENCE audit_logs_id_seq TO app_role;
