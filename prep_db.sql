-- DB provisioning, run once by an admin (superuser) before the first app start.
-- Migrations (alembic) create all tables, but cannot enable postgis without superuser.
-- Not needed for local docker compose - the postgis/postgis image does this itself.

-- 1. user and database for the app (skip if you already got them)
CREATE ROLE sensors LOGIN PASSWORD 'change_me';
CREATE DATABASE sensors OWNER sensors;

-- 2. connect to the app database first (psql: \c sensors), then:
CREATE EXTENSION IF NOT EXISTS postgis;
