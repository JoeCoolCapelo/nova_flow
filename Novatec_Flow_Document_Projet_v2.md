# NOVATEC FLOW

**Plateforme de gestion des stagiaires et de leurs demandes internes**

**Document de projet — Version 2.0 (corrigée)**

Novatec Consulting — Kariti & Co-Holdings  
Date : 1er décembre 2026  
Utilisateur principal : Office Manager

---

Cette version remplace la v1.0. Changement structurant : l’Office Manager ne gère que les stagiaires. Le  
produit n’est donc plus une plateforme de demandes pour tous les employés, mais un outil de pilotage des  
stagiaires et de leurs demandes.  

## 1. Ce qui change par rapport à la v1.0

```text
Point                             v1.0                                    v2.0

Population gérée                  Tous les employés                       Stagiaires uniquement

Rôle demandeur                    Employé                                 Stagiaire

Gestion des stagiaires            Exclue                                  Au cœur du produit (fiche, période, suivi)

Traitement des demandes           Office Manager ou Admin                 Office Manager seul ; Admin par dérogation
tracée

Types de demandes                 Congés, achats, matériel…               Tout ce dont un stagiaire a besoin pour son
cursus, y compris signalement de pannes

Statut d’annulation               Absent                                  Ajouté (« Annulée »)

Boucle « information demandée     Non définie                             Transitions explicites
```
»  

```text
Demandes de l’Office Manager      Non prévues                             Traitées par l’Admin

Champs de formulaire              EAV (request_fields / request_values)   JSONB validé par schéma

Stack technique                   4 options                               Une seule, à fixer en cadrage

Planning                          7 à 11 semaines                         12 à 16 semaines avec marge

Règles métier                     Décrites en prose                       Règles de gestion numérotées et testables
(section 8)

Sécurité                          Principes généraux                      Référentiel détaillé : accès, authentification,
fichiers, audit, menaces, données personnelles
(section 9)

Critères de réussite              Qualitatifs                             KPI mesurables
```

Hypothèse à valider : les demandes des autres employés (congés, achats généraux, etc.) sont traitées  
hors de Novatec Flow en v1. Si ce n’est pas le cas, le périmètre doit être rediscuté avant tout  
développement.  

## 2. Présentation du projet

Novatec Flow est une application web interne qui permet à l’Office Manager de gérer l’ensemble du parcours  
administratif des stagiaires : arrivée, demandes, suivi de la période de stage et clôture. Les stagiaires  
soumettent leurs demandes et en suivent l’avancement sans solliciter l’Office Manager.  

Le prototype est une base modulaire et évolutive : l’ajout ultérieur d’un rôle Tuteur, de validations  
multi-niveaux ou d’un module pour les employés ne doit pas imposer de refonte.  

## 3. Contexte et problématique

Les demandes et informations des stagiaires sont dispersées entre messages, emails, papiers et fichiers.  
Conséquences :  

- aucune vue d’ensemble des stagiaires présents, à venir et sortants ;
- délais de traitement impossibles à mesurer ;
- relances manuelles et répétitives ;
- pas d’historique fiable des décisions ;
- documents de stage (convention, attestation) difficiles à retrouver ;
- fins de stage oubliées (attestation non émise, accès non coupés, matériel non restitué).

## 4. Objectifs

```text
Novatec Flow — Document de projet v2.0                                                                                   Page 2
```

1. Centraliser les stagiaires et leurs demandes dans une seule plateforme.
2. Offrir à l’Office Manager un tableau de bord de pilotage.
3. Standardiser le traitement avec des statuts contrôlés.
4. Automatiser notifications et relances.
5. Garantir une traçabilité complète.
6. Sécuriser le cycle de vie du stagiaire, de l’arrivée à la sortie.
7. Poser une architecture évolutive.

## 5. Périmètre

# 5.1 Inclus dans la v1

- Authentification et gestion des rôles.
- Fiche stagiaire : identité, école, dates de début et de fin, tuteur (champ informatif), département, statut
```text
du stage.
```
- Création et suivi des demandes des stagiaires, couvrant tout ce qui concerne leur bon cursus : outils et
```text
accès, matériel, fournitures, espace de travail, formation et encadrement, documents, absences,
déplacements, remboursements.
```
- Signalement de pannes et d’incidents (wifi, ordinateur, imprimante, électricité, climatisation,
```text
mobilier, etc.) avec suivi jusqu’à la résolution.
```
- Transmission aux services compétents (informatique, maintenance, achats) lorsque le traitement ne
```text
relève pas de l’Office Manager.
```
- Traitement par l’Office Manager.
- Commentaires et pièces jointes (types et tailles contrôlés).
- Checklists d’arrivée et de sortie (accès, matériel, convention, attestation).
- Alertes de fin de stage et de convention à renouveler.
- Notifications par email et relances automatiques.
- Tâches de l’Office Manager.
- Recherche, filtres, rapports simples, exports Excel et PDF.
- Journal d’audit.
- Gestion des utilisateurs et des types de demandes par l’Administrateur.

# 5.2 Exclu de la v1

- Pointage, heures d’arrivée et gestion fine des présences (une simple déclaration d’absence passe par une
```text
demande).
```
- Évaluation des stagiaires, gestion pédagogique, relation avec les écoles au-delà du suivi des dates et
```text
documents.
```
- Gestion des employés non stagiaires.
- Rôle Tuteur/Manager et validations multi-niveaux.
- Archivage documentaire avancé.
- Paie, indemnités calculées, comptabilité, facturation.
- Application mobile native, IA, signature électronique certifiée.
- Multi-entreprises, mobile money.

## 6. Utilisateurs et rôles

```text
Novatec Flow — Document de projet v2.0                                                                       Page 3

Rôle                          Responsabilité

Stagiaire                     Créer, suivre, modifier (tant que non traitée) et annuler ses demandes ; signaler une panne ;
confirmer la résolution ou rouvrir un incident ; consulter sa fiche et ses documents.

Office Manager                Gérer les fiches stagiaires, traiter les demandes (approuver, rejeter, demander une information),
relancer, clôturer, gérer ses tâches, consulter rapports et audit.

Administrateur                Gérer comptes, rôles, types de demandes, paramètres ; consulter l’audit ; traiter les demandes de
l’Office Manager ; intervenir par dérogation tracée.
```

#### Matrice des droits

```text
Fonctionnalité                                  Stagiaire         Office Manager                Admin

Créer une demande                               Oui               Oui (traitée par l’Admin)     Oui

Voir ses demandes                               Oui               Oui                           Oui

Voir toutes les demandes des stagiaires         Non               Oui                           Lecture seule

Traiter / approuver / rejeter                   Non               Oui (hors ses propres         Uniquement les demandes de
demandes)                     l’OM, ou par dérogation motivée

Relancer / clôturer                             Non               Oui                           Oui

Transmettre à un service (IT,                   Non               Oui                           Oui
```
maintenance, achats)  

```text
Confirmer ou rouvrir un incident résolu         Oui (ses          Oui                           Oui
incidents)

Créer et modifier une fiche stagiaire           Non               Oui                           Oui

Voir sa propre fiche                            Oui               Oui                           Oui

Gérer les tâches                                Non               Oui                           Lecture seule

Consulter les rapports                          Non               Oui                           Oui

Consulter le journal d’audit                    Non               Lecture de ses propres        Oui
actions

Gérer utilisateurs et rôles                     Non               Non                           Oui

Gérer types de demandes, services et            Non               Non                           Oui
```
paramètres  

#### Règles de séparation des pouvoirs

- Personne ne peut traiter sa propre demande.
- Une dérogation de l’Admin exige un motif obligatoire, journalisé et notifié à l’Office Manager.
- L’Admin n’est pas un second circuit de validation : son rôle normal est l’administration.

## 7. Spécifications fonctionnelles

# 7.1 Fiche stagiaire

Champs : nom, prénom, email, téléphone, école ou université, filière, département d’affectation, tuteur  
(texte ou lien vers un utilisateur), date de début, date de fin prévue, statut du stage.  

Statuts du stage : À venir, puis En cours, puis Terminé. Sortie anticipée possible avec motif.  

#### Règles

- La création de la fiche déclenche la création du compte stagiaire (invitation par email, mot de passe défini
```text
par l’intéressé).

Novatec Flow — Document de projet v2.0                                                                                         Page 4
```

- À la date de fin, le compte passe en lecture seule puis est désactivé après un délai paramétrable (par
```text
défaut 30 jours).
```
- Les données sont conservées selon la politique de rétention (section 13).

# 7.2 Checklists d’arrivée et de sortie

- Arrivée : convention reçue, accès créés, matériel remis, règlement intérieur signé.
- Sortie : matériel restitué, accès coupés, attestation de stage émise, dossier clôturé.
- Chaque point est coché par l’Office Manager (date et auteur enregistrés) et peut générer une tâche.

# 7.3 Demandes des stagiaires

Le catalogue couvre tout ce dont un stagiaire peut avoir besoin pour le bon déroulement de son stage. Il est  
configurable par l’Admin : un nouveau type peut être ajouté sans développement.  

```text
Famille                 Type                              Champs spécifiques

Cursus et               Outils, logiciels et accès        Outil ou logiciel demandé, accès (compte, VPN, dossier partagé,
encadrement                                               plateforme), usage prévu, date souhaitée, urgence

Formation et encadrement          Sujet, besoin (formation, ressource, rendez-vous avec le tuteur,
mentorat), disponibilités, motif

Document administratif            Attestation, convention, lettre de recommandation, autre ;
motif, urgence

Changement (dates, affectation,   Nature du changement, date souhaitée, motif
mission)

Matériel et             Matériel                          Type d’équipement, quantité, motif, urgence, durée du prêt
```
environnement  

```text
Fournitures / achat               Objet, quantité, coût estimé, justification

Espace de travail                 Poste, bureau, salle de réunion, badge ou clé, dates, motif

Incidents               Signalement de panne ou           Catégorie (réseau et wifi, ordinateur, imprimante, électricité,
d’incident                        climatisation, mobilier, sanitaires, accès et sécurité, autre), lieu,
description, impact bloquant (oui ou non), photo facultative

Vie du stage            Absence / autorisation            Date de début, date de fin, durée, motif, justificatif facultatif

Déplacement                       Destination, dates, transport, budget estimé

Remboursement de frais            Montant, catégorie, date, justificatif

Autre                             Objet et description
```

Chaque demande possède : numéro unique (REQ-2026-0001), stagiaire, département, priorité (normale,  
haute, urgente), description, statut, pièces jointes facultatives, historique.  

Les champs spécifiques sont stockés en JSONB, validés par un schéma propre à chaque type (configurable  
par l’Admin). Cela évite le modèle EAV, plus lourd pour les rapports.  

#### Règles propres aux incidents

- Un incident déclaré bloquant (par exemple wifi ou poste hors service) passe automatiquement en priorité
```text
haute.
```
- Le stagiaire peut joindre une photo et indiquer le lieu pour accélérer le diagnostic.
- Les incidents similaires (même lieu et même catégorie) sont rapprochés pour repérer les pannes
```text
récurrentes ou collectives.
```
- Chaque type est rattaché à un service de traitement par défaut (Office Manager, informatique,
```text
maintenance, achats), modifiable par l’Admin.

Novatec Flow — Document de projet v2.0                                                                                    Page 5
```

# 7.4 Workflow

Statuts des demandes : Brouillon, Soumise, En cours de traitement, Information demandée, Approuvée,  
Rejetée, Annulée, Clôturée.  

Statuts supplémentaires pour les incidents : Transmise (à un service compétent) et Résolue (en attente  
de confirmation du stagiaire).  

#### Transitions autorisées

```text
De                                    Vers                            Par

Brouillon                             Soumise                         Stagiaire

Brouillon                             Annulée                         Stagiaire

Soumise                               En cours de traitement          Office Manager (prise en charge)

Soumise                               Annulée                         Stagiaire

En cours de traitement                Approuvée / Rejetée             Office Manager

En cours de traitement                Information demandée            Office Manager

Information demandée                  Soumise (après réponse)         Stagiaire

Information demandée                  Annulée                         Stagiaire

Approuvée / Rejetée                   Clôturée                        Office Manager

Approuvée                             Annulée                         Office Manager, avec motif (ex. annulation par
le stagiaire après décision)
```

#### Circuit des incidents

```text
De                                           Vers                           Par

Soumise                                      En cours de traitement         Office Manager (prise en charge)

En cours de traitement                       Transmise                      Office Manager (service et contact
renseignés)

En cours de traitement ou Transmise          Résolue                        Office Manager

Résolue                                      Clôturée                       Stagiaire (confirmation) ou Office Manager
après 7 jours sans réponse

Résolue                                      En cours de traitement         Stagiaire, dans les 7 jours, avec
(réouverture)                  commentaire
```

#### Règles

- Rejet et demande d’information : commentaire obligatoire.
- Le stagiaire ne modifie sa demande qu’en Brouillon, Soumise (avant prise en charge) ou Information
```text
demandée.
```
- Une demande Clôturée ou Annulée est figée.
- Chaque transition est horodatée dans l’historique.
- Les transitions sont décrites dans une table déclarative (de, vers, rôle autorisé, condition), pas dans un
```text
moteur générique. Cela suffit pour ajouter le rôle Tuteur plus tard.
```
- Les demandes de l’Office Manager sont routées automatiquement vers l’Admin.

# 7.5 Tâches de l’Office Manager

- Création, modification, suppression logique.
- Titre, description, échéance, priorité, rappel avant échéance.
- Statuts : à faire, en cours, terminée, bloquée.
- Liens facultatifs vers une demande ou un stagiaire.

```text
Novatec Flow — Document de projet v2.0                                                                            Page 6
```

- Génération automatique de tâches depuis les checklists et les alertes de fin de stage.

# 7.6 Notifications et relances

```text
Événement                                       Destinataire               Règle par défaut (paramétrable)

Nouvelle demande soumise                        Office Manager             Immédiate

Décision prise                                  Stagiaire                  Immédiate

Information demandée                            Stagiaire                  Immédiate, relance à J+2 puis J+5

Demande « Soumise » non prise en charge         Office Manager             Relance à J+2 ouvrés, puis escalade à l’Admin à J+5

Demande « En cours » sans action                Office Manager             Relance à J+5 ouvrés

Incident bloquant non pris en charge            Office Manager, puis       Relance après 2 heures ouvrées, escalade à l’Admin
Admin                      après 4 heures ouvrées

Incident transmis sans retour du service        Office Manager             Relance à J+2 ouvrés

Incident résolu                                 Stagiaire                  Immédiate, demande de confirmation ; rappel à J+3

Tâche proche de l’échéance                      Office Manager             J-2 et jour J

Fin de stage proche                             Office Manager             J-30 et J-7

Convention à renouveler                         Office Manager             J-15
```

Les relances sont limitées à 3 par événement. Les jours ouvrés tiennent compte d’un calendrier de jours  
fériés configurable. Canal v1 : email. WhatsApp reste une évolution.  

# 7.7 Recherche, rapports et audit

- Filtres : type, statut, stagiaire, département, école, période de stage, priorité, mot-clé.
- Rapports : stagiaires présents, arrivées et sorties à venir, demandes par type, statut, département, délai
```text
moyen de traitement, demandes en retard, charge de l’Office Manager, incidents par catégorie, temps
moyen de résolution, pannes récurrentes par lieu.
```
- Exports Excel et PDF.
- Journal d’audit : utilisateur, action, date, entité, ancien et nouveau statut, adresse IP.

## 8. Règles de gestion

Chaque règle est numérotée pour pouvoir être testée, tracée dans les user stories et appliquée côté  
serveur. Aucune règle ne repose sur l’interface seule. Les valeurs entre parenthèses sont des défauts  
paramétrables par l’Admin.  

# 8.1 Comptes et cycle de vie du stagiaire

```text
Réf.         Règle

RG-01        Un compte stagiaire n’existe que s’il est rattaché à une fiche stagiaire. L’email est unique dans toute la
plateforme.

RG-02        Un stagiaire ne voit que ses propres demandes, sa fiche, ses documents et ses notifications.

RG-03        Le compte est actif de la date de début à la date de fin. Il passe ensuite en lecture seule (30 jours), puis il est
désactivé. Aucune suppression physique : les données suivent la politique de rétention.

RG-04        Toute modification des dates de stage (prolongation, sortie anticipée) exige un motif, est réservée à l’Office
Manager ou à l’Admin et est journalisée.

RG-05        Seul l’Admin crée un compte, modifie un rôle ou désactive un compte. Il ne peut pas modifier son propre rôle. Il
doit toujours rester au moins deux Admins actifs.

RG-06        Un stagiaire ne peut pas passer à « Terminé » tant que la checklist de sortie n’est pas complète, sauf dérogation
motivée et tracée.

Novatec Flow — Document de projet v2.0                                                                                         Page 7

Réf.        Règle

RG-07       L’attestation de stage n’est émise que pour un stage terminé, avec le matériel restitué. La fin de stage génère
automatiquement la tâche de révocation des accès.
```

# 8.2 Demandes : création, modification, décision

```text
Réf.        Règle

RG-10       Le numéro de demande est séquentiel, unique et jamais réutilisé, même si la demande est annulée.

RG-11       Un brouillon n’est visible que de son auteur, supprimable, et exclu des rapports. Maximum 20 brouillons et 10
soumissions par jour et par stagiaire.

RG-12       Après soumission, le contenu est figé. Il redevient modifiable uniquement à l’état « Information demandée ».
Chaque modification conserve l’ancienne valeur dans l’historique.

RG-13       Personne ne peut décider de sa propre demande. Les demandes de l’Office Manager sont routées vers l’Admin,
vérifié côté serveur.

RG-14       Une demande ne peut être traitée que par la personne qui l’a prise en charge. L’Admin peut la reprendre par
dérogation motivée. Un verrou empêche le double traitement simultané.

RG-15       Une décision (approuvée ou rejetée) est définitive. Seule une annulation motivée par l’Office Manager peut
l’infirmer, sans effacer la décision d’origine.

RG-16       Rejet et demande d’information exigent un commentaire obligatoire visible du stagiaire.

RG-17       Le stagiaire peut annuler tant qu’aucune décision n’est prise. Après décision, l’annulation passe par l’Office
Manager.

RG-18       Une demande « Information demandée » sans réponse après 7 jours ouvrés, malgré les relances, est annulée
automatiquement avec le motif « sans suite ».

RG-19       Une demande identique (même type, mêmes dates ou même objet) déjà active déclenche un avertissement
avant soumission.

RG-20       Les commentaires ne sont pas modifiables. Une correction passe par un nouveau commentaire. Les notes
internes sont visibles uniquement de l’Office Manager et de l’Admin.
```

# 8.3 Règles par type de demande

```text
Réf.        Règle

RG-30       Absence : date de fin supérieure ou égale à la date de début, dates comprises dans la période de stage, durée
calculée en jours ouvrés (jours fériés exclus). Chevauchement avec une absence approuvée refusé. Absence
rétroactive limitée à 3 jours et avec justificatif.

RG-31       Remboursement et achat : montant strictement positif, devise unique, justificatif obligatoire pour un
remboursement. Au-dessus d’un seuil paramétrable, l’Admin confirme la décision (option à valider, voir
décisions).

RG-32       Le paiement d’un remboursement est suivi à part du statut de la demande : à payer, payé, date de paiement.
Une demande approuvée mais non payée reste visible dans un rapport dédié.

RG-33       Matériel prêté : la restitution est suivie avec une date de retour. Un matériel non restitué bloque la clôture du
stage (RG-06).

RG-34       Outils et accès : tout accès accordé a une date d’expiration, au plus tard la fin du stage. La révocation est
tracée.

RG-35       Incident déclaré bloquant : priorité haute automatique. Seuls l’Office Manager et l’Admin peuvent la baisser,
avec motif.

RG-36       Transmission d’un incident : service, contact et date obligatoires. Sans retour du service, relance puis escalade.

RG-37       Un incident ne peut être résolu sans commentaire de résolution. Le stagiaire confirme ou rouvre sous 7 jours ;
sans réponse, clôture automatique.

RG-38       Seules les photos sont acceptées sur un incident. Les métadonnées de localisation sont supprimées à l’envoi.

Novatec Flow — Document de projet v2.0                                                                                        Page 8
```

# 8.4 Relances et délais

```text
Réf.        Règle

RG-40       Les délais se comptent en jours ouvrés, selon le calendrier de jours fériés configuré. Les emails de relance
partent entre 8 h et 18 h.

RG-41       Maximum 3 relances par événement. Elles s’arrêtent dès qu’une action est enregistrée.

RG-42       Une demande « Soumise » non prise en charge est escaladée à l’Admin au-delà du délai. Une absence prolongée
de l’Office Manager est couverte par l’Admin, par dérogation tracée.
```

## 9. Sécurité

La sécurité est conçue autour d’un principe : ne jamais faire confiance au client. Interface, rôle affiché ou  
champ caché ne comptent pas, seul le serveur décide.  

# 9.1 Contrôle d’accès

- Refus par défaut : tout endpoint exige une permission explicite.
- Trois contrôles à chaque appel : le rôle (RBAC), la propriété (un stagiaire n’accède qu’à ses objets) et
```text
l’état (la transition est-elle autorisée à ce statut et pour ce rôle).
```
- Pas d’identifiant devinable : les URL et l’API utilisent des UUID, jamais le numéro séquentiel. Cela
```text
bloque l’énumération des demandes.
```
- Pas de modification en masse : une liste blanche de champs modifiables par rôle. Le rôle et le statut
```text
ne sont jamais acceptés tels quels depuis le client.
```
- Séparation des pouvoirs : RG-13 et RG-14 appliquées côté serveur. L’Admin ne peut pas modifier le
```text
journal d’audit.
```
- Tests négatifs obligatoires : une suite automatisée vérifie, pour chaque endpoint, que chaque rôle non
```text
autorisé reçoit un refus. Elle bloque la mise en production en cas d’échec.
```

# 9.2 Authentification et sessions

- Mots de passe : argon2id, 12 caractères minimum, refus des mots de passe courants ou déjà compromis,
```text
changement obligatoire à la première connexion.
```
- Invitation et réinitialisation : lien à usage unique (48 h pour l’invitation, 30 minutes pour la
```text
réinitialisation). La réponse est identique que l’email existe ou non, pour empêcher la découverte des
comptes.
```
- Protection contre le brute force : limitation de débit par IP et par compte, verrouillage progressif après 5
```text
échecs, alerte à l’Admin.
```
- MFA obligatoire pour l’Office Manager et l’Admin (application TOTP). Le SSO Google ou Microsoft
```text
reste à évaluer.
```
- Sessions : jeton d’accès de 15 minutes, jeton de rafraîchissement rotatif de 7 jours, révocable. Cookies
```text
httpOnly, Secure, SameSite strict, protection CSRF. Déconnexion automatique après 30 minutes
d’inactivité.
```
- La désactivation d’un compte et le changement de mot de passe révoquent immédiatement toutes les
```text
sessions.
```

# 9.3 Données et fichiers

- TLS 1.2 minimum partout avec HSTS. Chiffrement au repos de la base, des sauvegardes et du stockage de
```text
fichiers.
```
- Minimisation : seules les données utiles sont collectées. Les justificatifs (notamment médicaux) sont
```text
accessibles uniquement à l’Office Manager, à l’Admin et au stagiaire concerné, et leur consultation est

Novatec Flow — Document de projet v2.0                                                                                      Page 9

journalisée.
```
- Fichiers : type vérifié par signature et pas seulement par extension, taille limitée (5 Mo), nom aléatoire,
```text
analyse antivirus, stockage hors du serveur web, aucune exécution possible.
```
- Téléchargement par URL signée de 5 minutes, générée seulement après contrôle des droits.
- Secrets (clés, mots de passe de base) dans un coffre ou des variables protégées, jamais dans le code.
```text
Analyse automatique des secrets en CI.
```
- Exports Excel et CSV protégés contre l’injection de formules : les cellules commençant par =, +, - ou @
```text
sont neutralisées.
```

# 9.4 Sécurité applicative

- Validation serveur de toutes les entrées par schéma, y compris le JSONB des champs de demande.
- Requêtes paramétrées (pas d’injection SQL), échappement systématique en sortie (XSS), politique CSP
```text
stricte et en-têtes de sécurité, CORS restreint.
```
- Pagination bornée, taille de requête limitée, quotas par utilisateur (RG-11).
- Dépendances : analyse automatique des vulnérabilités et mises à jour régulières. Analyse statique du
```text
code en CI. Images Docker minimales.
```
- Aucune donnée réelle dans les environnements de développement et de test (données anonymisées).
```text
Accès à la production restreint et tracé.
```

# 9.5 Journal d’audit

- Événements journalisés : connexions réussies et échouées, déconnexions, changements de mot de
```text
passe et de MFA, création ou modification d’utilisateur, changements de rôle, toute transition de statut,
dérogations de l’Admin, consultation de justificatifs, exports, modification des paramètres, accès refusés.
```
- Contenu : utilisateur, action, entité, ancienne et nouvelle valeur, horodatage serveur en UTC, adresse IP.
```text
Jamais de mot de passe, de jeton ou de contenu sensible.
```
- Immuabilité : compte de base de données en insertion seule, chaînage de hash entre les lignes et
```text
export périodique vers un stockage séparé. Une modification est détectable.
```
- Alertes : échecs de connexion répétés, dérogation de l’Admin, changement de rôle, export volumineux,
```text
pic d’accès refusés.
```
- Revue mensuelle des dérogations et des comptes actifs par un responsable désigné.

# 9.6 Menaces principales et réponses

```text
Menace                                                           Mesure

Un stagiaire consulte la demande d’un autre en changeant         Contrôle de propriété, UUID, tests négatifs
```
l’identifiant (IDOR)  

```text
Élévation de privilèges en modifiant le rôle ou le statut dans   Liste blanche de champs, rôle jamais lu depuis le client,
la requête                                                       contrôle de transition

L’Office Manager approuve sa propre demande                      RG-13 appliquée côté serveur, routage vers l’Admin

Abus de dérogation par l’Admin                                   Motif obligatoire, notification à l’Office Manager, alerte, revue
mensuelle

Compte d’ancien stagiaire resté actif                            Désactivation automatique à la fin du stage, revue
trimestrielle des comptes

Fuite de justificatifs                                           Chiffrement, accès restreint, URL signées courtes,
consultation journalisée

Faux emails de relance (phishing)                                SPF, DKIM, DMARC ; emails sans pièce jointe ni demande de
mot de passe

Falsification de l’historique                                    Audit en insertion seule avec chaînage de hash

Novatec Flow — Document de projet v2.0                                                                                      Page 10

Menace                                                             Mesure

Spam de demandes ou déni de service                                Limitation de débit, quotas, taille de requête bornée

Injection via les champs libres ou les fichiers                    Validation par schéma, échappement, contrôle du type réel
des fichiers, antivirus

Perte de données                                                   Sauvegardes chiffrées quotidiennes, test de restauration
trimestriel
```

# 9.7 Données personnelles et conformité

- Cartographie des données collectées, finalité et durée de conservation pour chacune, validées avec la
```text
réglementation locale.
```
- Information claire des stagiaires sur l’usage de leurs données. Si un stagiaire est mineur, accord du
```text
représentant légal selon la loi applicable.
```
- Procédures pour l’accès, la rectification et la suppression des données à la demande de l’intéressé.
- Anonymisation ou suppression à l’expiration de la durée de conservation.
- Procédure de réponse à un incident de sécurité : détection, confinement, notification dans le délai légal,
```text
retour d’expérience.
```
- Revue de sécurité et tests d’intrusion de base avant la mise en production.

## 10. Écrans du prototype

```text
Catégorie                    Écrans

Communs                      Connexion, réinitialisation du mot de passe, layout principal

Stagiaire                    Tableau de bord, mes demandes, nouvelle demande, détail de demande, ma fiche

Office Manager               Tableau de bord, liste des stagiaires, fiche stagiaire (avec checklists), file de traitement, détail et
traitement d’une demande, tâches, rapports

Administrateur               Tableau de bord, gestion des utilisateurs, formulaire utilisateur, types de demandes,
configuration d’un type, services de traitement, paramètres, journal d’audit

Transverses                  Centre de notifications, profil utilisateur
```

Total : 25 écrans. Le formulaire de nouvelle demande intègre le signalement de panne (choix du type, lieu,  
photo, impact bloquant).  

Les 13 écrans prioritaires du prototype : connexion, layout, tableau de bord stagiaire, mes demandes,  
nouvelle demande, détail côté stagiaire, tableau de bord Office Manager, liste des stagiaires, fiche stagiaire,  
file de traitement, détail et traitement d’une demande, gestion des utilisateurs, journal d’audit.  

## 11. Architecture technique

```text
Élément                    Décision

Interface                  Application web responsive, Next.js ou React avec TypeScript

Backend                    Une seule stack à choisir en cadrage, selon les compétences réelles de l’équipe
(recommandation par défaut : NestJS, pour partager TypeScript avec le front)

Base de données            PostgreSQL, JSONB pour les champs spécifiques

Authentification           Cookies httpOnly avec jeton court et refresh token révocable ; MFA obligatoire pour Office Manager
et Admin ; SSO (Google, Microsoft) à évaluer ; verrouillage progressif après échecs répétés (section
9.2)

Autorisations              RBAC contrôlé côté serveur sur chaque endpoint, tests dédiés

Workflow                   Table de transitions déclarative

Novatec Flow — Document de projet v2.0                                                                                        Page 11

Élément                   Décision

Notifications             SMTP avec SPF, DKIM et DMARC configurés ; file de tâches asynchrone avec reprises

Fichiers                  Stockage S3-compatible ou MinIO ; types et tailles limités (ex. PDF, JPG, PNG, 5 Mo) ; contrôle
antivirus ; URL signées à durée limitée

Audit                     Table append-only, droits SQL en insertion seule pour l’application, chaînage de hash optionnel

Qualité                   Tests unitaires, intégration et E2E dès la phase 2 ; CI/CD

Déploiement               Docker ; environnements développement, test, production

Observabilité             Logs applicatifs structurés, supervision et alertes de base
```

Principes : architecture modulaire (identité, stagiaires, demandes, workflow, tâches, notifications, audit,  
reporting) ; sécurité dès la conception ; API versionnée et documentée.  

## 12. Modèle de données principal

```text
Table                                          Contenu

users, roles                                   Comptes et rôles

departments                                    Départements

intern_profiles                                Fiche stagiaire : école, filière, dates, tuteur, statut du stage

checklist_templates, checklist_items           Modèles et points des checklists d’arrivée et de sortie

request_types                                  Types de demandes, famille, schéma JSON des champs, service par défaut

service_teams                                  Services de traitement (Office Manager, informatique, maintenance, achats) et
contacts

request_assignments                            Transmission d’une demande à un service, date et retour

requests                                       Demandes, avec colonne data en JSONB

request_status_history                         Historique des transitions

workflow_transitions                           Transitions autorisées (de, vers, rôle, condition)

comments, attachments                          Commentaires et pièces jointes

tasks                                          Tâches de l’Office Manager

notifications, reminder_rules                  Notifications et règles de relance

audit_logs                                     Journal append-only

holidays, settings                             Jours fériés et paramètres
```

## 13. Exigences non fonctionnelles

Volume de référence à confirmer : 10 à 100 stagiaires actifs, 1 Office Manager, 1 à 2 Admins, environ 50  
à 300 demandes par mois.  

- Performance : pages principales en moins de 2 secondes au 95e centile pour ce volume.
- Disponibilité : sauvegarde quotidienne chiffrée ; RPO de 24 h, RTO de 4 h ; test de restauration
```text
trimestriel.
```
- Sécurité : mots de passe hachés (argon2 ou bcrypt), sessions expirantes, contrôle d’accès sur chaque
```text
endpoint, journalisation des actions sensibles.
```
- Protection des données : les stagiaires peuvent être mineurs ou fournir des justificatifs médicaux.
```text
Définir les données collectées, la durée de conservation (ex. 5 ans après la fin du stage, à valider avec la
réglementation locale), l’accès restreint aux justificatifs et la procédure de suppression. L’adresse IP du
journal est une donnée personnelle.
```
- Ergonomie : interface simple, responsive, utilisable sur mobile.

```text
Novatec Flow — Document de projet v2.0                                                                                       Page 12
```

- Langue et temps : français uniquement en v1, fuseau horaire unique, textes externalisés pour une
```text
traduction future.
```
- Accessibilité : contrastes et navigation clavier de base.
- Maintenabilité : code documenté et testé, couverture minimale sur les règles de permissions et de
```text
workflow.
```

## 14. Plan de réalisation

Hypothèse : équipe de 2 à 3 développeurs, un référent produit disponible côté Office Manager.  

```text
Phase                     Contenu                                                                       Durée
```

## 1. Cadrage                Validation du périmètre, diagramme d’états final, choix de la stack,          1 à 2 semaines

```text
volumes, politique de données, maquettes
```

## 2. Fondation              Architecture, base de données, authentification et MFA, rôles, CI/CD, suite   2 semaines

```text
de tests négatifs de permissions
```

## 3. Cœur métier            Fiche stagiaire, catalogue de demandes, workflow demandes et incidents,       3 à 4 semaines

```text
commentaires, pièces jointes, audit
```

## 4. Pilotage               Tableaux de bord, checklists, tâches, filtres, rapports, notifications et     3 semaines

```text
relances
```

## 5. Administration         Utilisateurs, types de demandes, services de traitement, paramètres           1 à 2 semaines

## 6. Recette et pilote      Tests, revue de sécurité et tests d’intrusion de base, corrections, pilote    2 semaines

```text
avec quelques stagiaires, documentation, démonstration
```

Total : 12 à 16 semaines, marge de 20 à 30 % incluse. Les tests sont continus à partir de la phase 2.  

## 15. Risques et mesures

```text
Risque                                               Mesure

Extension du périmètre (employés, pointage,          Backlog d’évolutions ; toute demande hors périmètre passe par arbitrage
```
évaluations)  

```text
Chevauchement avec d’autres projets                  Périmètre stagiaires figé ; points de synchronisation avec les équipes
concernées

Dépendance à une seule personne                      Délégation temporaire à l’Admin, tracée ; documentation des procédures

Faible adoption par les stagiaires ou l’Office       Implication de l’Office Manager dès les maquettes ; pilote ; onboarding en
Manager                                              une page

Incidents techniques hors compétence de              Transmission formalisée aux services compétents, suivi du retour,
l’Office Manager                                     escalade automatique

Catalogue de demandes trop large ou mal tenu         Familles de types, gouvernance par l’Admin, revue trimestrielle des types
peu utilisés

Workflow trop rigide                                 Table de transitions modifiable et testée

Failles de sécurité                                  Permissions côté serveur, tests dédiés, revue avant mise en production

Données personnelles de stagiaires,                  Politique de rétention, accès restreint, consentement et information
```
éventuellement mineurs  

```text
Emails en spam                                       SPF, DKIM, DMARC, expéditeur dédié

Planning sous-estimé                                 Marge de 20 à 30 %, priorisation des 13 écrans

Stack non maîtrisée                                  Choix en phase 1 selon les compétences réelles
```

## 16. Critères de réussite

```text
Novatec Flow — Document de projet v2.0                                                                                       Page 13
```

#### Fonctionnels

- Les trois rôles ont des droits strictement séparés et testés.
- Toute demande a un historique complet et un statut clair.
- Démonstration réussie avec trois scénarios réels : absence, matériel, remboursement de frais, plus un
```text
parcours complet d’arrivée et de sortie d’un stagiaire.
```

#### Mesurables (à fixer avec l’Office Manager après un mois d’usage pilote)

- Au moins 90 % des demandes des stagiaires passent par l’outil.
- Délai moyen de traitement réduit d’au moins 30 % par rapport à la situation actuelle (à mesurer avant le
```text
lancement).
```
- Moins de 5 % de demandes traitées hors délai.
- 100 % des fins de stage avec checklist de sortie complète.
- Temps moyen de résolution des incidents bloquants inférieur à 1 jour ouvré.
- Moins de 10 % d’incidents rouverts après résolution.
- Temps administratif de l’Office Manager réduit d’au moins 25 % (déclaratif).
- Note de satisfaction des stagiaires d’au moins 4 sur 5.

## 17. Évolutions futures

- Rôle Tuteur avec validation multi-niveaux.
- Extension aux autres employés.
- Pointage et présences.
- Intégration avec un outil de ticketing informatique existant.
- Base de connaissances et FAQ pour réduire les demandes récurrentes.
- Délégation et escalade automatiques.
- Notifications WhatsApp.
- Formulaires entièrement dynamiques.
- Génération automatique d’attestations de stage en PDF.
- Intégrations avec d’autres modules Novatec/Kariti.
- Application mobile.

## 18. Décisions à prendre avant le démarrage

1. Confirmer que les demandes des employés non stagiaires sont hors périmètre.
2. Identifier les services destinataires des incidents (informatique, maintenance, achats) et leurs contacts.
3. Valider avec l’Office Manager le catalogue initial de types de demandes.
4. Choisir la stack backend.
5. Fixer le volume cible et la taille de l’équipe.
6. Valider la durée de conservation des données avec la réglementation locale.
7. Confirmer le MFA obligatoire pour l’Office Manager et l’Admin, et décider d’un éventuel SSO.
8. Décider du seuil de montant au-delà duquel l’Admin confirme une décision financière (RG-31), ou de son
```text
absence en v1.
```
9. Valider les délais de relance par défaut avec l’Office Manager.

```text
Novatec Flow — Document de projet v2.0                                                                     Page 14
```

---

*Conversion du PDF en Markdown. Les tableaux sont conservés en blocs de texte alignés pour préserver leurs colonnes et leur contenu.*
