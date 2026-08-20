#!/usr/bin/env bash
# Entrypoint for the streaming replica: clone the primary once, then hand over
# to the stock postgres entrypoint.
set -euo pipefail

PRIMARY_HOST="${PRIMARY_HOST:?PRIMARY_HOST not set}"
PRIMARY_PORT="${PRIMARY_PORT:-5432}"
REPLICATION_USER="${REPLICATION_USER:?REPLICATION_USER not set}"
REPLICATION_PASSWORD="${REPLICATION_PASSWORD:?REPLICATION_PASSWORD not set}"
REPLICATION_SLOT="${REPLICATION_SLOT:-replica1}"
PGDATA="${PGDATA:-/var/lib/postgresql/data}"

mkdir -p "$PGDATA"
chown postgres:postgres "$PGDATA"
chmod 0700 "$PGDATA"

if [ -z "$(ls -A "$PGDATA" 2>/dev/null)" ]; then
  echo "Replica: waiting for primary ${PRIMARY_HOST}:${PRIMARY_PORT}..."
  until PGPASSWORD="$REPLICATION_PASSWORD" pg_isready -h "$PRIMARY_HOST" -p "$PRIMARY_PORT" -U "$REPLICATION_USER" >/dev/null 2>&1; do
    sleep 1
  done

  echo "Replica: taking base backup..."
  PGPASSWORD="$REPLICATION_PASSWORD" gosu postgres pg_basebackup \
    --host="$PRIMARY_HOST" \
    --port="$PRIMARY_PORT" \
    --username="$REPLICATION_USER" \
    --pgdata="$PGDATA" \
    --format=plain \
    --wal-method=stream \
    --progress \
    --write-recovery-conf \
    --slot="$REPLICATION_SLOT"

  {
    echo "primary_conninfo = 'host=${PRIMARY_HOST} port=${PRIMARY_PORT} user=${REPLICATION_USER} password=${REPLICATION_PASSWORD} target_session_attrs=any'"
    echo "primary_slot_name = '${REPLICATION_SLOT}'"
    echo "hot_standby = on"
  } >> "$PGDATA/postgresql.auto.conf"

  chown -R postgres:postgres "$PGDATA"
fi

exec docker-entrypoint.sh postgres
