#!/bin/bash
# Dev only: creates (or resets the password of) a local test user in the lexworkspace realm.
# Credentials come from .env, so nothing secret lives in git. Idempotent.
set -euo pipefail
cd "$(dirname "$0")/../.."
set -a; source .env; set +a

: "${DEV_USER_EMAIL:?set DEV_USER_EMAIL in .env}"
: "${DEV_USER_PASSWORD:?set DEV_USER_PASSWORD in .env}"

docker compose exec -T \
  -e KC_ADMIN="$KEYCLOAK_ADMIN" -e KC_ADMIN_PW="$KEYCLOAK_ADMIN_PASSWORD" \
  -e DEV_EMAIL="$DEV_USER_EMAIL" -e DEV_PW="$DEV_USER_PASSWORD" \
  keycloak bash -s <<'IN_CONTAINER'
set -euo pipefail
kc=/opt/keycloak/bin/kcadm.sh
$kc config credentials --server http://localhost:8080 --realm master \
  --user "$KC_ADMIN" --password "$KC_ADMIN_PW" >/dev/null
if [ -z "$($kc get users -r lexworkspace -q exact=true -q username="$DEV_EMAIL" --fields id --format csv --noquotes)" ]; then
  $kc create users -r lexworkspace -s username="$DEV_EMAIL" -s email="$DEV_EMAIL" \
    -s firstName=Dev -s lastName=Advocate -s enabled=true -s emailVerified=true >/dev/null
  echo "created $DEV_EMAIL"
else
  echo "exists  $DEV_EMAIL"
fi
$kc set-password -r lexworkspace --username "$DEV_EMAIL" --new-password "$DEV_PW"
echo "password set"
# Brute-force protection temporarily locks users after rapid failed logins; clear that too.
user_id=$($kc get users -r lexworkspace -q exact=true -q username="$DEV_EMAIL" --fields id --format csv --noquotes)
$kc delete "attack-detection/brute-force/users/$user_id" -r lexworkspace
echo "login lockout cleared"
IN_CONTAINER
