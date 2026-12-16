# Projet Pédagogique — FSJEST Gestion des Masters

Application **Odoo 19** de gestion des masters pour la Faculté des Sciences
Juridiques et Politiques de Tanger (FSJPT).

## Démarrage

```bash
docker compose up -d
```

- Odoo : http://localhost:8070 (base `fsjest`)
- pgAdmin : http://localhost:5050 (admin@local.dev / admin)
- PostgreSQL : localhost:5432 (odoo / odoo)

## Modules (`addons/`)

| Module | Rôle |
|---|---|
| `gestion_des_masters` | Module principal : filières, candidalistes, modules, enseignants, salles, **emploi du temps** (planning hebdomadaire, séances fixes, déplacement de séance avec détection de créneaux libres, occupations licence), rapports diplômes DCA/DCESS (PDF site + Word), gestion économique |
| `ordre_paiement` | Ordres de paiement, engagements, trésorerie |
| `enhanced_document_management` | Gestion documentaire |
| `odoo_backup_manager` | Sauvegardes depuis l'interface Odoo |

## Emploi du temps

- **Planning hebdomadaire** : grille Lun–Sam, cartes par séance, filtres
  domaine (Droit / Économie), filière, enseignant, salle, régime TN/TA.
- **PDF « emploi du temps (site) »** : export arabe au format officiel du site
  (une page par filière × semestre × régime).
- **Déplacer une séance** : wizard qui propose uniquement les créneaux où
  l'enseignant ET une salle sont libres — les occupations des **licences**
  (`master.salle.occupation`, 168 cours hebdomadaires) sont prises en compte.
- **Séance fixe** : verrouille une séance contre tout déplacement.

## Sauvegarde / restauration

```powershell
# Sauvegarde -> D:\odoo backup\fsjest_backup_<date>.dump (garde les 20 derniers)
powershell -File backup_odoo.ps1

# Restauration (le dump le plus récent, ou -DumpFile <chemin>)
powershell -File restore_odoo.ps1
```

## Mise à jour du module après modification

```bash
# fichiers XML/données -> mise à jour du module
docker exec projetpedarogique-odoo-1 odoo --db_host db --db_port 5432 --db_user odoo --db_password odoo -d fsjest -u gestion_des_masters --stop-after-init

# fichiers Python -> redémarrage du conteneur
docker restart projetpedarogique-odoo-1
```
