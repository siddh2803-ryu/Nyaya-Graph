-- Initialize roles for NyayaGraph
DO $$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'nyaya') THEN
      CREATE ROLE nyaya WITH LOGIN PASSWORD 'nyaya_pass';
   END IF;
END
$$;

GRANT ALL PRIVILEGES ON DATABASE nyayagraph TO nyaya_admin;
GRANT ALL PRIVILEGES ON DATABASE nyayagraph TO nyaya;
