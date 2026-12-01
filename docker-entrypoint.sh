#!/usr/bin/env bash
set -e
# ponytail: migrate-on-start races with >1 replica; move to a release command (fly release_command) when scaling out.
python project/manage.py migrate --noinput
exec "$@"
