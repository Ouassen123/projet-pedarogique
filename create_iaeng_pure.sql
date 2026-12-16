-- Création Filière IAENG - Intelligence Artificielle pour l'Economie Numérique et la Gestion
-- Généré automatiquement le 2024-06-09

BEGIN;

-- 1. Département
INSERT INTO master_departement (nom) 
SELECT 'département des enseignements transversaux'
WHERE NOT EXISTS (SELECT 1 FROM master_departement WHERE nom LIKE '%transversaux%');

-- 2. Enseignant Coordinateur
INSERT INTO master_enseignant (nom, prenom, etablissement_attache)
SELECT 'TALI', 'ABDELHAK ABDELHAK', 'Faculté des sciences juridiques, économiques et sociales à Tanger'
WHERE NOT EXISTS (SELECT 1 FROM master_enseignant WHERE nom ILIKE 'TALI');

-- 3. Année universitaire
INSERT INTO master_annee (nom)
SELECT '2024-2025'
WHERE NOT EXISTS (SELECT 1 FROM master_annee WHERE nom = '2024-2025');

-- 4. Semestres
INSERT INTO master_semestre (nom) VALUES
    ('Semestre 1'),
    ('Semestre 2'),
    ('Semestre 3'),
    ('Semestre 4')
ON CONFLICT DO NOTHING;

-- 5. Créer la filière IAENG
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

-- 6. Créer l'accréditation
WITH fil AS (SELECT id FROM master_filiere WHERE code_filiere = 'IAENG'),
     an AS (SELECT id FROM master_annee WHERE nom = '2024-2025')
INSERT INTO master_accreditation (nom, filiere_id, annee_id, descriptive, state)
SELECT 
    'Accreditation IAENG 2024-2025',
    fil.id,
    an.id,
    'Accreditation pour la filière Intelligence Artificielle pour l''Economie Numérique et la Gestion',
    'brouillon'
FROM fil, an
WHERE NOT EXISTS (SELECT 1 FROM master_accreditation WHERE nom ILIKE '%IAENG%');

-- 7. Créer les modules (22 modules)
WITH fil AS (SELECT id FROM master_filiere WHERE code_filiere = 'IAENG'),
     acc AS (SELECT id FROM master_accreditation WHERE nom ILIKE '%IAENG%' LIMIT 1),
     s1 AS (SELECT id FROM master_semestre WHERE nom = 'Semestre 1'),
     s2 AS (SELECT id FROM master_semestre WHERE nom = 'Semestre 2'),
     s3 AS (SELECT id FROM master_semestre WHERE nom = 'Semestre 3'),
     s4 AS (SELECT id FROM master_semestre WHERE nom = 'Semestre 4')
INSERT INTO master_module (code_module, nom_module, semestre_id, filiere_id, accreditation_id,
                          credits, vh_cours, vh_td, vh_tp, vh_evaluation, vh_global)
SELECT * FROM (VALUES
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

COMMIT;

-- Afficher le résumé
SELECT 'FILIERE CREE/EXISTANTE' as status, id, code_filiere, nom_filiere_fr 
FROM master_filiere WHERE code_filiere = 'IAENG';
