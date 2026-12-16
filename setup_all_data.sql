-- ============================================
-- SETUP COMPLET - Filière IAENG + Données
-- ============================================

-- 1. AJOUTER LES COLONNES MANQUANTES
ALTER TABLE master_enseignant 
ADD COLUMN IF NOT EXISTS telephone VARCHAR(20),
ADD COLUMN IF NOT EXISTS email VARCHAR(100),
ADD COLUMN IF NOT EXISTS image BYTEA,
ADD COLUMN IF NOT EXISTS active BOOLEAN DEFAULT TRUE;

-- ============================================
-- 2. DONNÉES DE BASE
-- ============================================

-- Département
INSERT INTO master_departement (nom) 
SELECT 'département des enseignements transversaux'
WHERE NOT EXISTS (SELECT 1 FROM master_departement WHERE nom LIKE '%transversaux%');

-- Enseignant Coordinateur
INSERT INTO master_enseignant (nom, prenom, etablissement_attache, telephone, email, active)
SELECT 'TALI', 'ABDELHAK ABDELHAK', 'Faculté des sciences juridiques, économiques et sociales à Tanger', '0624580007', 'atali@uae.ac.ma', TRUE
WHERE NOT EXISTS (SELECT 1 FROM master_enseignant WHERE nom ILIKE 'TALI');

-- Créer Grade et Spécialité
INSERT INTO master_grade (grade) 
SELECT 'Professeur habilité'
WHERE NOT EXISTS (SELECT 1 FROM master_grade WHERE grade = 'Professeur habilité');

INSERT INTO master_specialite (specialite)
SELECT 'ELECTRONIQUE'
WHERE NOT EXISTS (SELECT 1 FROM master_specialite WHERE specialite = 'ELECTRONIQUE');

-- Mettre à jour l'enseignant avec grade et spécialité
UPDATE master_enseignant 
SET 
    grade_id = (SELECT id FROM master_grade WHERE grade = 'Professeur habilité' LIMIT 1),
    specialite_id = (SELECT id FROM master_specialite WHERE specialite = 'ELECTRONIQUE' LIMIT 1)
WHERE nom ILIKE 'TALI';

-- Année universitaire
INSERT INTO master_annee (annee)
SELECT '2024-09-01'::date
WHERE NOT EXISTS (SELECT 1 FROM master_annee WHERE annee = '2024-09-01'::date);

-- Semestres
INSERT INTO master_semestre (code_semestre) VALUES
    ('S1'), ('S2'), ('S3'), ('S4')
ON CONFLICT DO NOTHING;

-- ============================================
-- 3. CRÉER LA FILIÈRE IAENG
-- ============================================
WITH dept AS (SELECT id FROM master_departement WHERE nom LIKE '%transversaux%' LIMIT 1),
     ens AS (SELECT id FROM master_enseignant WHERE nom ILIKE 'TALI' LIMIT 1)
INSERT INTO master_filiere (code_filiere, nom_filiere_fr, nom_filiere_ar, langue_principale, 
                            departement_id, responsable_id, state)
SELECT 
    'IAENG',
    'Intelligence Artificielle pour l''Economie Numérique et la Gestion',
    'الذكاء الإصطناعي للإقتصاد الرقمي و التدبير',
    'FRANCAIS',
    dept.id,
    ens.id,
    'brouillon'
FROM dept, ens
WHERE NOT EXISTS (SELECT 1 FROM master_filiere WHERE code_filiere = 'IAENG');

-- ============================================
-- 4. CRÉER L'ACCRÉDITATION
-- ============================================
WITH fil AS (SELECT id FROM master_filiere WHERE code_filiere = 'IAENG'),
     an AS (SELECT id FROM master_annee WHERE annee = '2024-09-01'::date)
INSERT INTO master_accreditation (nom, filiere_id, annee_id, descriptive, state)
SELECT 
    'Accreditation IAENG 2024-2025',
    fil.id,
    an.id,
    E'Intelligence Artificielle pour l''Economie Numérique et la Gestion (IAENG)\n\n' ||
    E'OBJECTIFS:\nFormer des lauréats capables de maîtriser les techniques d''intelligence artificielle.\n\n' ||
    E'CONNAISSANCES:\n- Python, ML, Deep Learning, Big Data, Blockchain\n\n' ||
    E'COMPÉTENCES:\n- Développement d''applications IA\n- Analyse de données\n- Gestion de projets tech\n\n' ||
    E'DÉBOUCHÉS:\nData Scientist, Ingénieur IA, Consultant digital\n\n' ||
    E'COORDONNATEUR: ABDELHAK TALI ABDELHAK\n' ||
    E'Grade: Professeur habilité | Spécialité: ELECTRONIQUE\n' ||
    E'Tél: 0624580007 | Email: atali@uae.ac.ma',
    'brouillon'
FROM fil, an
WHERE NOT EXISTS (SELECT 1 FROM master_accreditation WHERE nom ILIKE '%IAENG%');

-- ============================================
-- 5. CRÉER LES 22 MODULES
-- ============================================
WITH fil AS (SELECT id FROM master_filiere WHERE code_filiere = 'IAENG'),
     acc AS (SELECT id FROM master_accreditation WHERE nom ILIKE '%IAENG%' LIMIT 1),
     s1 AS (SELECT id FROM master_semestre WHERE code_semestre = 'S1'),
     s2 AS (SELECT id FROM master_semestre WHERE code_semestre = 'S2'),
     s3 AS (SELECT id FROM master_semestre WHERE code_semestre = 'S3'),
     s4 AS (SELECT id FROM master_semestre WHERE code_semestre = 'S4')
INSERT INTO master_module (code_module, nom_module, semestre_id, filiere_id, accreditation_id,
                          credits, vh_cours, vh_td, vh_tp, vh_evaluation, vh_global)
SELECT v.code, v.nom, v.sem_id, v.fil_id, v.acc_id, v.credits, v.vh_c, v.vh_td, v.vh_tp, v.vh_eval, v.vh_global
FROM (VALUES
    ('M116', 'Econométrie', (SELECT id FROM s1), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 10, 4, 2, 40),
    ('M111', 'Enterprise Resource Planning (ERP)', (SELECT id FROM s1), (SELECT id FROM fil), (SELECT id FROM acc), 4, 24, 0, 14, 2, 40),
    ('M112', 'POO Via Python', (SELECT id FROM s1), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 8, 6, 2, 40),
    ('M113', 'Gestion et modélisation des données', (SELECT id FROM s1), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 8, 6, 2, 40),
    ('M114', 'Mathématique pour AI', (SELECT id FROM s1), (SELECT id FROM fil), (SELECT id FROM acc), 5, 30, 15, 3, 2, 50),
    ('M115', 'Langues Etrangères (Fr/Ang)', (SELECT id FROM s1), (SELECT id FROM fil), (SELECT id FROM acc), 3, 30, 14, 0, 2, 46),
    ('M117', 'Soft Skills', (SELECT id FROM s1), (SELECT id FROM fil), (SELECT id FROM acc), 3, 30, 12, 1, 2, 45),
    ('M121', 'Décision d''investissement et de financement', (SELECT id FROM s2), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 10, 4, 2, 40),
    ('M122', 'Gestion de projet', (SELECT id FROM s2), (SELECT id FROM fil), (SELECT id FROM acc), 4, 24, 12, 2, 2, 40),
    ('M125', 'Machine Learning', (SELECT id FROM s2), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 8, 6, 2, 40),
    ('M123', 'Outils d''analyse des données', (SELECT id FROM s2), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 8, 6, 2, 40),
    ('M126', 'Marchés de capitaux', (SELECT id FROM s2), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 10, 4, 2, 40),
    ('M127', 'Culture digitale', (SELECT id FROM s2), (SELECT id FROM fil), (SELECT id FROM acc), 3, 30, 12, 1, 2, 45),
    ('M124', 'Langues Etrangères (Fr/Ang)', (SELECT id FROM s2), (SELECT id FROM fil), (SELECT id FROM acc), 3, 30, 14, 0, 2, 46),
    ('M231', 'Deep learning', (SELECT id FROM s3), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 8, 6, 2, 40),
    ('M232', 'Data mining', (SELECT id FROM s3), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 8, 6, 2, 40),
    ('M233', 'Artificial Intelligence powered systems and Blockchain', (SELECT id FROM s3), (SELECT id FROM fil), (SELECT id FROM acc), 5, 30, 10, 8, 2, 50),
    ('M234', 'Gestion de portefeuilles', (SELECT id FROM s3), (SELECT id FROM fil), (SELECT id FROM acc), 4, 24, 10, 4, 2, 40),
    ('M236', 'Systèmes d''aide à la décision', (SELECT id FROM s3), (SELECT id FROM fil), (SELECT id FROM acc), 5, 24, 8, 6, 2, 40),
    ('M235', 'Culture and Art skills', (SELECT id FROM s3), (SELECT id FROM fil), (SELECT id FROM acc), 3, 30, 12, 1, 2, 45),
    ('M237', 'Langues Etrangères (Fr/Ang)', (SELECT id FROM s3), (SELECT id FROM fil), (SELECT id FROM acc), 3, 28, 14, 0, 2, 44),
    ('M241', 'Employment Skills', (SELECT id FROM s4), (SELECT id FROM fil), (SELECT id FROM acc), 3, 30, 12, 1, 2, 45)
) AS v(code, nom, sem_id, fil_id, acc_id, credits, vh_c, vh_td, vh_tp, vh_eval, vh_global)
WHERE NOT EXISTS (SELECT 1 FROM master_module WHERE code_module = v.code);

-- ============================================
-- VÉRIFICATION
-- ============================================
SELECT '✅ SETUP TERMINÉ' as status;
SELECT 'Filières: ' || COUNT(*)::text as count FROM master_filiere WHERE code_filiere = 'IAENG';
SELECT 'Modules: ' || COUNT(*)::text as count FROM master_module WHERE code_module LIKE 'M%';
SELECT 'Enseignants: ' || COUNT(*)::text as count FROM master_enseignant;
SELECT 'Accréditations: ' || COUNT(*)::text as count FROM master_accreditation;
