#!/bin/bash
# Creates two MySQL users after schema.sql + seed.sql have run:
#   - sqlilabs_app   : SELECT-only, used by all challenge queries
#   - sqlilabs_admin : full privileges on the schema, used only by /api/reset-db
#
# Passwords come from env vars injected by docker-compose:
#   DB_APP_PASSWORD, DB_ADMIN_PASSWORD.
# Runs inside the mysql container during first-time init
# (/docker-entrypoint-initdb.d/03_users.sh).
set -e

: "${DB_APP_PASSWORD:?DB_APP_PASSWORD must be set}"
: "${DB_ADMIN_PASSWORD:?DB_ADMIN_PASSWORD must be set}"

mysql -uroot -p"${MYSQL_ROOT_PASSWORD}" <<-EOSQL
    CREATE USER IF NOT EXISTS 'sqlilabs_app'@'%' IDENTIFIED BY '${DB_APP_PASSWORD}';
    GRANT SELECT ON sqlilabs.* TO 'sqlilabs_app'@'%';

    CREATE USER IF NOT EXISTS 'sqlilabs_admin'@'%' IDENTIFIED BY '${DB_ADMIN_PASSWORD}';
    GRANT ALL PRIVILEGES ON sqlilabs.* TO 'sqlilabs_admin'@'%';

    FLUSH PRIVILEGES;
EOSQL

echo "Created sqlilabs_app (SELECT) and sqlilabs_admin (ALL on sqlilabs.*)"
