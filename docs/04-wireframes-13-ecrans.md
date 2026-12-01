# NOVATEC FLOW — Phase 3 : Wireframes des 13 écrans prioritaires (et carte des 25 écrans)

Les wireframes ci-dessous couvrent les **13 écrans prioritaires** définis à la section 10 de [Novatec_Flow_Document_Projet_v2.md](../Novatec_Flow_Document_Projet_v2.md), ainsi que la correspondance avec l'ensemble des 25 écrans cibles.

---

## 1. Cartographie complète des 25 écrans

| Catégorie | Écrans prioritaires (13) | Écrans complémentaires (12 — Phase 6) |
| :--- | :--- | :--- |
| **Communs** | **E01** Connexion (+ MFA) · **E02** Layout principal | **E14** Réinitialisation / Changement MDP initial |
| **Stagiaire** | **E03** Tableau de bord · **E04** Mes demandes · **E05** Nouvelle demande · **E06** Détail demande | **E15** Ma fiche stagiaire |
| **Office Manager** | **E07** Tableau de bord OM · **E08** Liste stagiaires · **E09** Fiche stagiaire (checklists) · **E10** File de traitement · **E11** Détail & traitement demande | **E16** Tâches OM · **E17** Rapports & exports |
| **Administrateur** | **E12** Gestion utilisateurs · **E13** Journal d'audit | **E18** Tableau de bord Admin · **E19** Formulaire utilisateur · **E20** Types de demandes · **E21** Config d'un type (JSON Schema) · **E22** Services de traitement · **E23** Paramètres & Jours fériés |
| **Transverses** | *(intégrés via topbar dans E02)* | **E24** Centre de notifications · **E25** Profil utilisateur (MFA, sessions actives) |

---

## 2. Wireframes des 13 écrans prioritaires

### E01 — Connexion (et étape MFA TOTP)
- **Route :** `/login` (publique) · **API :** `POST /api/v1/auth/login/`, `POST /api/v1/auth/mfa/verify/`
- **Layout :** carte centrée (`max-w-md`), fond `#F8FAFC`, logo Novatec Flow sobre, zéro distraction.

```text
+--------------------------------------------------+
|                  NOVATEC FLOW                    |
|        Gestion interne des stagiaires            |
+--------------------------------------------------+
|  [Étape 1 : Identifiants]                        |
|  Email professionnel                             |
|  [ prenom.nom@novatec.com                      ] |
|  Mot de passe                                    |
|  [ ••••••••••••••••                       (👁) ] |
|                                                  |
|  [ Se connecter (primaire) ]                     |
|  Mot de passe oublié ?                           |
+--------------------------------------------------+
|  [Étape 2 si OM/Admin : Vérification TOTP]       |
|  Saisissez le code à 6 chiffres (Authenticator)  |
|  [ _ _ _  _ _ _ ]                                |
|  [ Valider et accéder ]    < Retour              |
+--------------------------------------------------+
```
- **États & sécurité :** message d'erreur générique sur échec (« Identifiants invalides »), compteur de verrouillage géré côté serveur (`423 Locked` affiché proprement après 5 échecs), redirection automatique vers changement de mot de passe obligatoire si `force_password_change=true`.

---

### E02 — Layout principal (AppShell)
- **Composant englobant** pour toutes les routes authentifiées · **API :** `GET /api/v1/auth/me/`, `GET /api/v1/notifications/?unread=true`

```text
+--------------------+-------------------------------------------------------+
| NOVATEC FLOW       | [≡ mobile] Fil d'ariane        [🔔 (3)] [JD v]      |
+--------------------+-------------------------------------------------------+
| [Menu selon rôle]  | [Bandeau si lecture seule : "Stage terminé —         |
|                    |  compte en lecture seule jusqu'au JJ/MM/AAAA"]        |
| • Tableau de bord  |                                                       |
| • Mes demandes     |                                                       |
| • Nouvelle demande |            CONTENU DE LA PAGE COURANTE                |
| ...                |                                                       |
| (OM/Admin : sections|                                                      |
|  dédiées visibles  |                                                       |
|  selon rôle)       |                                                       |
+--------------------+-------------------------------------------------------+
```
- **Responsive :** sidebar fixe `240px` sur desktop (`>= 1024px`), tiroir rétractable (`Drawer`) sur mobile/tablette.

---

### E03 — Tableau de bord Stagiaire
- **Route :** `/intern/dashboard` · **API :** `GET /api/v1/reporting/dashboard/`

```text
+-------------------------------------------------------------------+
| Bonjour [Prénom],                        [ + Nouvelle demande ]   |
| Stage : Département IT • Du 01/10/2026 au 31/03/2027 (En cours)   |
+-------------------------------------------------------------------+
| +--------------+  +--------------+  +--------------+  +----------+|
| | Brouillons   |  | En cours     |  | Info attendue|  | Incidents||
| |     2        |  |     3        |  |   1 (Action) |  |  1 résolu||
| +--------------+  +--------------+  +--------------+  +----------+|
+-------------------------------------------------------------------+
| ACTIONS REQUISES                                                  |
| • [REQ-2026-0042] Demande d'absence — Information demandée  [Voir]|
| • [REQ-2026-0039] Panne Wi-Fi Salle B — À confirmer         [Voir]|
+-------------------------------------------------------------------+
| MES DEMANDES RÉCENTES                                 [Tout voir] |
| Référence     | Type               | Statut        | MàJ          |
| REQ-2026-0045 | Matériel           | Soumise       | Aujourd'hui  |
+-------------------------------------------------------------------+
```

---

### E04 — Mes demandes (Stagiaire & OM pour ses propres demandes)
- **Route :** `/requests/mine` · **API :** `GET /api/v1/requests/?scope=mine`

```text
+-------------------------------------------------------------------+
| Mes demandes                             [ + Nouvelle demande ]   |
+-------------------------------------------------------------------+
| [🔍 Rechercher réf. ou titre...] [Statut v] [Famille v] [Reset]   |
+-------------------------------------------------------------------+
| Référence     | Titre / Type       | Priorité | Statut    | Date  |
|---------------|--------------------|----------|-----------|-------|
| REQ-2026-0045 | Écran externe      | Normale  | [Soumise] | 01/12 |
| REQ-2026-0042 | Absence examen     | Normale  | [Info dem]| 29/11 |
| REQ-2026-0018 | Brouillon train    | Normale  | [Brouill.]| 20/11 |
+-------------------------------------------------------------------+
|                                        < 1  2  3 > (20 / page)    |
+-------------------------------------------------------------------+
```
- **Mobile :** chaque ligne devient une carte cliquable affichant `Référence + Badge Statut`, `Titre`, `Type + Date`.

---

### E05 — Nouvelle demande (incluant signalement de panne / incident)
- **Route :** `/requests/new` · **API :** `GET /api/v1/admin/request-types/?active=true`, `POST /api/v1/requests/check-duplicates/`, `POST /api/v1/requests/`, `POST /api/v1/requests/{id}/attachments/`, `POST /api/v1/requests/{id}/submit/`

```text
+-------------------------------------------------------------------+
| Nouvelle demande                                  (< Mes demandes)|
+-------------------------------------------------------------------+
| 1. Type de demande                                                |
| Famille : [ Incidents v ]   Type : [ Panne ou incident v ]        |
+-------------------------------------------------------------------+
| [Alerte doublon RG-19 si détecté : "Une demande similaire        |
|  REQ-2026-0041 est déjà active. Voulez-vous continuer ?"]         |
+-------------------------------------------------------------------+
| 2. Détails généraux                                               |
| Titre / Objet *  [ Coupure Wi-Fi bureau 204                     ] |
| Description *    [ Impossible de se connecter depuis 9h...      ] |
| Priorité         [ Normale v ] (verrouillée Haute si bloquant)    |
+-------------------------------------------------------------------+
| 3. Champs spécifiques (générés dynamiquement depuis json_schema)  |
| [Exemple Incident]                                                |
| Catégorie * [ Réseau et Wi-Fi v ]  Lieu * [ Open space 2e étage ] |
| [x] Incident bloquant (mon travail est interrompu -> Haute auto)  |
| [Exemple Absence]                                                 |
| Date début * [__/__/____]  Date fin * [__/__/____]  Durée : 2 j.o.|
| Motif * [ ...]                                                    |
+-------------------------------------------------------------------+
| 4. Pièces jointes (Max 5 Mo ; Incident : JPG/PNG uniquement)      |
| [ Déposer un fichier ici ou cliquer pour parcourir ]              |
+-------------------------------------------------------------------+
| [ Enregistrer en brouillon ]           [ Soumettre la demande ]   |
+-------------------------------------------------------------------+
```

---

### E06 — Détail d'une demande côté Stagiaire
- **Route :** `/requests/:id` · **API :** `GET /api/v1/requests/{id}/`, `POST /api/v1/requests/{id}/comments/`, `GET /api/v1/attachments/{att_id}/download/`

```text
+-------------------------------------------------------------------+
| REQ-2026-0039 • Panne Wi-Fi bureau 204              [ Résolue ]   |
| Type : Signalement incident • Priorité : Haute • Créée le 28/11   |
+----------------------------------+--------------------------------+
| CONTENU & CHAMPS SPÉCIFIQUES     | ACTIONS DISPONIBLES            |
| Lieu : Open space 2e étage       | (Selon statut courant :)       |
| Bloquant : Oui                   | - Si Brouillon :               |
| Service transmis : Informatique  |   [Modifier] [Soumettre] [Sup.]|
|                                  | - Si Soumise :                 |
| PIÈCES JOINTES (URL signée 5m)   |   [Annuler la demande]         |
| • photo_borne.jpg (1.2 Mo) [Voir]| - Si Info demandée :           |
|                                  |   [Modifier & Renvoyer] [Ann.] |
| HISTORIQUE DES STATUTS           | - Si Incident Résolu (<= 7j) : |
| • 28/11 09:10 Soumise            |   [Confirmer la résolution]    |
| • 28/11 09:30 En cours (OM)      |   [Rouvrir l'incident (motif)] |
| • 28/11 10:00 Transmise -> IT    +--------------------------------+
| • 29/11 14:15 Résolue (OM)                                        |
|                                                                   |
| ÉCHANGES (Commentaires immuables)                                 |
| [OM - 29/11 14:15] : Borne redémarrée par le service IT.          |
| (Les notes internes OM/Admin ne sont jamais affichées ici)        |
| [ Ajouter un commentaire...                       ] [ Envoyer ]   |
+-------------------------------------------------------------------+
```

---

### E07 — Tableau de bord Office Manager
- **Route :** `/om/dashboard` · **API :** `GET /api/v1/reporting/dashboard/`

```text
+-------------------------------------------------------------------+
| Pilotage Office Manager                [+ Nouveau stagiaire]      |
+-------------------------------------------------------------------+
| +--------------+ +--------------+ +--------------+ +-------------+|
| | Stagiaires   | | À traiter    | | Incidents    | | Hors délai  ||
| | actifs : 24  | | (Soumises):7 | | bloquants: 2 | | (> SLA) : 1 ||
| +--------------+ +--------------+ +--------------+ +-------------+|
+-------------------------------------------------------------------+
| URGENCES & DEMANDES EN RETARD                   [File complète ->]|
| Réf.          | Stagiaire   | Type     | État      | Attente      |
| REQ-2026-0046 | A. Kouassi  | Incident | Soumise   | 2h30 (BLOQ!) |
+-------------------------------------------------------------------+
| FINS DE STAGE & CONVENTIONS PROCHES   | TÂCHES DU JOUR            |
| • M. Diallo — Fin dans 6 jours (J-7)  | [ ] Vérifier badge Diallo |
|   Checklist sortie : 2/4 complétées   | [ ] Relancer IT REQ-0035  |
| • S. Bamba — Convention à J-12        | [+] Nouvelle tâche        |
+-------------------------------------------------------------------+
```

---

### E08 — Liste des stagiaires (Office Manager / Admin)
- **Route :** `/om/interns` · **API :** `GET /api/v1/interns/`, `POST /api/v1/interns/`

```text
+-------------------------------------------------------------------+
| Stagiaires                               [ + Créer un stagiaire ] |
+-------------------------------------------------------------------+
| [🔍 Nom, email, école...] [Statut v] [Département v] [Fin proche] |
+-------------------------------------------------------------------+
| Nom & Prénom  | École / Filière | Dép. | Période       | Statut   |
|---------------|-----------------|------|---------------|----------|
| A. Kouassi    | INP-HB / Info   | IT   | 01/10 - 31/03 | [En cours]|
| M. Diallo     | ESATIC / Réseau | IT   | 01/09 - 07/12 | [J-6 !]  |
| L. Koné       | Pigier / RH     | RH   | 05/01 - 05/07 | [À venir]|
+-------------------------------------------------------------------+
```
- **Modale `+ Créer un stagiaire` :** saisit les champs §7.1, déclenche la création du compte `INTERN` + envoi d'invitation par email (48h) avec message de confirmation.

---

### E09 — Fiche stagiaire (avec Checklists arrivée & sortie)
- **Route :** `/om/interns/:id` · **API :** `GET /api/v1/interns/{id}/`, `POST /api/v1/interns/{id}/extend-or-terminate/`, `POST /api/v1/interns/{id}/checklist-items/{item_id}/toggle/`, `POST /api/v1/interns/{id}/complete/`

```text
+-------------------------------------------------------------------+
| < Stagiaires   Moussa Diallo                        [ En cours ]  |
| m.diallo@novatec.com • +225 ... • Département : IT                |
+----------------------------------+--------------------------------+
| INFORMATIONS STAGE               | ACTIONS CYCLE DE VIE           |
| École : ESATIC                   | [ Prolonger / Sortie anticipée]|
| Filière : Réseaux & Télécoms     | (ouvre modale motif obligatoire|
| Tuteur : Jean Marc (informatif)  |  RG-04)                        |
| Début : 01/09/2026               |                                |
| Fin prévue : 07/12/2026 (J-6)    | [ Clôturer le stage (Terminé) ]|
| Matériel non restitué : 1 PC     | (bloqué si checklist sortie    |
|                                  |  incomplète ou matériel dû)    |
+----------------------------------+--------------------------------+
| CHECKLIST D'ARRIVÉE (4/4)        | CHECKLIST DE SORTIE (2/4)      |
| [x] Convention reçue (01/09 OM)  | [x] Accès VPN révoqués         |
| [x] Accès créés                  | [ ] Matériel restitué  [+Tâche]|
| [x] Matériel remis (PC #42)      | [ ] Attestation émise          |
| [x] Règlement intérieur signé    | [ ] Dossier clôturé            |
+-------------------------------------------------------------------+
| DEMANDES & MATÉRIEL DU STAGIAIRE                                  |
| • REQ-2026-0011 Prêt PC portable — Approuvée [Marquer restitué]   |
+-------------------------------------------------------------------+
```

---

### E10 — File de traitement des demandes (Office Manager)
- **Route :** `/om/requests` · **API :** `GET /api/v1/requests/?scope=queue`

```text
+-------------------------------------------------------------------+
| File de traitement                                                |
+-------------------------------------------------------------------+
| Onglets : [ À prendre en charge (7) ] [ Mes dossiers (5) ] [ Tous ]|
| [🔍 Réf/mot-clé] [Type v] [Priorité v] [Statut v] [Département v] |
+-------------------------------------------------------------------+
| Réf.          | Stagiaire  | Type     | Priorité | Statut   | Act.|
| REQ-2026-0046 | A. Kouassi | Incident | [Urgente]| [Soumise]|[Prendre]|
| REQ-2026-0044 | S. Bamba   | Rembours.| [Normale]| [En cours]|[Traiter]|
+-------------------------------------------------------------------+
```
- **Règle UI/Serveur :** les demandes créées par l'OM lui-même n'apparaissent **jamais** avec un bouton `Prendre` ou `Traiter` pour l'OM (`RG-13`).

---

### E11 — Détail et traitement d'une demande (Office Manager / Admin)
- **Route :** `/om/requests/:id` · **API :** `POST /api/v1/requests/{id}/take-charge/`, `POST /api/v1/requests/{id}/transition/`, `POST /api/v1/requests/{id}/transmit/`, `POST /api/v1/requests/{id}/override/`

```text
+-------------------------------------------------------------------+
| REQ-2026-0044 • Remboursement transport            [ En cours ]   |
| Demandeur : S. Bamba (IT) • Pris en charge par : Moi (OM)         |
+----------------------------------+--------------------------------+
| DONNÉES & JUSTIFICATIFS          | PANNEAU DE DÉCISION            |
| Montant : 25 000 FCFA            | [ Approuver ]                  |
| Date dépense : 27/11/2026        | [ Demander info (commentaire)] |
| Justificatif : recu_taxi.pdf     | [ Rejeter (commentaire oblig.)]|
|   [ Télécharger (URL signée 5m) ]|                                |
|                                  | (Si Incident :)                |
| PAIEMENT (RG-32, si approuvée)   | [ Transmettre à un service ]   |
| Statut : [ À payer v ]           | [ Marquer Résolu (commentaire)]|
| [ Enregistrer paiement ]         | [ Baisser priorité (motif) ]   |
|                                  |                                |
| HISTORIQUE & TIMELINE            | (Si Admin sur demande OM :     |
| • 28/11 Soumise                  |  mêmes boutons nominaux)       |
| • 28/11 Prise en charge (OM)     | (Si Admin sur demande stagiaire|
|                                  |  [ ! Intervenir par dérogation]|
+----------------------------------+--------------------------------+
| COMMENTAIRES PUBLICS             | NOTES INTERNES (OM/Admin seuls)|
| [Stagiaire] Voici le reçu.       | [OM] Facture vérifiée OK.      |
| [Commentaire visible stagiaire]  | [Note interne privée]          |
+-------------------------------------------------------------------+
```

---

### E12 — Gestion des utilisateurs (Administrateur)
- **Route :** `/admin/users` · **API :** `GET /api/v1/admin/users/`, `POST /api/v1/admin/users/`, `POST /api/v1/admin/users/{id}/deactivate/`

```text
+-------------------------------------------------------------------+
| Utilisateurs & Rôles                 [ + Créer OM / Admin ]       |
+-------------------------------------------------------------------+
| [🔍 Nom ou email...] [Rôle v] [Statut actif v] [MFA v]            |
+-------------------------------------------------------------------+
| Nom           | Email              | Rôle  | MFA   | État  | Act. |
|---------------|--------------------|-------|-------|-------|------|
| C. N'Guessan  | admin1@novatec...  | Admin | Actif | Actif | [Ed.]|
| P. Touré      | admin2@novatec...  | Admin | Actif | Actif | [Ed.]|
| E. Yao        | om@novatec...      | OM    | Actif | Actif | [Des]|
| A. Kouassi    | a.kouassi@novatec..| Stag. | N/A   | Actif | [Des]|
+-------------------------------------------------------------------+
```
- **Garde-fous UX (doublés côté serveur `RG-05`) :** bouton de changement de rôle désactivé sur sa propre ligne ; blocage explicite avec message clair si tentative de désactiver/rétrograder l'un des 2 derniers Admins actifs.

---

### E13 — Journal d'audit (Administrateur complet / OM ses actions)
- **Route :** `/admin/audit` · **API :** `GET /api/v1/audit-logs/`, `GET /api/v1/audit-logs/verify-chain/`

```text
+-------------------------------------------------------------------+
| Journal d'audit (Append-only)      [ Vérifier l'intégrité SHA256 ]|
| Statut chaîne : [✓ Intégrité vérifiée — 1 428 événements liés]    |
+-------------------------------------------------------------------+
| [Acteur v] [Action v] [Entité v] [Du JJ/MM] [Au JJ/MM] [Chercher] |
+-------------------------------------------------------------------+
| Horodatage UTC      | Acteur    | Action           | Entité | IP  |
|---------------------|-----------|------------------|--------|-----|
| 2026-12-01 13:42:10 | admin1    | ADMIN_OVERRIDE   | REQ..4 | ... |
| 2026-12-01 13:15:02 | om        | ATTACHMENT_READ  | ATT..9 | ... |
| 2026-12-01 12:50:44 | a.kouassi | AUTH_LOGIN_FAIL  | USER.. | ... |
+-------------------------------------------------------------------+
| [Panneau détail ligne sélectionnée]                               |
| Hash précédent : 9f8a...  | Hash courant : 4c21...                |
| Ancienne valeur (JSON)    | Nouvelle valeur (JSON)                |
+-------------------------------------------------------------------+
```
- **Contrainte absolue :** aucun bouton Modifier, Supprimer ou Purger manuellement. Pour l'Office Manager, le filtre `Acteur` est verrouillé côté serveur sur son propre compte.
