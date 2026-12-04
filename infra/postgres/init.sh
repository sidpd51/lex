#!/bin/bash
# Runs once, on first start of an empty Postgres data volume.
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<SQL
-- Keycloak gets its own database and user, fully separate from app data.
CREATE ROLE keycloak LOGIN PASSWORD '${KC_DB_PASSWORD}';
CREATE DATABASE keycloak OWNER keycloak;

-- App database: lex_owner owns objects and runs migrations,
-- lex_app is the least-privileged runtime role (no BYPASSRLS, not a superuser).
CREATE ROLE lex_owner LOGIN PASSWORD '${LEX_OWNER_PASSWORD}';
CREATE ROLE lex_app   LOGIN PASSWORD '${LEX_APP_PASSWORD}' NOSUPERUSER NOBYPASSRLS;
CREATE DATABASE ${LEX_DB_NAME} OWNER lex_owner;
SQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "${LEX_DB_NAME}" <<SQL
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO lex_app;
GRANT ALL ON SCHEMA public TO lex_owner;
-- Tables created later by lex_owner are automatically usable by lex_app.
ALTER DEFAULT PRIVILEGES FOR ROLE lex_owner IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO lex_app;
ALTER DEFAULT PRIVILEGES FOR ROLE lex_owner IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO lex_app;
CREATE EXTENSION IF NOT EXISTS pgcrypto;  -- gen_random_uuid() fallback / crypto helpers
SQL
