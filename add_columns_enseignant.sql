-- Ajouter les colonnes manquantes à master_enseignant
-- Puis mettre à jour le coordinateur

ALTER TABLE master_enseignant 
ADD COLUMN IF NOT EXISTS telephone VARCHAR(20),
ADD COLUMN IF NOT EXISTS email VARCHAR(100),
ADD COLUMN IF NOT EXISTS image BYTEA;

-- Mettre à jour le coordinateur
UPDATE master_enseignant 
SET 
    telephone = '0624580007',
    email = 'atali@uae.ac.ma'
WHERE nom ILIKE 'TALI';

-- Vérification
SELECT nom, prenom, telephone, email 
FROM master_enseignant 
WHERE nom ILIKE 'TALI';
