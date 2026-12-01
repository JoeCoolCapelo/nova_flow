#!/usr/bin/env sh
set -eu

# Sauvegarde quotidienne chiffrée PostgreSQL (RPO 24h)
# Variables requises : POSTGRES_DB, POSTGRES_USER, BACKUP_ENCRYPTION_KEY, BACKUP_DIR (défaut ./backups)

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/novatec_flow_${TIMESTAMP}.dump.enc"

if [ -z "${BACKUP_ENCRYPTION_KEY:-}" ]; then
  echo "ERREUR : BACKUP_ENCRYPTION_KEY doit être défini." >&2
  exit 1
fi

mkdir -p "${BACKUP_DIR}"

docker-compose exec -T db pg_dump -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -Fc \
  | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:BACKUP_ENCRYPTION_KEY -out "${OUT_FILE}"

sha256sum "${OUT_FILE}" > "${OUT_FILE}.sha256"

# Rétention locale 30 jours
find "${BACKUP_DIR}" -name "novatec_flow_*.dump.enc*" -mtime +30 -delete

echo "Sauvegarde chiffrée créée : ${OUT_FILE}"
