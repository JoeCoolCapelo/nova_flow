# NOVATEC FLOW (v2.0)

Plateforme interne de gestion du parcours administratif des stagiaires et de leurs demandes internes (Novatec Consulting — Kariti & Co-Holdings).

## Architecture du dépôt

- `backend/` — Monolithe modulaire Django 5.2 LTS + DRF + Celery + Redis + PostgreSQL (`13` domaines métier sous `backend/apps/`).
- `frontend/` — Application React + TypeScript + Vite + Tailwind CSS v4 + TanStack Query + React Hook Form + Zod.
- `infra/` — Nginx (`default.conf` dev / `prod.conf` TLS), initialisation PostgreSQL, scripts de sauvegarde et restauration chiffrées.
- `docs/` — Cadrage, architecture ERD, design system, wireframes des 13 écrans prioritaires, exploitation et guide utilisateur.

## Démarrage rapide (Développement Docker)

```powershell
Copy-Item .env.example .env
docker-compose up --build -d
docker-compose run --rm backend python manage.py migrate
```

- Application (via Nginx origine unique) : `http://localhost`
- API OpenAPI / Swagger (dev) : `http://localhost/api/v1/docs/`
- Mailpit (emails dev) : `http://127.0.0.1:8025`
- Console MinIO : `http://127.0.0.1:9001`

## Tests & Qualité

```powershell
# Backend : lint, analyse sécurité, tests unitaires, négatifs et E2E
docker-compose run --rm backend ruff check .
docker-compose run --rm backend bandit -r apps config -x "**/tests/*" -ll
docker-compose run --rm backend pytest -v

# Frontend : typecheck, lint, tests Vitest et build
docker-compose run --rm frontend sh -c "npm run typecheck && npm run lint && npm run test && npm run build"
```
