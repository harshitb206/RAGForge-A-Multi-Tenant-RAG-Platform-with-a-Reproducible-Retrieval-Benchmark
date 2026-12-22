-- Database initialization script for RAGForge
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Ensure database exists with standard UTF-8 encoding
SELECT 'Database ragforge_db initialized successfully' AS status;
