-- Mise à jour des détails de la filière IAENG
-- Ajout des informations du coordonnateur et description complète

BEGIN;

-- 1. Mettre à jour l'enseignant avec les infos complètes du coordinateur
UPDATE master_enseignant 
SET 
    prenom = 'ABDELHAK ABDELHAK',
    etablissement_attache = 'Faculté des sciences juridiques, économiques et sociales à Tanger'
WHERE nom ILIKE 'TALI';

-- Créer Grade et Spécialité s'ils n'existent pas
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

-- 2. Mettre à jour la description de l'accréditation avec les infos de la filière
UPDATE master_accreditation 
SET descriptive = 
E'Intelligence Artificielle pour l''Economie Numérique et la Gestion (IAENG)\n\n' ||
E'OBJECTIFS:\n' ||
E'Former des lauréats capables de maîtriser les techniques d''intelligence artificielle et de les appliquer dans les domaines de l''économie numérique et de la gestion.\n\n' ||
E'CONNAISSANCES À ACQUÉRIR:\n' ||
E'- Python, Probabilité, Visualisation de Données\n' ||
E'- Techniques d''analyses, AOO avancée et Méthodes Agiles\n' ||
E'- Modélisation mathématique\n' ||
E'- Machine learning, Deep learning, Réseaux de neurones\n' ||
E'- Big Data, Hadoop, Spark, NLP, Computer vision\n' ||
E'- Agile, DevOps, DataOps\n' ||
E'- Techniques Statistiques, Intelligence Artificielle, UML\n' ||
E'- Gestion de projet, Blockchain, Data Science, Fintech\n\n' ||
E'COMPÉTENCES:\n' ||
E'- Développement d''applications IA\n' ||
E'- Analyse de données complexes\n' ||
E'- Modélisation et prédiction\n' ||
E'- Gestion de projets technologiques\n' ||
E'- Conception de systèmes d''aide à la décision\n\n' ||
E'DÉBOUCHÉS:\n' ||
E'- Data Scientist\n' ||
E'- Ingénieur IA\n' ||
E'- Analyste Big Data\n' ||
E'- Consultant en transformation digitale\n' ||
E'- Chef de projet IT\n' ||
E'- Développeur ML/DL\n\n' ||
E'COORDONNATEUR PÉDAGOGIQUE:\n' ||
E'- Nom: ABDELHAK TALI ABDELHAK\n' ||
E'- Grade: Professeur habilité\n' ||
E'- Spécialité: ELECTRONIQUE\n' ||
E'- Département: département des enseignements transversaux\n' ||
E'- Établissement: Faculté des sciences juridiques, économiques et sociales à Tanger\n' ||
E'- Téléphone: 0624580007\n' ||
E'- Email: atali@uae.ac.ma\n\n' ||
E'UNIVERSITÉ: Université Abdelmalek Essaâdi de Tétouan\n' ||
E'ÉTABLISSEMENT: Faculté des sciences juridiques, économiques et sociales à Tanger\n' ||
E'LANGUE: FRANCAIS\n' ||
E'MODE: Présentiel\n\n' ||
E'ANNÉE UNIVERSITAIRE: 2024-2025\n' ||
E'SESSION: 2024'
WHERE nom ILIKE '%IAENG%';

-- 3. Mettre à jour la filière avec le nom arabe complet
UPDATE master_filiere 
SET 
    nom_filiere_ar = 'الذكاء الإصطناعي للإقتصاد الرقمي و التدبير',
    langue_principale = 'FRANCAIS'
WHERE code_filiere = 'IAENG';

COMMIT;

-- Vérification
SELECT 'MISE À JOUR TERMINÉE' as status;
SELECT id, nom, prenom, grade_id, specialite_id FROM master_enseignant WHERE nom ILIKE 'TALI';
SELECT id, nom, LEFT(descriptive, 100) as desc_preview FROM master_accreditation WHERE nom ILIKE '%IAENG%';
