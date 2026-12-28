#!/bin/sh
set -eu

psql \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" \
  --set=ON_ERROR_STOP=1 \
  --set=rag_password="$RAG_DB_PASSWORD" \
  --set=litellm_password="$LITELLM_DB_PASSWORD" <<'SQL'
CREATE ROLE rag_app LOGIN PASSWORD :'rag_password';
CREATE DATABASE rag OWNER rag_app;

CREATE ROLE litellm_app LOGIN PASSWORD :'litellm_password';
CREATE DATABASE litellm OWNER litellm_app;
SQL
