# Rapport Académique — Système de Gestion Universitaire

## Plateforme Odoo de gestion des Masters, Diplômes et Services Administratifs

**Version du document :** 1.0
**Date :** Septembre 2026
**Contexte :** Projet pédagogique — Mémoire de fin d'études

---

## Table des matières

1. Introduction générale
2. Méthodologie d'analyse
3. Présentation de l'environnement technique
4. Architecture générale de l'application
5. Module I — `gestion_des_masters` (cœur du système)
   5.1. Configuration académique et référentiels
   5.2. Gestion des candidats
   5.3. Gestion des diplômes (DCA / Master / DCESS)
   5.4. Rendu PDF du diplôme
   5.5. Formation Diplôme Universitaire (DU)
   5.6. Emploi du temps et présence
   5.7. Service Ressources Humaines
   5.8. Service économique
   5.9. Tableau de bord, statistiques et alertes
   5.10. Sécurité et contrôle d'accès
   5.11. Interface utilisateur et composants front-end
6. Module II — `enhanced_document_management`
7. Module III — `odoo_backup_manager`
8. Discussion technique — Rendu du diplôme PDF
9. Synthèse des fonctionnalités validées
10. Conclusion et perspectives

---

## 1. Introduction générale

### 1.1. Contexte

La gestion administrative et pédagogique d'une institution universitaire repose sur un ensemble de processus métier complexes : admission des candidats, suivi des cycles de formation, délivrance des diplômes, planification des enseignements, gestion des enseignants et traitement des interventions économiques.

Historiquement, ces processus sont assurés par des outils hétérogènes (tableurs, documents papier, bases de données isolées), ce qui entraîne une dispersion de l'information, des risques d'erreur et une faible traçabilité.

Le présent projet vise à concevoir et à mettre en œuvre un système d'information unifié, bâti sur la plateforme Odoo, afin de centraliser l'ensemble de ces processus au sein d'une application cohérente et extensible.

### 1.2. Objectifs

Les objectifs principaux du projet sont les suivants :

- **Centraliser** la gestion des données académiques de référence (années, semestres, filières, modules, enseignants, salles).
- **Automatiser** le workflow d'admission des candidats et la génération des diplômes.
- **Garantir** l'intégrité et la traçabilité des diplômes délivrés (DCA, Master, DCESS), y compris dans leur version bilingue français / arabe.
- **Planifier** l'emploi du temps et le suivi des présences.
- **Piloter** la dimension économique des enseignements (interventions, paiements, remplacements).
- **Sécuriser** les données par un mécanisme de sauvegarde et de restauration intégré.
- **Offrir** une gestion documentaire avancée pour le classement, le partage et l'archivage des pièces.

### 1.3. Portée du rapport

Ce rapport présente une analyse détaillée des fonctionnalités de l'application, module par module, en s'appuyant sur l'inspection directe du code source. Il décrit l'architecture, les modèles de données, les workflows métier, les mécanismes de sécurité et les choix techniques retenus.

---

## 2. Méthodologie d'analyse

L'analyse a été conduite selon une démarche d'inspection statique du code source :

1. **Cartographie** des modules Odoo présents dans le dossier `addons/`.
2. **Lecture** des fichiers `__manifest__.py` afin d'identifier les dépendances, les fichiers de données, les vues, les rapports et les assets de chaque module.
3. **Examen** des modèles Python (`models/`) pour comprendre les entités métier, leurs relations et leurs méthodes.
4. **Examen** des vues XML (`views/`, `reports/`) pour décrire l'interface et les documents générés.
5. **Examen** des fichiers de sécurité (`security/`) pour les groupes et les droits d'accès.
6. **Vérification** du rendu PDF du diplôme par analyse programmatique (pdfplumber) et rendu visuel.

Cette démarche garantit que le rapport reflète fidèlement l'état réel du code et non une vision théorique.

---

## 3. Présentation de l'environnement technique

### 3.1. Plateforme

L'application est développée sur **Odoo** (framework ERP modulaire en Python), dans sa version 19 pour les modules documentaires et de sauvegarde.

### 3.2. Architecture d'exécution

Le projet s'exécute dans un environnement conteneurisé via **Docker Compose**, avec :

- un conteneur `odoo` hébergeant l'application et le moteur de rendu PDF **wkhtmltopdf** ;
- une base de données PostgreSQL.

### 3.3. Technologies mobilisées

| Couche | Technologie |
|---|---|
| Framework | Odoo (Python, ORM propriétaire) |
| Vues | XML (form, tree, kanban, calendar, pivot) |
| Front-end | JavaScript (OWL), SCSS, composants personnalisés |
| Rendu PDF | wkhtmltopdf + templates HTML/CSS |
| Analyse PDF | pdfplumber (Python) |
| Conteneurisation | Docker Compose |
| Dépendances externes | BeautifulSoup, linkpreview |

### 3.4. Modules constitutifs

Trois modules Odoo composent l'application :

| Module | Rôle | Version |
|---|---|---|
| `gestion_des_masters` | Cœur académique et administratif | 1.0.0 |
| `enhanced_document_management` | Gestion documentaire avancée | 19.0.1.0.0 |
| `odoo_backup_manager` | Sauvegarde et restauration | 19.0.1.0.0 |

---

## 4. Architecture générale de l'application

L'application est organisée en **services métier** transverses, chacun couvrant un domaine fonctionnel précis :

### 4.1. Service Master
Gestion académique et administrative : candidats, diplômes, emploi du temps, enseignants, filières, documents, rapports.

### 4.2. Service Économique
Conflits, remplacements, paiements, tableau des interventions.

### 4.3. Service Ressources Humaines
Enseignants, personnels, échelles, échelons, méthodes de recrutement.

### 4.4. Service Documents
Gestion documentaire avancée : espaces de travail, partage, corbeille, portail.

### 4.5. Service Sauvegarde
Sauvegarde manuelle et automatique, restauration.

Cette organisation modulaire respecte le principe de **séparation des responsabilités** et facilite l'évolutivité du système.

---

## 5. Module I — `gestion_des_masters` (cœur du système)

Ce module constitue le cœur de l'application. Il est déclaré comme module d'application (`"application": True`) et dépend des modules de base `base`, `web`, `mail` et `hr`.

### 5.1. Configuration académique et référentiels

Le module gère l'ensemble des référentiels académiques nécessaires au fonctionnement de l'institution :

- Années universitaires
- Semestres
- Grades
- Spécialités
- Natures
- Départements
- Partenaires
- Types de cycle
- Filières
- Modules
- Éléments de module
- Salles
- Accréditations
- Documents d'accréditation
- Autres documents
- Enseignants

Ces données sont initialisées par des fichiers de démonstration (`data/`) : années universitaires, filières DCA/DCESS, modules DCA/DCESS, salles, enseignants, et séquences de numérotation des diplômes.

### 5.2. Gestion des candidats

Le modèle `master.candidaliste` implémente un workflow métier complet d'admission :

- **Création et import** des candidats.
- **Filtrage et recherche** avancés.
- **Suivi du dossier** de candidature.
- **Décision d'admission / refus**, avec typologie explicite des refus :
  - refus de dossier ;
  - refus à l'écrit ;
  - refus à l'oral ;
  - refus administratif.
- **Impression** de listes et de fiches individuelles.
- **Classement** et extraction du top des candidats.
- **Génération massive de diplômes** pour les candidats DCA admis, via un wizard dédié (`master_candidaliste_generate_diplomes_wizard`).

### 5.3. Gestion des diplômes (DCA / Master / DCESS)

Le modèle `formation.diplome` est l'une des briques principales du système.

#### Fonctionnalités

- Création de diplômes par étudiant.
- Gestion des trois cycles : **DCA**, **Master**, **DCESS**.
- **Conservation de snapshots** des informations au moment de la délivrance :
  - nom et prénom en français ;
  - nom et prénom en arabe ;
  - filière ;
  - lieu de signature.
- **Préservation des valeurs arabes** : si des valeurs arabes existent déjà, elles sont conservées ; à défaut, une **translittération automatique** est appliquée comme solution de secours.
- **Impression PDF** individuelle et multi-record.
- **Suppression** simple et multiple avec confirmation via wizard (`formation_diplome_delete_wizard`).
- **Personnalisation du style** du diplôme via wizard (`formation_diplome_style_wizard`).
- **Intégration des backgrounds** spécifiques à chaque cycle.
- **Génération massive** des diplômes DCA.

#### Séquences et numérotation

Une séquence dédiée (`formation_diplome_sequences.xml`) assure l'unicité et la traçabilité des numéros de diplôme.

### 5.4. Rendu PDF du diplôme

Le rapport `report_diplome.xml` assure la présentation imprimable du diplôme.

#### Caractéristiques techniques

- Format **A4 paysage** (297 × 210 mm).
- **Cadre décoratif** à marges réduites (~2 mm).
- Structure **bilingue** français / arabe.
- Composition par blocs CSS :
  - `.page` — conteneur de page ;
  - `.diplome-border` — cadre extérieur ;
  - `.diplome-border-inner` — cadre intérieur ;
  - `.diplome-vtable` — table de répartition verticale ;
  - `.diplome-header` — en-tête ;
  - `.diplome-body` — corps ;
  - `.diplome-footer` — pied de page (signatures).

#### Conception

Le diplôme est conçu pour :

- être imprimé **un par page** ;
- conserver les signatures en bas de page ;
- préserver la mise en page bilingue ;
- s'adapter aux trois cycles (DCA / Master / DCESS) via les backgrounds dédiés.

### 5.5. Formation Diplôme Universitaire (DU)

Le module gère également la formation DU :

- **Import** des inscrits via wizard (`formation_du_import_wizard`).
- **Affichage** des sessions.
- **Impression** des listes d'inscrits (rapport `report_liste_inscrits_du.xml`).
- Accès dédié via menus et vues spécifiques.

### 5.6. Emploi du temps et présence

Le module couvre la planification pédagogique :

- **Séances** et emploi du temps (`master_emploi_temps`).
- **Récurrence** des séances.
- **Vue hebdomadaire** (calendar).
- **Gestion des salles**.
- **Présence** et listes associées, avec wizard de saisie en masse (`master_presence_bulk_wizard`).
- Rapport de feuille de présence (`report_presence_sheet.xml`).

### 5.7. Service Ressources Humaines

Le module intègre une gestion RH :

- enseignants ;
- professeurs de la faculté ;
- échelles ;
- échelons ;
- méthodes de recrutement ;
- fiches RH et vues associées (`master_rh_base_views`, `hr_employee_views`).

### 5.8. Service économique

La dimension économique est structurée autour de quatre entités :

- **Conflits économiques** (avec rapport `report_conflit_document.xml`).
- **Remplacements d'enseignants**.
- **Paiements** (avec rapport `report_economic_payment.xml`).
- **Tableau des interventions**.

#### Tableau des interventions

Le modèle `master.economic.intervention.line` présente, pour chaque intervention :

- matière, module, élément de module ;
- filière, semestre, année ;
- date, heure de début et de fin ;
- heures réelles ;
- régime ;
- professeur original et professeur effectif ;
- grade original et grade effectif ;
- jours travaillés ;
- taux appliqué ;
- montant total ;
- documents de passation ;
- documents de résignation / renonciation.

**Synchronisation automatique :** les lignes d'intervention sont alimentées automatiquement à partir des séances réalisées en régime aménagé, ce qui évite la double saisie et garantit la cohérence entre le planning et la comptabilité pédagogique.

### 5.9. Tableau de bord, statistiques et alertes

Le module fournit des outils de pilotage :

- **Tableau de bord** (`master_dashboard.xml`).
- **Statistiques** (`master_stats_views.xml`).
- **Alertes automatiques** via cron (`master_cron_alerts_views.xml`).
- **Rapports de suivi** (listes avancées, fiche enseignant).

### 5.10. Sécurité et contrôle d'accès

Le module définit une politique de sécurité complète :

- **Groupes de sécurité** (`master_security_groups.xml`).
- **ACL** sur l'ensemble des modèles (`ir.model.access.csv`).
- **ACL spécifiques** sur les wizards :
  - impression candidats ;
  - convention de stage ;
  - diplômes ;
  - style et suppression des diplômes ;
  - formation DU et import ;
  - import de modules ;
  - saisie de présence en masse.

Les droits de lecture, écriture, création et suppression sont définis selon les besoins métier de chaque profil.

### 5.11. Interface utilisateur et composants front-end

Le module enrichit l'interface Odoo :

- **Thème backend** personnalisé (`master_theme.scss`).
- **Systray** de sélection de l'année universitaire (`academic_year_systray.js` / `.xml`), permettant à l'utilisateur de filtrer contextuellement l'ensemble des données par année.

---

## 6. Module II — `enhanced_document_management`

Ce module, dérivé d'une solution Cybrosys Technologies et adapté au projet, ajoute une **gestion documentaire avancée**.

### 6.1. Fonctionnalités principales

- **Documents** : création, classement, prévisualisation.
- **Workspaces** : espaces de travail thématiques.
- **Tags** : étiquetage des documents.
- **Trash / corbeille** : récupération des documents supprimés.
- **Request document** : demande de documents via templates.
- **Templates de demande** : modèles de demandes standardisées.
- **Partage de documents** : via wizard (`document_share`).
- **Verrouillage** : protection des documents sensibles (`document_lock`).
- **URL document** : association d'une ressource externe (`document_url`).
- **Portail web** : accès frontend pour les utilisateurs externes (`document_portal_templates`).

### 6.2. Points forts techniques

- Interface backend dédiée avec vues kanban personnalisées.
- Prévisualisation de documents (composant `document_preview`).
- Actions sur les documents via wizards (acceptation / refus de demandes).
- Cron et séquences internes pour l'automatisation.
- Sécurité par groupes (`enhanced_document_management_groups.xml`).
- Dépendances externes : `BeautifulSoup` (parsing HTML) et `linkpreview` (aperçu des liens).

### 6.3. Usage métier

Ce module sert à :

- classer et organiser les fichiers de l'institution ;
- gérer les espaces de travail collaboratifs ;
- envoyer et suivre les demandes de documents ;
- retrouver les documents supprimés (corbeille) ;
- partager et verrouiller les fichiers importants ;
- exposer des documents aux utilisateurs du portail.

---

## 7. Module III — `odoo_backup_manager`

Ce module assure la **sauvegarde et la restauration** de la base Odoo. Il est déclaré comme module technique (`"application": False`).

### 7.1. Fonctionnalités principales

- **Paramètre de dossier de sauvegarde** configurable dans les paramètres système.
- **Bouton « Sauvegarder maintenant »** pour déclencher une sauvegarde manuelle.
- **Sauvegarde ZIP** contenant :
  - la base de données ;
  - le filestore (fichiers attachés).
- **Gestion de la rétention** des backups (nettoyage des anciennes archives).
- **Sauvegarde automatique** via cron (`ir_cron_data.xml`).
- **Fréquence configurable** :
  - chaque jour ;
  - chaque dimanche ;
  - tous les 15 jours ;
  - chaque mois.
- **Restauration** via wizard (`backup_restore_wizard`).
- **Notification** de l'utilisateur après chaque opération.

### 7.2. Particularité technique

Le module normalise les chemins Windows pour l'environnement Docker :

- un chemin de type `D:\...` peut être converti vers `/mnt/d/...`.

Cette conversion permet d'utiliser un disque Windows monté dans le conteneur comme cible de sauvegarde, ce qui est essentiel dans un environnement de développement Windows + Docker.

---

## 8. Discussion technique — Rendu du diplôme PDF

### 8.1. Objectif de qualité

Le diplôme étant un document officiel, son rendu PDF doit être visuellement exact et reproductible.

### 8.2. Méthode de vérification

Le rendu a été vérifié par :

- **analyse programmatique** du PDF généré avec `pdfplumber` (dimensions de page, bbox du contenu, marges, rectangles, lignes, courbes) ;
- **rendu visuel** en image à 150 DPI ;
- **tests comparatifs** avec et sans `--disable-smart-shrinking` de wkhtmltopdf.

### 8.3. Constats

#### Dimensions de la page

- Page attendue : 297 × 210 mm (A4 paysage).
- Page mesurée : conforme.

#### Cadre décoratif

- Cadre attendu : ~293 × 206 mm (marges de 2 mm).
- Sans `--disable-smart-shrinking` : le cadre est réduit à environ 234 × 165 mm, soit un facteur de réduction d'environ 70 %, dû au « smart shrinking » de wkhtmltopdf.
- Avec `--disable-smart-shrinking` : le cadre mesure 292,89 × 205,85 mm, soit la valeur attendue.

#### Conclusion technique

Le « smart shrinking » de wkhtmltopdf est la cause de la réduction observée. Son inhibition permet d'obtenir un rendu conforme aux spécifications. Ce réglage a été intégré dans la configuration du rapport de diplôme.

### 8.4. Structure CSS observée

- `.page` : largeur et hauteur fixes, `overflow: hidden`.
- `.diplome-border` : position absolue, `top: 2mm`, `left: 2mm`, `width: 293mm`, `height: 206mm`.
- `.diplome-border-inner` : `width: 100%`, `height: 100%`, padding interne.
- `.diplome-vtable` : hauteur fixe pour répartir en-tête, corps et pied de page.

### 8.5. Appréciation visuelle

Le rendu final :

- occupe quasiment toute la page ;
- présente un cadre bien positionné ;
- conserve une petite réserve verticale interne liée aux hauteurs fixes du tableau de répartition ;
- n'est ni vide ni excessivement blanc.

---

## 9. Synthèse des fonctionnalités validées

Les fonctionnalités suivantes ont été couvertes et validées au cours des travaux :

| Domaine | Fonctionnalité | État |
|---|---|---|
| Diplômes | Génération massive | Validé |
| Diplômes | Impression multi-record | Validé |
| Diplômes | Cycles DCA / Master / DCESS | Validé |
| Diplômes | Suppression simple | Validé |
| Diplômes | Suppression multiple | Validé |
| Diplômes | Traduction arabe | Validé |
| Diplômes | Translittération | Validé |
| Diplômes | Préservation des valeurs arabes manuelles | Validé |
| Diplômes | PDF A4 paysage exact | Validé |
| Économique | Tableau des interventions | Validé |
| Sauvegarde | Backup manuel | Validé |
| Sauvegarde | Backup automatique | Validé |
| Documents | Gestion documentaire avancée | Validé |

---

## 10. Conclusion et perspectives

### 10.1. Bilan

Le projet aboutit à un **système d'information universitaire unifié** bâti sur Odoo, couvrant l'ensemble du cycle de vie académique :

- la **configuration** des référentiels ;
- l'**admission** des candidats ;
- la **délivrance** des diplômes (DCA, Master, DCESS) avec rendu PDF bilingue ;
- la **planification** des enseignements et le suivi des présences ;
- la **gestion** des enseignants et des ressources humaines ;
- la **pilotage** économique des interventions ;
- la **gestion documentaire** avancée ;
- la **sauvegarde** technique de la base.

L'architecture modulaire retenue assure une séparation claire des responsabilités et facilite la maintenance comme l'extension.

### 10.2. Points forts

- **Cohérence fonctionnelle** : un seul système couvre l'ensemble des processus.
- **Traçabilité** : snapshots des diplômes, séquences de numérotation, synchronisation automatique des interventions.
- **Bilinguisme** : gestion native français / arabe avec translittération de secours.
- **Sécurité** : groupes et ACL définis par profil et par wizard.
- **Robustesse** : sauvegarde automatique et restauration intégrées.

### 10.3. Perspectives

Plusieurs pistes d'évolution peuvent être envisagées :

- **Extension** du service économique vers un module comptable complet (facturation, paiement des enseignants).
- **Tableau de bord analytique** avancé (indicateurs de performance, taux de réussite, taux de présence).
- **Portail candidat** pour la soumission en ligne des dossiers de candidature.
- **Signature électronique** des diplômes (certificat numérique, QR code de vérification).
- **Internationalisation** étendue (autres langues, autres cycles).
- **Tests automatisés** pour garantir la non-régression des workflows critiques.

---

*Document rédigé à partir de l'inspection directe du code source du projet.*
