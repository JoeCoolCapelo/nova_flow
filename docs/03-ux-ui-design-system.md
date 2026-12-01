# NOVATEC FLOW — Phase 3 : Design System & Parcours Utilisateurs

Ce document définit l'identité visuelle, les design tokens (compatibles Tailwind CSS), le catalogue de composants accessibles et les parcours utilisateurs par rôle pour l'interface React/TypeScript de **NOVATEC FLOW**.

> **Note environnement :** Aucun connecteur Figma/Notion n'étant installé dans l'environnement courant, les spécifications et wireframes sont formalisés en documentation versionnée exploitable directement pour l'implémentation React + Tailwind et reproductible dans Figma si souhaité ultérieurement.

---

## 1. Direction artistique et principes UX

- **Positionnement :** outil B2B sobre, lisible et orienté productivité administrative (« zéro bruit visuel »).
- **Hiérarchie claire :** 1 action primaire par contexte, informations critiques en tête (statut, priorité, délai restant), actions destructives ou sensibles (rejet, annulation post-décision, désactivation, dérogation Admin) systématiquement protégées par une modale de confirmation avec saisie du motif.
- **Responsive & Mobile-first sur les usages stagiaires :** le stagiaire doit pouvoir signaler une panne avec photo ou suivre une demande depuis son téléphone ; l'Office Manager et l'Admin travaillent principalement sur desktop avec tableaux denses mais lisibles sur tablette.
- **Accessibilité (WCAG 2.1 AA) :**
  - Contraste texte minimal `4.5:1` (et `3:1` sur éléments graphiques).
  - Navigation 100 % clavier (`Tab`, `Shift+Tab`, `Escape` sur modales, focus ring visible `ring-2 ring-offset-2`).
  - Statuts **jamais** véhiculés par la couleur seule : chaque badge associe **icône + libellé explicite + couleur**.
  - `aria-live="polite"` pour les notifications/toasts et `role="alert"` sur les erreurs de validation serveur.

---

## 2. Design Tokens

### 2.1 Palette de couleurs

| Catégorie | Token | Hex | Usage principal |
| :--- | :--- | :--- | :--- |
| **Marque (Bleu Nuit)** | `brand-950` | `#0B1324` | Fond sidebar (espace Admin/OM) ou texte fort |
| | `brand-900` | `#0F1D36` | Couleur primaire dominante (boutons primaires, en-têtes clés) |
| | `brand-800` | `#162B4D` | Survol bouton primaire, navigation active |
| | `brand-600` | `#2563EB` | Liens interactifs, focus ring, indicateur onglet actif |
| | `brand-50` | `#EFF6FF` | Fond léger sélection active / bandeau informatif |
| **Neutres (Slate)** | `surface-page` | `#F8FAFC` | Arrière-plan global de l'application |
| | `surface-card` | `#FFFFFF` | Cartes, tableaux, modales, formulaires |
| | `border-default` | `#E2E8F0` | Bordures cartes, séparateurs, lignes de tableau |
| | `border-input` | `#CBD5E1` | Bordures champs de formulaire |
| | `text-primary` | `#0F172A` | Titres et valeurs principales |
| | `text-secondary` | `#475569` | Libellés, descriptions, métadonnées |
| | `text-muted` | `#64748B` | Placeholders, horodatages secondaires |
| **Sémantique UI** | `success` | `#15803D` / `#DCFCE7` | Confirmations, checklist complète, SLA respecté |
| | `warning` | `#B45309` / `#FEF3C7` | Relances, échéances proches, lecture seule |
| | `danger` | `#B91C1C` / `#FEE2E2` | Erreurs, rejet, incident bloquant, hors délai |
| | `info` | `#0369A1` / `#E0F2FE` | Information demandée, transmission service |

### 2.2 Couleurs sémantiques des statuts métier

| Entité | Statut | Style Badge (Fond / Texte / Bordure) | Icône |
| :--- | :--- | :--- | :--- |
| **Demande** | `Brouillon` | `#F1F5F9` / `#475569` / `#CBD5E1` | Crayon |
| | `Soumise` | `#EFF6FF` / `#1D4ED8` / `#BFDBFE` | Envoi |
| | `En cours de traitement` | `#FEF3C7` / `#92400E` / `#FDE68A` | Horloge |
| | `Information demandée` | `#FFF7ED` / `#C2410C` / `#FED7AA` | Bulle question |
| | `Transmise` (incident) | `#F3E8FF` / `#6B21A8` / `#E9D5FF` | Flèche transfert |
| | `Résolue` (incident) | `#ECFEFF` / `#0E7490` / `#A5F3FC` | Coche attente |
| | `Approuvée` | `#DCFCE7` / `#166534` / `#BBF7D0` | Coche cercle |
| | `Rejetée` | `#FEE2E2` / `#991B1B` / `#FECACA` | Croix cercle |
| | `Annulée` | `#F1F5F9` / `#64748B` / `#E2E8F0` | Interdit |
| | `Clôturée` | `#E2E8F0` / `#1E293B` / `#CBD5E1` | Archive/Verrou |
| **Priorité** | `Normale` | `#F1F5F9` / `#334155` | Neutre |
| | `Haute` | `#FFEDD5` / `#C2410C` | Flèche haut |
| | `Urgente` | `#FEE2E2` / `#B91C1C` | Alerte triangle |
| **Stage** | `À venir` / `En cours` / `Terminé` | Bleu clair / Vert / Slate foncé | Calendrier / Actif / Diplôme |

### 2.3 Typographie, espacements, radius et ombres

- **Polices :**
  - Sans-serif principale : `Inter` (système fallback `system-ui, -apple-system, sans-serif`).
  - Monospace (références `REQ-2026-0001`, UUID tronqués, empreintes SHA-256 audit, codes TOTP) : `JetBrains Mono`.
- **Échelle typographique :**
  - `H1` (titre page) : `24px / 32px`, `font-semibold (600)`, tracking `-0.02em`.
  - `H2` (section) : `18px / 26px`, `font-semibold (600)`.
  - `H3` (carte/sous-section) : `15px / 22px`, `font-semibold (600)`.
  - `Body` : `14px / 20px`, `font-normal (400)`.
  - `Caption / Label tableau` : `12px / 16px`, `font-medium (500)`.
- **Espacements (grille 4px) :** `4`, `8`, `12`, `16` (padding formulaire), `24` (padding carte / gap grille), `32` (marges sections).
- **Border Radius :** `6px` (`rounded-md` boutons/inputs), `8px` (`rounded-lg` cartes/modales), `9999px` (`rounded-full` badges/avatars).
- **Ombres :**
  - `shadow-xs` (`0 1px 2px rgba(15, 23, 42, 0.05)`) sur cartes et champs.
  - `shadow-lg` (`0 10px 25px -5px rgba(15, 23, 42, 0.12)`) uniquement sur modales, menus déroulants et toasts.
- **Icônes :** bibliothèque unique **Lucide React** (`16px` inline, `20px` navigation/boutons, trait `1.75px`).

---

## 3. Catalogue des composants réutilisables (`src/shared/ui/`)

1. **`Button`** : variantes `primary` (bleu nuit), `secondary` (contour gris), `ghost`, `danger` (rouge), tailles `sm`/`md`/`lg`, état `isLoading` (spinner + `disabled`), prévention double-clic.
2. **`FormField` / `Input` / `Textarea` / `Select` / `DatePicker`** : label lié (`htmlFor`), indicateur `*` obligatoire, texte d'aide, message d'erreur inline sous le champ, support `readOnly` (mode fin de stage).
3. **`FileDropzone`** : drag & drop + sélecteur mobile, pré-vérification extension/taille ≤ 5 Mo avant upload (contrôle réel côté serveur), affichage statut scan antivirus (`Analyse en cours...` / `Validé` / `Rejeté`).
4. **`DynamicJsonSchemaForm`** : interprète le `json_schema` d'un `RequestType` (champs texte, nombre, devise, date, booléen, liste déroulante) avec validation Zod générée dynamiquement et affichage d'erreur par champ.
5. **`StatusBadge` & `PriorityBadge`** : mapping strict depuis les constantes partagées, icône + texte.
6. **`StatCard`** : titre, valeur principale, variation ou sous-texte SLA, icône discrète, clic optionnel vers vue filtrée.
7. **`DataTable`** : tri serveur, pagination bornée (`20/50/100`), sélection colonnes responsives (mode cartes empilées sur mobile `< 768px`), barre de filtres intégrée.
8. **`ConfirmModal`** : modale accessible (`FocusTrap`), titre explicite, résumé de l'impact, champ `Motif / Commentaire` obligatoire ou optionnel selon la règle métier (`RG-04`, `RG-15`, `RG-16`, dérogation Admin).
9. **`DropdownMenu`** : actions contextuelles clavier-compatibles.
10. **`AppShell` (Sidebar + Topbar)** : navigation filtrée selon le rôle retourné par `/auth/me/`, menu tiroir sur mobile, badge compteur notifications non lues, menu utilisateur (Profil, Déconnexion).
11. **`Skeleton` / `SpinnerOverlay`** : états de chargement non bloquants respectant la structure des tableaux et cartes.
12. **`EmptyState`** : illustration sobre, titre explicatif, CTA contextuel (ex. « Aucune demande pour le moment — Créer votre première demande »).
13. **`ErrorBanner` & `ErrorBoundary`** : gestion des erreurs HTTP (`403`, `404`, `409 Conflit de verrou`, `429 Rate limit`, `500`), avec bouton « Réessayer » sans perte de saisie.
14. **`ToastStack`** : notifications discrètes en bas à droite (succès, avertissement, erreur), fermeture auto 5s sauf erreur critique.

---

## 4. Parcours utilisateurs par rôle

### 4.1 Parcours Stagiaire (7 écrans dédiés/transverses)
- **Connexion initiale :** réception lien d'invitation email (48h) → définition mot de passe (≥ 12 car.) → arrivée sur Tableau de bord stagiaire.
- **Soumettre une demande / signaler une panne :** Tableau de bord ou Mes demandes → Nouvelle demande → Choix famille/type → Formulaire dynamique + avertissement doublon (`RG-19`) → Enregistrer en brouillon ou Soumettre.
- **Suivre / répondre / confirmer :** Détail de demande → Lecture timeline + commentaires → Si `Information demandée`, modification champs + réponse → Si incident `Résolu`, clic `Confirmer la résolution` ou `Rouvrir (avec commentaire)`.
- **Fin de stage :** bandeau permanent `Compte en lecture seule` après `date_fin` (actions de création/modification désactivées dans l'UI et refusées côté API).

### 4.2 Parcours Office Manager (7 écrans dédiés + transverses)
- **Pilotage quotidien :** Tableau de bord OM → vue immédiate sur incidents bloquants non pris en charge, demandes `Soumise` en attente, relances/échéances tâches du jour, alertes fins de stage (`J-30`/`J-7`) et conventions (`J-15`).
- **Accueil & sortie stagiaire :** Liste stagiaires → Création fiche (déclenche invitation email) → Fiche stagiaire → Checklists arrivée/sortie (cochage + génération auto tâches) → Clôture stage bloquée tant que matériel non restitué ou checklist incomplète (`RG-06`).
- **Traitement des demandes & incidents :** File de traitement → Clic `Prendre en charge` (verrou serveur `RG-14`) → Détail & traitement → `Approuver` / `Rejeter (motif)` / `Demander info (motif)` ou pour un incident `Transmettre à un service (IT/Maintenance/Achats)` puis `Marquer Résolu (commentaire)`.
- **Ses propres demandes :** créées via `Mes demandes`, automatiquement routées vers l'Admin (l'OM ne voit pas de boutons de décision sur sa propre demande).

### 4.3 Parcours Administrateur (8 écrans dédiés + transverses)
- **Sécurité d'accès :** connexion + **MFA TOTP obligatoire**.
- **Administration système :** Utilisateurs (création OM/Admin, désactivation avec blocage si < 2 Admins actifs) → Catalogue des types de demandes & éditeur structuré de schémas JSON → Services de traitement & contacts → Paramètres généraux & jours fériés.
- **Traitement demandes OM & Dérogations :** traite les demandes soumises par l'Office Manager ; en cas d'absence de l'OM, intervient sur une demande stagiaire uniquement via le bouton explicite **`Intervenir par dérogation`** ouvrant une modale exigeant un motif (tracé en audit + notification envoyée à l'OM).
- **Contrôle & Conformité :** Journal d'audit filtrable avec bouton **`Vérifier l'intégrité de la chaîne`**.
