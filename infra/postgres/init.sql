-- Initialize PostgreSQL database for n8n Workflow Builder

-- Create extensions if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Tables will be created by SQLAlchemy/Alembic
-- This file is for any custom initialization

-- Create a simple health check function
CREATE OR REPLACE FUNCTION health_check()
RETURNS text AS $$
BEGIN
    RETURN 'OK';
END;
$$ LANGUAGE plpgsql;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'n8n Workflow Builder database initialized';
END $$;
