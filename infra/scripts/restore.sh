#!/usr/bin/env sh
set -eu

# Procédure de restauration chiffrée PostgreSQL (RTO 4h)
# Usage : BACKUP_ENCRYPTION_KEY=... ./infra/scripts/restore.sh ./backups/novatec_flow_xxx.dump.enc

ENC_FILE="${1:-}"

if [ -z "${ENC_FILE}" ] || [ ! -f "${ENC_FILE}" ]; then
  echo "Usage : $0 <chemin_fichier_dump.enc>" >&2
  exit 1
fi

if [ -z "${BACKUP_ENCRYPTION_KEY:-}" ]; then
  echo "ERREUR : BACKUP_ENCRYPTION_KEY doit être défini." >&2
  exit 1
fi

if [ -f "${ENC_FILE}.sha256" ]; then
  sha256sum -c "${ENC_FILE}.sha256"
fi

openssl enc -d -aes-256-cbc -pbkdf2 -pass env:BACKUP_ENCRYPTION_KEY -in "${ENC_FILE}" \
  | docker-compose exec -T db pg_restore -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" --clean --if-exists --no-owner

echo "Restauration terminée depuis : ${ENC_FILE}"
