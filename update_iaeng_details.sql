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
INSERT INTO master_grade (nom) 
SELECT 'Professeur habilité'
WHERE NOT EXISTS (SELECT 1 FROM master_grade WHERE nom = 'Professeur habilité');

INSERT INTO master_specialite (nom)
SELECT 'ELECTRONIQUE'
WHERE NOT EXISTS (SELECT 1 FROM master_specialite WHERE nom = 'ELECTRONIQUE');

-- Mettre à jour l'enseignant avec grade et spécialité
UPDATE master_enseignant 
SET 
    grade_id = (SELECT id FROM master_grade WHERE nom = 'Professeur habilité' LIMIT 1),
    specialite_id = (SELECT id FROM master_specialite WHERE nom = 'ELECTRONIQUE' LIMIT 1)
WHERE nom ILIKE 'TALI';

-- 2. Mettre à jour la description de l'accréditation avec les infos de la filière
UPDATE master_accreditation 
SET descriptive = 
'Intelligence Artificielle pour l''Economie Numérique et la Gestion (IAENG)

OBJECTIFS:
Former des lauréats capables de maîtriser les techniques d''intelligence artificielle et de les appliquer dans les domaines de l''économie numérique et de la gestion.

CONNAISSANCES À ACQUÉRIR:
- Python, Probabilité, Visualisation de Données
- Techniques d''analyses, AOO avancée et Méthodes Agiles
- Modélisation mathématique
- Machine learning, Deep learning, Réseaux de neurones
- Big Data, Hadoop, Spark, NLP, Computer vision
- Agile, DevOps, DataOps
- Techniques Statistiques, Intelligence Artificielle, UML
- Gestion de projet, Blockchain, Data Science, Fintech

COMPÉTENCES:
- Développement d''applications IA
- Analyse de données complexes
- Modélisation et prédiction
- Gestion de projets technologiques
- Conception de systèmes d''aide à la décision

DÉBOUCHÉS:
- Data Scientist
- Ingénieur IA
- Analyste Big Data
- Consultant en transformation digitale
- Chef de projet IT
- Développeur ML/DL

COORDONNATEUR PÉDAGOGIQUE:
- Nom: ABDELHAK TALI ABDELHAK
- Grade: Professeur habilité
- Spécialité: ELECTRONIQUE
- Département: département des enseignements transversaux
- Établissement: Faculté des sciences juridiques, économiques et sociales à Tanger
- Téléphone: 0624580007
- Email: atali@uae.ac.ma

UNIVERSITÉ: Université Abdelmalek Essaâdi de Tétouan
ÉTABLISSEMENT: Faculté des sciences juridiques, économiques et sociales à Tanger
LANGUE: FRANCAIS
MODE: Présentiel

ANNÉE UNIVERSITAIRE: 2024-2025
SESSION: 2024'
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
SELECT id, nom, grade_id, specialite_id FROM master_enseignant WHERE nom ILIKE 'TALI';
SELECT id, nom, LEFT(descriptive, 100) as desc_preview FROM master_accreditation WHERE nom ILIKE '%IAENG%';
