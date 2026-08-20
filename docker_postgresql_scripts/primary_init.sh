#!/usr/bin/env bash
# Runs once, from the official postgres entrypoint, while the primary is initialised.
set -euo pipefail

REPLICATION_USER="${REPLICATION_USER:?REPLICATION_USER not set}"
REPLICATION_PASSWORD="${REPLICATION_PASSWORD:?REPLICATION_PASSWORD not set}"
REPLICATION_SLOT="${REPLICATION_SLOT:-replica1}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-SQL
	DO \$\$
	BEGIN
	  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '${REPLICATION_USER}') THEN
	    CREATE ROLE ${REPLICATION_USER} WITH REPLICATION LOGIN PASSWORD '${REPLICATION_PASSWORD}';
	  END IF;
	  IF NOT EXISTS (SELECT 1 FROM pg_replication_slots WHERE slot_name = '${REPLICATION_SLOT}') THEN
	    PERFORM pg_create_physical_replication_slot('${REPLICATION_SLOT}');
	  END IF;
	END
	\$\$;

	CREATE EXTENSION IF NOT EXISTS pg_trgm;
SQL

echo "host replication ${REPLICATION_USER} 0.0.0.0/0 scram-sha-256" >> "$PGDATA/pg_hba.conf"
