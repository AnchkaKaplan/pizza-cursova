#!/bin/sh
set -e

pg_restore --exit-on-error --single-transaction --no-owner --no-privileges \
    --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" /restore/pizza.dump
