-- Run ONCE as the PostgreSQL superuser (e.g. in pgAdmin's Query Tool or):
--   psql -U postgres -f database/create_database.sql
-- Creates the application user and database used in .env.example.
CREATE USER assess WITH PASSWORD 'assess';
CREATE DATABASE ai_assessment OWNER assess;
GRANT ALL PRIVILEGES ON DATABASE ai_assessment TO assess;
