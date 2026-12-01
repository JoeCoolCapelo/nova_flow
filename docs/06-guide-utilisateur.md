# NOVATEC FLOW — Guide Utilisateur (Onboarding rapide)

---

## 1. Espace Stagiaire

1. **Première connexion** : ouvrez le lien d'invitation reçu par email (valable **48 heures**) et définissez un mot de passe d'au moins **12 caractères**.
2. **Créer une demande ou signaler un incident** :
   - Cliquez sur **Nouvelle demande**, choisissez la famille et le type (ex. *Absence*, *Matériel*, *Remboursement*, *Signalement d'incident*).
   - Pour une absence : les jours fériés et week-ends sont automatiquement déduits. Une absence rétroactive est limitée à 3 jours avec justificatif obligatoire.
   - Pour un remboursement : le justificatif (PDF/JPG/PNG ≤ 5 Mo) est obligatoire avant soumission.
   - Pour un incident : cochez **Incident bloquant** si votre travail est interrompu (priorité haute automatique) et joignez une photo (JPG/PNG uniquement ; la géolocalisation EXIF est supprimée automatiquement).
3. **Suivi et réponses** :
   - Si l'Office Manager passe votre demande en **Information demandée**, complétez votre réponse puis cliquez sur **Renvoyer après réponse** (sans réponse sous 7 jours ouvrés, la demande est annulée *sans suite*).
   - Lorsqu'un incident passe à **Résolue**, confirmez la résolution ou rouvrez-le avec un commentaire sous 7 jours ouvrés.
4. **Fin de stage** : après votre date de fin, votre compte passe en **lecture seule** pendant 30 jours avant désactivation.

---

## 2. Espace Office Manager

1. **Accueil d'un stagiaire** : dans **Stagiaires → Créer un stagiaire**, remplissez la fiche. Le compte Stagiaire et l'invitation email sont générés automatiquement, ainsi que les checklists d'arrivée et de sortie.
2. **Traitement des demandes** :
   - Ouvrez **File de traitement → À traiter** et cliquez sur **Prendre en charge** (verrouille le dossier pour éviter tout double traitement).
   - Approuvez, demandez une information (commentaire obligatoire) ou rejetez (commentaire obligatoire).
   - Pour les incidents nécessitant une équipe technique, cliquez sur **Transmettre à un service** (Informatique, Maintenance, Achats) en précisant le contact.
   - Vos propres demandes sont automatiquement routées vers l'Administrateur : vous ne pouvez jamais traiter vos propres demandes.
3. **Suivi matériel, remboursements et sortie** :
   - Sur une demande de prêt matériel approuvée, cliquez sur **Enregistrer restitution matériel** au retour de l'équipement (bloquant pour la clôture du stage).
   - Sur un remboursement approuvé, mettez à jour le statut de paiement (**À payer → Payé**).
   - Avant de clôturer un stage (**Terminé**) puis d'émettre l'attestation, cochez tous les points de la checklist de sortie ; une tâche de révocation des accès est créée automatiquement.

---

## 3. Espace Administrateur

1. **Sécurité d'accès** : la double authentification **TOTP** (Google Authenticator / Authy) est obligatoire dès la première connexion.
2. **Gouvernance des comptes** : créez les comptes Office Manager et Administrateurs dans **Utilisateurs & Rôles**. La plateforme impose toujours au moins **2 Administrateurs actifs** et interdit de modifier votre propre rôle.
3. **Configuration** : gérez les départements, services de traitement, types de demandes (et schémas JSON), jours fériés et paramètres depuis les menus dédiés.
4. **Dérogations & Audit** : vous traitez les demandes de l'Office Manager et pouvez intervenir exceptionnellement sur une demande stagiaire via **Dérogation Admin** (motif obligatoire tracé en audit). Consultez le **Journal d'audit** et lancez la vérification d'intégrité SHA-256 périodiquement.
