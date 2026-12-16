#!/usr/bin/env python3
# Script SQL pour créer la filière IAENG directement dans PostgreSQL

import psycopg2
from datetime import datetime

# Connexion à PostgreSQL
conn = psycopg2.connect(
    host="localhost",
    port=5433,
    database="fsjest",
    user="odoo",
    password="odoo"
)
conn.autocommit = False
cur = conn.cursor()

try:
    print("=" * 60)
    print("CREATION FILIERE IAENG (SQL Direct)")
    print("=" * 60)
    
    # Récupérer les IDs existants
    cur.execute("SELECT id FROM master_departement WHERE nom LIKE '%transversaux%' LIMIT 1")
    result = cur.fetchone()
    if result:
        dept_id = result[0]
        print(f"[EXISTE] Departement ID: {dept_id}")
    else:
        cur.execute("INSERT INTO master_departement (nom) VALUES ('département des enseignements transversaux') RETURNING id")
        dept_id = cur.fetchone()[0]
        print(f"[CREE] Departement ID: {dept_id}")
    
    # Créer l'enseignant
    cur.execute("SELECT id FROM master_enseignant WHERE nom ILIKE 'TALI' LIMIT 1")
    result = cur.fetchone()
    if result:
        ens_id = result[0]
        print(f"[EXISTE] Enseignant ID: {ens_id}")
    else:
        cur.execute("""
            INSERT INTO master_enseignant (nom, prenom, etablissement_attache)
            VALUES ('TALI', 'ABDELHAK ABDELHAK', 'Faculté des sciences juridiques, économiques et sociales à Tanger')
            RETURNING id
        """)
        ens_id = cur.fetchone()[0]
        print(f"[CREE] Enseignant ID: {ens_id}")
    
    # Créer l'année
    cur.execute("SELECT id FROM master_annee WHERE nom = '2024-2025' LIMIT 1")
    result = cur.fetchone()
    if result:
        annee_id = result[0]
        print(f"[EXISTE] Annee ID: {annee_id}")
    else:
        cur.execute("INSERT INTO master_annee (nom) VALUES ('2024-2025') RETURNING id")
        annee_id = cur.fetchone()[0]
        print(f"[CREE] Annee ID: {annee_id}")
    
    # Créer la filière
    cur.execute("SELECT id FROM master_filiere WHERE code_filiere = 'IAENG' LIMIT 1")
    result = cur.fetchone()
    if result:
        filiere_id = result[0]
        cur.execute("""
            UPDATE master_filiere 
            SET nom_filiere_fr = 'Intelligence Artificielle pour l''Economie Numérique et la Gestion',
                nom_filiere_ar = 'الذكاء الإصطناعي للإقتصاد الرقمي و التدبير',
                langue_principale = 'FRANCAIS',
                departement_id = %s,
                responsable_id = %s,
                state = 'brouillon'
            WHERE id = %s
        """, (dept_id, ens_id, filiere_id))
        print(f"[MAJ] Filiere ID: {filiere_id}")
    else:
        cur.execute("""
            INSERT INTO master_filiere (code_filiere, nom_filiere_fr, nom_filiere_ar, langue_principale, 
                                       departement_id, responsable_id, state, accreditation_id)
            VALUES ('IAENG', 
                    'Intelligence Artificielle pour l''Economie Numérique et la Gestion',
                    'الذكاء الإصطناعي للإقتصاد الرقمي و التدبير',
                    'FRANCAIS', %s, %s, 'brouillon', NULL)
            RETURNING id
        """, (dept_id, ens_id))
        filiere_id = cur.fetchone()[0]
        print(f"[CREE] Filiere ID: {filiere_id}")
    
    # Créer l'accréditation
    cur.execute("SELECT id FROM master_accreditation WHERE nom ILIKE '%IAENG%' AND annee_id = %s LIMIT 1", (annee_id,))
    result = cur.fetchone()
    if result:
        accred_id = result[0]
        cur.execute("""
            UPDATE master_accreditation 
            SET filiere_id = %s,
                descriptive = 'Accreditation pour la filière Intelligence Artificielle pour l''Economie Numérique et la Gestion - Session 2024'
            WHERE id = %s
        """, (filiere_id, accred_id))
        print(f"[MAJ] Accreditation ID: {accred_id}")
    else:
        cur.execute("""
            INSERT INTO master_accreditation (nom, filiere_id, annee_id, descriptive, state)
            VALUES ('Accreditation IAENG 2024-2025', %s, %s, 
                    'Accreditation pour la filière Intelligence Artificielle pour l''Economie Numérique et la Gestion - Session 2024',
                    'brouillon')
            RETURNING id
        """, (filiere_id, annee_id))
        accred_id = cur.fetchone()[0]
        print(f"[CREE] Accreditation ID: {accred_id}")
    
    # Créer les semestres
    sem_map = {}
    for i, sem_name in enumerate(['Semestre 1', 'Semestre 2', 'Semestre 3', 'Semestre 4'], 1):
        cur.execute("SELECT id FROM master_semestre WHERE nom = %s LIMIT 1", (sem_name,))
        result = cur.fetchone()
        if result:
            sem_map[sem_name] = result[0]
            print(f"[EXISTE] {sem_name} ID: {result[0]}")
        else:
            cur.execute("INSERT INTO master_semestre (nom) VALUES (%s) RETURNING id", (sem_name,))
            sem_map[sem_name] = cur.fetchone()[0]
            print(f"[CREE] {sem_name} ID: {sem_map[sem_name]}")
    
    # Créer les modules
    modules_data = [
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
    
    modules_count = 0
    for code, nom, sem_name, volume, credits, vh_c, vh_td, vh_tp, vh_eval in modules_data:
        vh_global = vh_c + vh_td + vh_tp + vh_eval
        sem_id = sem_map.get(sem_name)
        
        cur.execute("SELECT id FROM master_module WHERE code_module = %s LIMIT 1", (code,))
        result = cur.fetchone()
        if result:
            mod_id = result[0]
            cur.execute("""
                UPDATE master_module 
                SET nom_module = %s,
                    semestre_id = %s,
                    filiere_id = %s,
                    accreditation_id = %s,
                    credits = %s,
                    vh_cours = %s,
                    vh_td = %s,
                    vh_tp = %s,
                    vh_evaluation = %s,
                    vh_global = %s
                WHERE id = %s
            """, (nom, sem_id, filiere_id, accred_id, credits, vh_c, vh_td, vh_tp, vh_eval, vh_global, mod_id))
            modules_count += 1
            print(f"[MAJ] Module {code}: {nom}")
        else:
            cur.execute("""
                INSERT INTO master_module (code_module, nom_module, semestre_id, filiere_id, accreditation_id,
                                        credits, vh_cours, vh_td, vh_tp, vh_evaluation, vh_global)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (code, nom, sem_id, filiere_id, accred_id, credits, vh_c, vh_td, vh_tp, vh_eval, vh_global))
            modules_count += 1
            print(f"[CREE] Module {code}: {nom}")
    
    conn.commit()
    print("=" * 60)
    print(f"SUCCESS - {modules_count} modules créés/mis à jour")
    print(f"Filiere ID: {filiere_id}, Accreditation ID: {accred_id}")
    print("=" * 60)
    
except Exception as e:
    conn.rollback()
    print(f"ERREUR: {e}")
    raise
finally:
    cur.close()
    conn.close()
