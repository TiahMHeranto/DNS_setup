---
name: python-pep8
description: Appliquer PEP 8 aux changements Python, contrôler les critères CIAN et documenter chaque ensemble de modifications de code dans le journal steps/ de Daiky Chatbot.
---

# Code Python et journal des changements

- Pour le Python ajouté ou modifié, appliquer PEP 8. Utiliser quatre espaces par niveau, limiter les lignes de code à 79 caractères et les commentaires ou docstrings à 72 caractères. Regrouper les imports dans l'ordre bibliothèque standard, dépendances tierces, modules locaux. Employer les noms et espacements prévus par PEP 8.
- Vérifier les fichiers Python touchés avec le linter disponible. Si le linter est indisponible, contrôler la syntaxe, relire les lignes modifiées et signaler la limite de la vérification.
- Pour toute modification de code, quel que soit le langage, créer un fichier Markdown à la racine dans `steps/`. Utiliser le prochain numéro disponible, sur deux chiffres au minimum, et un nom descriptif en minuscules séparé par des underscores, par exemple `steps/01_durcir_authentification.md`.
- Documenter le motif, les changements, leurs éventuelles implications de déploiement et les vérifications réellement effectuées. Conserver les étapes existantes.

## Vérification CIAN

Pour chaque changement, vérifier et consigner dans l’étape les contrôles
pertinents et les limites constatées.

- **Confidentialité** — vérifier les droits, le cloisonnement et la
  minimisation des données exposées. Exclure les mots de passe, leurs
  empreintes, les jetons et les cookies des journaux.
- **Intégrité** — vérifier la validation côté serveur, la cohérence des
  transactions et la détection des altérations des traces sensibles.
- **Disponibilité (Availability)** — vérifier le comportement en cas
  d’échec, de redémarrage ou de forte charge, notamment les limites et
  délais des opérations.
- **Non-répudiation** — rattacher les opérations sensibles à une identité
  vérifiée, une date UTC et un résultat. Distinguer les traces internes
  de preuves ancrées ou signées hors du système.

## Retours sur les actions

- Afficher les confirmations d’actions importantes en bas à droite,
  en vert après réussite serveur et en rouge en cas d’échec.
- Pour les modifications et suppressions annulables, actualiser l’écran
  immédiatement, proposer « Annuler » en bas à gauche pendant cinq
  secondes, puis envoyer l’action au serveur. Rétablir l’affichage si
  l’action est annulée ou échoue. Utiliser le mécanisme partagé pour
  conserver la confirmation pendant la navigation.
- Pour une tâche asynchrone, distinguer la demande prise en charge du
  résultat confirmé. N’afficher une réussite qu’après confirmation du
  résultat attendu.
