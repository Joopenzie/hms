#!/bin/sh
# Create the tables on first start (init-db is idempotent), then run the server.
# SECRET_KEY must come from the environment: the production profile refuses to
# start without it (issue #7).
set -e
flask init-db
exec "$@"
