# NOVATEC FLOW — Phase 2 : Architecture Technique Détaillée

Ce document décrit l'architecture logicielle, le modèle de données PostgreSQL (ERD), l'architecture des composants, les contrats API initiaux `/api/v1/`, la stratégie d'authentification et la matrice complète des permissions.

---

## 1. Architecture logicielle — Monolithe modulaire

### 1.1 Structure Backend Django (13 domaines sans dépendance circulaire)

Le backend suit une architecture en **couches strictement orientées (DAG)** : une application de niveau supérieur peut importer un niveau inférieur, **jamais l'inverse**. Les communications transverses montantes passent par des services dédiés ou des tâches Celery.

```text
Niveau 0 (Socle)        : configuration
Niveau 1 (Audit)        : audit (dépend uniquement de django.conf / UUID)
Niveau 2 (Identité)     : departments, identity
Niveau 3 (Stagiaires)   : interns, checklists
Niveau 4 (Services/Req) : services, requests, workflow, attachments
Niveau 5 (Pilotage)     : tasks, notifications, reporting
```

| Module Django | Responsabilité unique | Dépendances autorisées |
| :--- | :--- | :--- |
| `configuration` | Paramètres système (`settings`), jours fériés (`holidays`), utilitaires jours/heures ouvrés | Aucune (socle) |
| `audit` | Journal append-only, calcul chaînage SHA-256, vérification d'intégrité, consultation filtrée | `configuration` |
| `departments` | Référentiel des départements de l'entreprise | `audit` |
| `identity` | `User` (UUID), `Role`, `UserSession`, `OneTimeToken`, Argon2id, MFA TOTP, verrouillage, auth cookies | `configuration`, `audit` |
| `interns` | `InternProfile`, cycle de vie (`À venir`, `En cours`, `Terminé`), prolongations/sorties motivées, lecture seule J+0 / désactivation J+30 | `identity`, `departments`, `configuration`, `audit` |
| `checklists` | `ChecklistTemplate`, `ChecklistItem` (arrivée/sortie), règle bloquante `RG-06`/`RG-07` | `interns`, `audit` |
| `services` | `ServiceTeam` (OM, IT, Maintenance, Achats), contacts, `RequestAssignment` | `identity`, `audit` |
| `requests` | `RequestType` (schéma JSONB versionné), `Request` (numéro `REQ-YYYY-NNNN` atomique), `Comment` immuable, notes internes, règles `RG-30`..`RG-35` | `identity`, `departments`, `interns`, `services`, `configuration`, `audit` |
| `workflow` | Table déclarative `WorkflowTransition`, `RequestStatusHistory`, `TransitionService` avec verrou `select_for_update()` | `requests`, `identity`, `audit` |
| `attachments` | Upload sécurisé, validation *magic bytes*, scan ClamAV, strip EXIF (Pillow), stockage MinIO/S3, URL signée 5 min | `requests`, `identity`, `audit` |
| `tasks` | Tâches de l'Office Manager, suppression logique, génération auto depuis checklists/alertes | `interns`, `requests`, `checklists`, `identity`, `audit` |
| `notifications` | Notifications in-app, `ReminderRule`, `ReminderLog` (idempotence & max 3 relances), envoi SMTP 8h–18h, escalades, clôtures auto | `configuration`, `identity`, `interns`, `requests`, `workflow`, `tasks`, `audit` |
| `reporting` | Requêtes agrégées (`selectors`), KPI, exports Excel (neutralisés anti-formule `=+-@`) et PDF | Lectures en lecture seule sur `interns`, `requests`, `workflow`, `tasks`, `checklists`, `audit` |

**Organisation interne standard de chaque module :**
- `models.py` : schéma et contraintes DB uniquement (pas de logique métier complexe).
- `selectors.py` : requêtes de lecture optimisées (`select_related`, `prefetch_related`, `only`).
- `services.py` : règles métier, transactions `atomic()`, verrous PostgreSQL, appels à `audit`.
- `permissions.py` : classes DRF appliquant RBAC + Ownership + État.
- `serializers.py` : validation de structure + listes blanches strictes par rôle.
- `views.py` : orchestration HTTP mince (délègue aux `selectors` et `services`).
- `tasks.py` : tâches Celery idempotentes avec retry backoff.
- `tests/` : tests unitaires métier, API, permissions négatives, concurrence.

---

### 1.2 Structure Frontend React + TypeScript

```text
src/
├── app/                   # Router, Providers (TanStack Query, Auth), ErrorBoundary, RoleGuard
├── shared/
│   ├── api/               # Client HTTP (fetch/axios) avec CSRF + file d'attente refresh 401
│   ├── ui/                # Design system (Boutons, Inputs, Badges, Modales, Tableaux, États vides)
│   ├── components/        # Layout, Sidebar par rôle, DynamicJsonSchemaForm (RHF + Zod)
│   └── utils/             # Formatage dates, gestion erreurs API, constantes statuts
└── features/
    ├── auth/              # Login, MFA TOTP, Reset password, Activation invitation, Changement MDP obligatoire
    ├── interns/           # Liste, Fiche stagiaire, Checklists arrivée/sortie
    ├── requests/          # Catalogue, Mes demandes, File de traitement OM, Détail & historique
    ├── incidents/         # Formulaire incident bloquant/photo, Transmission service, Confirmation/Réouverture
    ├── tasks/             # Liste et gestion des tâches OM
    ├── notifications/     # Centre de notifications + cloche header
    ├── reporting/         # Tableaux de bord KPI + Exports Excel/PDF
    └── admin/             # Utilisateurs, Rôles, Types & Schémas JSON, Services, Paramètres, Jours fériés, Audit
```

---

## 2. Architecture des composants et infrastructure

```mermaid
flowchart TB
    U["Navigateur (Stagiaire / OM / Admin)"] -->|"HTTPS TLS 1.2+ (HSTS, CSP)"| NGX["Nginx Reverse Proxy\n(Origine unique)"]
    NGX -->|"/"| FE["Frontend React + Vite\n(Assets statiques)"]
    NGX -->|"/api/v1/"| API["Backend Django + DRF\n(Gunicorn Stateless)"]

    API <-->|"SQL / Transactions / Verrous"| PG[("PostgreSQL 16\nJSONB + GIN + Audit Append-Only")]
    API <-->|"Cache / Rate-limit / Sessions"| RD[("Redis 7\nBroker + Cache")]
    API -->|"PutObject / Presigned URL (5 min)"| S3[("MinIO (Dev) / S3 (Prod)\nStockage chiffré privé")]
    API -->|"Scan flux upload"| AV["ClamAV (clamd)"]

    BEAT["Celery Beat\n(Planificateur)"] -->|"Planifie tâches"| RD
    RD -->|"Dépile"| WRK["Celery Workers\n(Emails, Relances, Exports, Fin stage)"]
    WRK <--> PG
    WRK --> S3
    WRK -->|"SMTP (SPF/DKIM/DMARC)\nFenêtre 8h-18h"| SMTP["Serveur SMTP"]
```

---

## 3. Modèle relationnel PostgreSQL (ERD) et normalisation

### 3.1 Diagramme Entité-Relation

```mermaid
erDiagram
    ROLES ||--o{ USERS : "attribue"
    USERS ||--o{ USER_SESSIONS : "ouvre"
    USERS ||--o{ ONE_TIME_TOKENS : "recoit"
    USERS ||--o| INTERN_PROFILES : "correspond a (RG-01)"
    DEPARTMENTS ||--o{ INTERN_PROFILES : "accueille"

    INTERN_PROFILES ||--o{ CHECKLIST_ITEMS : "possede"
    CHECKLIST_TEMPLATES ||--o{ CHECKLIST_ITEMS : "instancie"

    SERVICE_TEAMS ||--o{ REQUEST_TYPES : "traite par defaut"
    REQUEST_TYPES ||--o{ REQUESTS : "type"
    USERS ||--o{ REQUESTS : "soumet (requester)"
    INTERN_PROFILES ||--o{ REQUESTS : "concerne (nullable)"
    DEPARTMENTS ||--o{ REQUESTS : "rattache"

    REQUESTS ||--o{ REQUEST_STATUS_HISTORY : "trace"
    REQUESTS ||--o{ REQUEST_ASSIGNMENTS : "transmet a"
    SERVICE_TEAMS ||--o{ REQUEST_ASSIGNMENTS : "recoit"
    REQUESTS ||--o{ COMMENTS : "contient"
    REQUESTS ||--o{ ATTACHMENTS : "attache"

    USERS ||--o{ TASKS : "assigne (OM)"
    REQUESTS ||--o{ TASKS : "genere"
    INTERN_PROFILES ||--o{ TASKS : "lie"
    CHECKLIST_ITEMS ||--o{ TASKS : "declenche"

    USERS ||--o{ NOTIFICATIONS : "recoit"
    REMINDER_RULES ||--o{ REMINDER_LOGS : "cadence"
    USERS ||--o{ AUDIT_LOGS : "acteur"
```

### 3.2 Justification de normalisation et indexation critique

1. **Identifiants publics UUIDv4 + clés techniques optimisées** :
   - Toutes les tables exposées en API utilisent `id UUID PRIMARY KEY DEFAULT gen_random_uuid()` (anti-énumération / anti-IDOR).
   - Exception assumée : `audit_logs` utilise un `bigserial` interne (pour l'ordre strict de chaînage cryptographique `previous_hash -> row_hash`) + `event_uuid UUID UNIQUE` pour exposition API.
   - `requests.reference_number` (`REQ-2026-0001`) est généré via une **séquence PostgreSQL annuelle atomique** (`RG-10`), jamais réutilisée, et n'est jamais utilisée comme identifiant d'URL API.

2. **Normalisation et intégrité :**
   - `roles` normalisée (3 rôles v1 : `INTERN`, `OFFICE_MANAGER`, `ADMIN`) avec contrainte serveur empêchant de descendre sous 2 admins actifs (`RG-05`).
   - `intern_profiles` séparée de `users` (`OneToOne`) : respecte `RG-01` sans polluer `users` avec les attributs scolaires (`school`, `field_of_study`, `tutor_name`, `start_date`, `planned_end_date`) et prépare l'ajout futur des employés non stagiaires.
   - `request_types` stocke `json_schema` (JSON Schema Draft 2020-12) et `schema_version` ; `requests` conserve `schema_version` + `data JSONB` pour garantir la lisibilité et la validation historique même si l'Admin modifie le schéma d'un type de demande.
   - `comments` sans colonne `updated_at` et sans endpoint `PUT/PATCH/DELETE` (`RG-20` immuabilité) ; booléen `is_internal` filtré côté `selectors.py` selon le rôle.
   - `workflow_transitions` stocke les transitions autorisées de façon déclarative (`scope`, `from_status`, `to_status`, `allowed_role_code`, `requires_comment`, `requires_reason`, `condition_key`).
   - `reminder_logs` (`event_code`, `entity_type`, `entity_id`, `step_number`, `sent_at`) avec contrainte `UNIQUE (event_code, entity_id, step_number)` : garantit l'idempotence Celery et le maximum strict de 3 relances (`RG-41`).

3. **Index PostgreSQL adaptés aux requêtes métier :**
   - `requests` :
     - Index composite `(status, priority, created_at DESC)` pour la file de traitement OM.
     - Index `(requester_id, status)` pour « Mes demandes » et le quota de 20 brouillons / 10 soumissions par jour (`RG-11`).
     - Index `(request_type_id, location, status)` pour le rapprochement d'incidents similaires (même lieu + catégorie).
     - Index **GIN** sur `requests.data` (`jsonb_path_ops`) pour filtrage/reporting rapide sur champs spécifiques.
   - `intern_profiles` : index sur `(status, planned_end_date)` pour les alertes J-30/J-7 et le basculement lecture seule / désactivation J+30.
   - `audit_logs` : index sur `(created_at DESC)`, `(actor_id, created_at DESC)`, `(entity_type, entity_id)`.

---

## 4. Stratégie d'authentification, sessions et protection des données

### 4.1 Flux Auth Cookies + CSRF + Rotation + Inactivité 30 min

1. **Login (`/api/v1/auth/login/`)** :
   - Vérification du verrouillage progressif après 5 échecs (`locked_until`, alerte Admin + log audit `AUTH_FAILED`).
   - Vérification du mot de passe via **Argon2id**.
   - Si rôle `OFFICE_MANAGER` ou `ADMIN` :
     - Si MFA non encore configuré : retourne `mfa_setup_required: true` avec jeton temporaire éphémère (portée limitée à `/auth/mfa/setup/`) pour enrôlement TOTP obligatoire.
     - Si MFA actif : retourne `mfa_required: true` (pas de cookies finaux émis tant que le code TOTP n'est pas validé sur `/api/v1/auth/mfa/verify/`).
   - Si `force_password_change = True` (première connexion après invitation) : accès restreint à `/api/v1/auth/password/change-initial/`.
2. **Émission des cookies** :
   - `novatec_access` : JWT (durée **15 min**), contenant `user_id`, `role`, `session_id`, `token_version`. Attributs : `HttpOnly`, `Secure` (prod), `SameSite=Strict`, `Path=/api/v1/`.
   - `novatec_refresh` : JWT rotatif (durée **7 jours**), lié à `UserSession.refresh_jti`. Attributs : `HttpOnly`, `Secure` (prod), `SameSite=Strict`, `Path=/api/v1/auth/`.
   - `csrftoken` : cookie non-HttpOnly lu par le client React et renvoyé dans `X-CSRFToken` sur toute requête non-idempotente.
3. **Contrôles à chaque requête authentifiée (Middleware / Authentication DRF)** :
   - Vérification signature JWT + `user.is_active` + `jwt.token_version == user.token_version`.
   - Vérification de la session active (`UserSession.revoked_at IS NULL`) et du délai d'inactivité : si `now - last_activity_at > 30 min`, révocation immédiate de la session et réponse `401 SessionExpired`. Sinon mise à jour de `last_activity_at` (amortie via Redis/DB toutes les 60 s pour éviter une écriture DB par GET).
   - Si le stagiaire est en mode **lecture seule** (`user.is_read_only = True`, après `end_date`), toute méthode `POST`/`PUT`/`PATCH`/`DELETE` hors `/auth/logout/` renvoie `403 ReadOnlyAccount`.
4. **Révocation immédiate** :
   - Déconnexion, changement de mot de passe, réinitialisation, changement de rôle ou désactivation du compte → incrément de `user.token_version` + `revoked_at = now` sur toutes les `UserSession` concernées.

### 4.2 Protection des pièces jointes et de l'audit

- **Upload (`POST /api/v1/requests/{uuid}/attachments/`)** :
  1. Contrôle RBAC + Ownership + État modifiable de la demande (`DRAFT`, `INFO_REQUESTED`, ou création incident).
  2. Taille ≤ 5 Mo (double contrôle Nginx `client_max_body_size` + Django).
  3. Inspection de la signature binaire réelle (*magic bytes* PDF/JPG/PNG ; **photos JPG/PNG uniquement** pour un incident `RG-38`).
  4. Si image : ré-encodage via `Pillow` pour supprimer toutes les métadonnées EXIF/GPS (`RG-38`).
  5. Scan antivirus via `clamd` (si `INFECTED` → rejet `422` + événement audit sécurité).
  6. Stockage dans MinIO/S3 sous clé aléatoire `attachments/{year}/{month}/{uuid}` (aucun nom original exécutable, bucket privé chiffré SSE).
- **Téléchargement (`GET /api/v1/attachments/{uuid}/download/`)** :
  - Contrôle RBAC + Ownership (`RG-02` / justificatifs sensibles).
  - Enregistrement obligatoire dans `audit_logs` (`ATTACHMENT_ACCESSED`).
  - Retourne une URL pré-signée MinIO/S3 valable **5 minutes** (`Content-Disposition: attachment`).
- **Immuabilité de `audit_logs`** :
  - Rôle PostgreSQL dédié à l'application (`app_user`) possédant uniquement `SELECT` et `INSERT` sur `audit_logs` (aucun `UPDATE`/`DELETE` accordé, renforcé par trigger PostgreSQL `BEFORE UPDATE OR DELETE RAISE EXCEPTION`).
  - `row_hash = SHA256(previous_hash | event_uuid | created_at | actor_id | action | entity_type | entity_id | old_values | new_values)`.

---

## 5. Contrat API initial (`/api/v1/`) et OpenAPI

Documentation générée automatiquement via `drf-spectacular` (`/api/v1/schema/` et Swagger UI `/api/v1/docs/` activable selon environnement). Pagination curseur/page bornée (`page_size` défaut 20, max 100).

| Domaine | Endpoints principaux (`/api/v1/...`) | Remarques |
| :--- | :--- | :--- |
| **Auth** | `GET /auth/csrf/` · `POST /auth/login/` · `POST /auth/mfa/setup/` · `POST /auth/mfa/verify/` · `POST /auth/refresh/` · `POST /auth/logout/` · `POST /auth/invitations/accept/` · `POST /auth/password/reset-request/` · `POST /auth/password/reset-confirm/` · `POST /auth/password/change/` · `GET /auth/me/` | Réponse neutre sur reset/invitation. |
| **Admin Utilisateurs & Référentiels** | `CRUD /admin/users/` · `POST /admin/users/{id}/deactivate/` · `GET /admin/roles/` · `CRUD /admin/departments/` · `CRUD /admin/services/` · `CRUD /admin/request-types/` · `CRUD /admin/holidays/` · `GET/PATCH /admin/settings/` | Protège le seuil minimal de 2 Admins actifs (`RG-05`) et interdit l'auto-modification de rôle. |
| **Stagiaires & Checklists** | `GET/POST /interns/` · `GET/PATCH /interns/{id}/` · `POST /interns/{id}/extend-or-terminate/` · `POST /interns/{id}/complete/` · `GET/POST /interns/{id}/checklist-items/{item_id}/toggle/` · `GET /interns/me/` | `extend-or-terminate` exige un `reason`. `complete` vérifie `RG-06` (ou dérogation Admin tracée). |
| **Demandes & Workflow** | `GET/POST /requests/` · `GET/PATCH/DELETE /requests/{id}/` · `POST /requests/{id}/submit/` · `POST /requests/{id}/take-charge/` · `POST /requests/{id}/transition/` · `POST /requests/{id}/transmit/` · `POST /requests/{id}/override/` · `PATCH /requests/{id}/payment/` · `PATCH /requests/{id}/asset-return/` · `POST /requests/check-duplicates/` | `DELETE` autorisé uniquement sur `DRAFT` (`RG-11`). `transition/` passe par la table déclarative et le verrou `select_for_update()`. `check-duplicates/` couvre `RG-19`. |
| **Commentaires & Fichiers** | `GET/POST /requests/{id}/comments/` · `POST /requests/{id}/attachments/` · `GET /attachments/{id}/download/` | `is_internal=True` filtré pour le Stagiaire. |
| **Tâches & Notifications** | `CRUD /tasks/` (suppression logique) · `GET /notifications/` · `POST /notifications/{id}/read/` · `POST /notifications/read-all/` | Tâches réservées OM (Admin lecture seule). |
| **Reporting & Audit** | `GET /reporting/dashboard/` · `GET /reporting/kpi/` · `GET /reporting/recurring-incidents/` · `GET /reporting/exports/excel/` · `GET /reporting/exports/pdf/` · `GET /audit-logs/` · `GET /audit-logs/verify-chain/` | `audit-logs` : Admin voit tout ; OM voit uniquement ses propres actions (`actor_id = current_user`). |

---

## 6. Matrice complète des permissions (RBAC × Ownership × Workflow)

Chaque endpoint applique les 3 verrous : **1. Rôle (RBAC)** → **2. Propriété (Ownership)** → **3. État / Règle métier (Workflow)**.

| Ressource / Action | Stagiaire | Office Manager | Administrateur | Contrôle serveur critique |
| :--- | :--- | :--- | :--- | :--- |
| **Fiche stagiaire (lecture)** | Sa propre fiche uniquement | Toutes | Toutes | `RG-02` (Ownership strict `user_id`) |
| **Fiche stagiaire (création/modif/dates)** | Refusé (`403`) | Oui (`RG-04` motif si dates) | Oui (`RG-04` motif si dates) | Création déclenche compte `INTERN` uniquement |
| **Checklists arrivée/sortie** | Lecture seule (sa fiche) | Cocher / créer tâche | Lecture + dérogation clôture `RG-06` | Dérogation exige `reason` + audit + notif OM |
| **Créer une demande** | Oui (max 20 brouillons, 10 soumissions/j) | Oui (routée vers Admin) | Oui (routée vers autre Admin) | `RG-11`, `RG-13`, validation schéma JSONB |
| **Voir les demandes** | Uniquement `requester = self` | Toutes les demandes stagiaires + ses propres demandes | Lecture seule sur toutes ; traitement sur demandes OM | Jamais les brouillons d'autrui (`RG-11`) |
| **Modifier contenu d'une demande** | Uniquement `requester = self` ET statut `DRAFT` ou `INFO_REQUESTED` | Uniquement si `requester = self` en `DRAFT`/`INFO_REQUESTED` | Uniquement si `requester = self` en `DRAFT`/`INFO_REQUESTED` | Liste blanche champs ; diff conservé en historique (`RG-12`) |
| **Prendre en charge / Décider (`Approuver`/`Rejeter`/`Info`)** | Refusé (`403`) | Sur demandes stagiaires prises en charge par lui (`RG-14`) | Sur demandes de l'OM (ou autre Admin) ; sur stagiaire **uniquement via `/override/`** | `RG-13` bloque auto-validation ; verrou `select_for_update()` |
| **Transmettre un incident (`Transmise`)** | Refusé (`403`) | Oui (service + contact + date) | Demandes OM ou dérogation motivée | `RG-36` |
| **Confirmer ou rouvrir incident (`Résolue`)** | Uniquement `requester = self` sous 7 j ouvrés | Clôture après 7 j | Dérogation motivée | Réouverture exige commentaire (`RG-37`) |
| **Annuler une demande** | `DRAFT`, `SUBMITTED`, `INFO_REQUESTED` (siennes) | `APPROVED` (avec motif `RG-15`) ou siennes avant décision | Demandes OM ou dérogation motivée | `RG-17` |
| **Notes internes (`is_internal=True`)** | Refusé (`403`) + filtrées en lecture | Oui | Oui | `RG-20` |
| **Pièces jointes (téléchargement)** | Uniquement ses demandes | Toutes | Toutes | Contrôle avant génération URL signée + log `audit_logs` |
| **Tâches OM** | Refusé (`403`) | CRUD complet (suppression logique) | Lecture seule | Matrice §6 |
| **Rapports & Exports** | Refusé (`403`) | Oui | Oui | Neutralisation formules `=`, `+`, `-`, `@` + audit export |
| **Utilisateurs, Rôles, Types, Services, Paramètres** | Refusé (`403`) | Refusé (`403`) | Oui | Interdiction auto-modif rôle + min 2 Admins (`RG-05`) |
| **Journal d'audit (`audit_logs`)** | Refusé (`403`) | Lecture de ses propres actions uniquement | Lecture complète (aucune écriture/suppression) | Droits SQL `INSERT`/`SELECT` seuls |
