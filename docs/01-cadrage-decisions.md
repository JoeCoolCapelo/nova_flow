# NOVATEC FLOW — Phase 1 : Synthèse de cadrage et décisions actées

Ce document formalise les arbitrages et hypothèses de travail issus de l'audit de [Novatec_Flow_Document_Projet_v2.md](../Novatec_Flow_Document_Projet_v2.md) afin de cadrer la Phase 2 (Architecture).

> **Note de gouvernance :** Les points marqués *[Hypothèse par défaut]* reprennent les recommandations techniques de la Phase 1 suite à la validation pour continuer. Ils peuvent être ajustés avant le début de la Phase 4 (Fondation technique).

## 1. Décisions techniques actées

| Sujet | Décision retenue | Référence | Statut |
| :--- | :--- | :--- | :--- |
| **Stack Backend** | Python 3.12+ / Django / Django REST Framework / Celery / Redis (API `/api/v1/` + OpenAPI) | Prompt Maître §3 (écarte NestJS indicatif §11 doc v2) | Acté |
| **Stack Frontend** | React / TypeScript / Vite / Tailwind CSS / React Router / TanStack Query / RHF / Zod | Prompt Maître §3 (écarte Next.js indicatif §11 doc v2) | Acté |
| **Base & Stockage** | PostgreSQL (JSONB validé + index B-tree/GIN) + MinIO (dev) / S3-compatible (prod) | Prompt Maître §3 & Doc v2 §11 | Acté |
| **Reverse Proxy** | Nginx en origine unique (`/` front, `/api/v1/` backend) permettant `HttpOnly + Secure + SameSite=Strict` | Prompt Maître §3, §6.B | Acté |
| **Chaînage Audit** | Chaînage SHA-256 obligatoire + permissions PostgreSQL `INSERT`/`SELECT` seules sur `audit_logs` | Prompt Maître §6.F & Doc v2 §9.5 | Acté |

## 2. Arbitrages métier retenus (propositions par défaut)

| # | Sujet | Règle retenue pour l'architecture | Justification |
| :--- | :--- | :--- | :--- |
| **D1** | **Création compte stagiaire (`RG-05` vs `§7.1`)** | *[Hypothèse par défaut]* La création d'une fiche stagiaire par l'Office Manager déclenche automatiquement la création du compte au rôle fixe `INTERN` et l'envoi de l'invitation (48 h). Seul l'Admin crée les comptes `OFFICE_MANAGER`/`ADMIN`, modifie les rôles ou désactive manuellement un compte. | Évite de bloquer l'autonomie opérationnelle de l'OM tout en préservant l'exclusivité Admin sur les privilèges. |
| **D2** | **Modification en statut `Soumise` (`RG-12` vs `§7.4`)** | *[Hypothèse par défaut]* Contenu figé dès le passage à `Soumise`. Modifiable uniquement en `Brouillon` ou `Information demandée`. En `Soumise`, le stagiaire peut uniquement `Annuler`. | Élimine les conditions de course entre lecture/prise en charge par l'OM et édition par le stagiaire. |
| **D3** | **Seuil financier Admin (`RG-31` vs `§5.2`)** | *[Hypothèse par défaut]* Paramètre `financial_admin_confirmation_threshold` supporté dans `settings` (`null` par défaut en v1 = désactivé). S'il est activé, le service applique une étape de confirmation Admin avant `Approuvée` sans complexifier le workflow des autres types. | Respecte l'exclusion des validations multi-niveaux par défaut tout en rendant l'option activable sans refonte. |
| **D4** | **Clôture après décision (`§7.4`)** | *[Hypothèse par défaut]* Les types `RequestType` portent un booléen `requires_post_approval_closure` (`true` pour matériel/remboursement/accès ; `false` avec action combinée « Approuver et clôturer » disponible pour l'OM sur les demandes simples). | Conserve la traçabilité paiement/restitution (`RG-32`, `RG-33`) sans alourdir le traitement des absences/documents. |
| **D5** | **Jours/heures ouvrés & délai `RG-37`** | *[Hypothèse par défaut]* Lundi–Vendredi, 08:00–18:00, fuseau unique configurable (`APP_TIMEZONE`), hors jours de la table `holidays`. La clôture automatique d'un incident `Résolu` sans réponse intervient après **7 jours ouvrés** via Celery. | Cohérence avec `RG-18` (7 jours ouvrés) et `RG-40` (fenêtre emails 8h–18h). |
| **D6** | **Demandes de l'OM et de l'Admin (`RG-13`)** | *[Hypothèse par défaut]* `requests.intern_profile` est nullable. Les demandes de l'OM sont routées vers les Admins. Un Admin ne peut jamais valider sa propre demande (traitée par un autre Admin actif). | Applique strictement `RG-13` (personne ne décide de sa propre demande). |
| **D7** | **Cycle de vie du stage vs compte (`RG-03`, `RG-06`)** | *[Hypothèse par défaut]* Le statut du stage (`UPCOMING`/`ACTIVE`/`COMPLETED`) obéit à `RG-06` (bloqué par la checklist de sortie). L'état du compte (`read_only` après `end_date`, désactivé à `+30j`) est piloté par les dates pour éviter qu'une checklist en retard ne laisse un accès actif. | Sécurité : aucun compte d'ancien stagiaire ne reste actif par oubli administratif (`§9.6`). |
| **D8** | **Antivirus & RGPD (`§9.3`, `§9.7`, `§13`)** | *[Hypothèse par défaut]* ClamAV (`clamd`) intégré dans Docker Compose (prévoir >= 4 Go RAM). Rétention par défaut 5 ans après fin de stage, avec pseudonymisation des données personnelles lors de la purge afin de préserver la chaîne de hash d'`audit_logs`. | Concilie conformité RGPD et intégrité cryptographique de l'audit. |
