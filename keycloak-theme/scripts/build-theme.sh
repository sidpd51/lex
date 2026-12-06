#!/bin/bash
# Builds the Keycloak login theme JAR and stages it where docker compose mounts Keycloak providers.
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v mvn >/dev/null 2>&1; then
  export PATH="$PWD/scripts/docker-maven:$PATH"   # no local Maven: use the Docker shim
fi
npm run build
npx keycloakify build
mkdir -p ../infra/keycloak/providers
rm -f ../infra/keycloak/providers/lexworkspace-keycloak-theme*.jar
cp dist_keycloak/lexworkspace-keycloak-theme.jar ../infra/keycloak/providers/
echo "staged infra/keycloak/providers/lexworkspace-keycloak-theme.jar (restart keycloak to load it)"
