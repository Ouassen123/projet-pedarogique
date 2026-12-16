#!/usr/bin/env python3
# Script pour créer la filière IAENG dans Odoo

import odoo
from odoo import api, SUPERUSER_ID

# Configuration
odoo.tools.config.parse_config(['-d','fsjest','--db_host=db','--db_user=odoo','--db_password=odoo'])
registry = odoo.registry('fsjest')

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    print("=" * 60)
    print("CREATION FILIERE IAENG")
    print("=" * 60)
    
    # 1. Créer ou récupérer le département
    dept_name = "département des enseignements transversaux"
    dept = env['master.departement'].search([('nom', '=', dept_name)], limit=1)
    if not dept:
        dept = env['master.departement'].create({'nom': dept_name})
        print(f"[CREE] Departement: {dept.nom} (ID: {dept.id})")
    else:
        print(f"[EXISTE] Departement: {dept.nom} (ID: {dept.id})")
    
    # 2. Créer ou récupérer l'enseignant coordinateur
    coord_name = "TALI ABDELHAK ABDELHAK"
    coord = env['master.enseignant'].search([
        ('nom', 'ilike', 'TALI'),
        ('prenom', 'ilike', 'ABDELHAK')
    ], limit=1)
    if not coord:
        coord = env['master.enseignant'].create({
            'nom': 'TALI',
            'prenom': 'ABDELHAK ABDELHAK',
            'etablissement_attache': 'Faculté des sciences juridiques, économiques et sociales à Tanger',
        })
        print(f"[CREE] Coordinateur: {coord.nom} {coord.prenom} (ID: {coord.id})")
    else:
        print(f"[EXISTE] Coordinateur: {coord.nom} {coord.prenom} (ID: {coord.id})")
    
    # 3. Créer ou récupérer l'année 2024-2025
    annee_name = "2024-2025"
    annee = env['master.annee'].search([('nom', '=', annee_name)], limit=1)
    if not annee:
        annee = env['master.annee'].create({'nom': annee_name})
        print(f"[CREE] Annee: {annee.nom} (ID: {annee.id})")
    else:
        print(f"[EXISTE] Annee: {annee.nom} (ID: {annee.id})")
    
    # 4. Créer la filière IAENG
    filiere_vals = {
        'code_filiere': 'IAENG',
        'nom_filiere_fr': 'Intelligence Artificielle pour\'Economie Numérique et la Gestion',
        'nom_filiere_ar': 'الذكاء الإصطناعي للإقتصاد الرقمي و التدبير',
        'langue_principale': 'FRANCAIS',
        'departement_id': dept.id,
        'responsable_id': coord.id,
        'state': 'brouillon',
    }
    
    filiere = env['master.filiere'].search([('code_filiere', '=', 'IAENG')], limit=1)
    if not filiere:
        filiere = env['master.filiere'].create(filiere_vals)
        print(f"[CREE] Filiere: {filiere.nom_filiere_fr} (ID: {filiere.id})")
    else:
        filiere.write(filiere_vals)
        print(f"[MAJ] Filiere: {filiere.nom_filiere_fr} (ID: {filiere.id})")
    
    # 5. Créer l'accreditation
    accred_vals = {
        'nom': 'Accreditation IAENG 2024-2025',
        'filiere_id': filiere.id,
        'annee_id': annee.id,
        'descriptive': 'Accreditation pour la filière Intelligence Artificielle pour l\'Economie Numérique et la Gestion - Session 2024',
        'state': 'brouillon',
    }
    
    accred = env['master.accreditation'].search([
        ('nom', 'ilike', 'IAENG'),
        ('annee_id', '=', annee.id)
    ], limit=1)
    if not accred:
        accred = env['master.accreditation'].create(accred_vals)
        print(f"[CREE] Accreditation: {accred.nom} (ID: {accred.id})")
    else:
        accred.write(accred_vals)
        print(f"[MAJ] Accreditation: {accred.nom} (ID: {accred.id})")
    
    # 6. Créer les semestres s'ils n'existent pas
    semestres_data = ['Semestre 1', 'Semestre 2', 'Semestre 3', 'Semestre 4']
    sem_map = {}
    for sem_name in semestres_data:
        sem = env['master.semestre'].search([('nom', '=', sem_name)], limit=1)
        if not sem:
            sem = env['master.semestre'].create({'nom': sem_name})
            print(f"[CREE] Semestre: {sem.nom} (ID: {sem.id})")
        else:
            print(f"[EXISTE] Semestre: {sem.nom} (ID: {sem.id})")
        sem_map[sem_name] = sem.id
    
    # 7. Créer les modules
    modules_data = [
        # (code, nom, semestre, volume, credits, vh_cours, vh_td, vh_tp, vh_eval)
        ('M116', 'Econométrie', 'Semestre 1', 40, 5, 24, 10, 4, 2),
        ('M111', 'Enterprise Resource Planning (ERP)', 'Semestre 1', 40, 4, 24, 0, 14, 2),
        ('M112', 'POO Via Python', 'Semestre 1', 40, 5, 24, 8, 6, 2),
        ('M113', 'Gestion et modélisation des données', 'Semestre 1', 40, 5, 24, 8, 6, 2),
        ('M114', 'Mathématique pour AI', 'Semestre 1', 50, 5, 30, 15, 3, 2),
        ('M115', 'Langues Etrangères (Fr/Ang)', 'Semestre 1', 46, 3, 30, 14, 0, 2),
        ('M117', 'Soft Skills', 'Semestre 1', 45, 3, 30, 12, 1, 2),
        ('M121', 'Décision d\'investissement et de financement', 'Semestre 2', 40, 5, 24, 10, 4, 2),
        ('M122', 'Gestion de projet', 'Semestre 2', 40, 4, 24, 12, 2, 2),
        ('M125', 'Machine Learning', 'Semestre 2', 40, 5, 24, 8, 6, 2),
        ('M123', 'Outils d\'analyse des données', 'Semestre 2', 40, 5, 24, 8, 6, 2),
        ('M126', 'Marchés de capitaux', 'Semestre 2', 40, 5, 24, 10, 4, 2),
        ('M127', 'Culture digitale', 'Semestre 2', 45, 3, 30, 12, 1, 2),
        ('M124', 'Langues Etrangères (Fr/Ang)', 'Semestre 2', 46, 3, 30, 14, 0, 2),
        ('M231', 'Deep learning', 'Semestre 3', 40, 5, 24, 8, 6, 2),
        ('M232', 'Data mining', 'Semestre 3', 40, 5, 24, 8, 6, 2),
        ('M233', 'Artificial Intelligence powered systems and Blockchain', 'Semestre 3', 50, 5, 30, 10, 8, 2),
        ('M234', 'Gestion de portefeuilles', 'Semestre 3', 40, 4, 24, 10, 4, 2),
        ('M236', 'Systèmes d\'aide à la décision', 'Semestre 3', 40, 5, 24, 8, 6, 2),
        ('M235', 'Culture and Art skills', 'Semestre 3', 45, 3, 30, 12, 1, 2),
        ('M237', 'Langues Etrangères (Fr/Ang)', 'Semestre 3', 44, 3, 28, 14, 0, 2),
        ('M241', 'Employment Skills', 'Semestre 4', 45, 3, 30, 12, 1, 2),
    ]
    
    modules_crees = 0
    for code, nom, sem_name, volume, credits, vh_c, vh_td, vh_tp, vh_eval in modules_data:
        vh_global = vh_c + vh_td + vh_tp + vh_eval
        
        module = env['master.module'].search([('code_module', '=', code)], limit=1)
        vals = {
            'code_module': code,
            'nom_module': nom,
            'semestre_id': sem_map.get(sem_name),
            'filiere_id': filiere.id,
            'accreditation_id': accred.id,
            'credits': credits,
            'vh_cours': vh_c,
            'vh_td': vh_td,
            'vh_tp': vh_tp,
            'vh_evaluation': vh_eval,
            'vh_global': vh_global,
        }
        
        if not module:
            module = env['master.module'].create(vals)
            modules_crees += 1
            print(f"[CREE] Module {code}: {nom}")
        else:
            module.write(vals)
            print(f"[MAJ] Module {code}: {nom}")
    
    # Valider la transaction
    cr.commit()
    
    print("=" * 60)
    print("RESUME:")
    print(f"  - Filière ID: {filiere.id}")
    print(f"  - Accreditation ID: {accred.id}")
    print(f"  - Modules créés/mis à jour: {len(modules_data)}")
    print("=" * 60)
    print("SUCCESS")
