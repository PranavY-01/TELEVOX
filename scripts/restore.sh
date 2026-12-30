#!/bin/bash
set -euo pipefail
dump=$(make --no-print-directory -s backup)
id=$(docker run --rm -d --network none --tmpfs /var/lib/postgresql/data:rw,size=256m -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17.10-alpine)
trap 'docker stop "$id" >/dev/null' EXIT
for i in {1..30}; do
 if docker exec "$id" pg_isready -h 127.0.0.1 -U postgres >/dev/null; then break; fi
 sleep 1
done
docker exec -i "$id" pg_restore --exit-on-error --no-owner --no-acl -U postgres -d postgres < "$dump"
docker exec "$id" psql -U postgres -Atc 'select count(*) from evidence' | grep -x 12
