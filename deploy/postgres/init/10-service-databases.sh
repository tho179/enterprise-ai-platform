#!/bin/sh
# Runs once, when the postgres volume is empty (docker-entrypoint-initdb.d).
# Each service gets its own login and database and can reach no other (ADR 0015).
# An existing volume gets them from scripts/split-database.ps1 (from the monolith)
# and scripts/add-work-database.ps1 (work_db).
set -eu

for service in identity document assistant workplace work; do
    var="$(echo "$service" | tr '[:lower:]' '[:upper:]')_DB_PASSWORD"
    password="$(printenv "$var" || true)"
    if [ -z "$password" ]; then
        echo "10-service-databases: $var is empty" >&2
        exit 1
    fi
    psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
        -v role="$service" -v password="$password" -v db="${service}_db" <<'SQL'
CREATE ROLE :"role" LOGIN PASSWORD :'password';
CREATE DATABASE :"db" OWNER :"role";
REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
SQL
done
