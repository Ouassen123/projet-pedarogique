-- Mise à jour du coordinateur avec téléphone et email

UPDATE master_enseignant 
SET 
    telephone = '0624580007',
    email = 'atali@uae.ac.ma'
WHERE nom ILIKE 'TALI';

SELECT 'Coordinateur mis à jour' as status;
SELECT nom, prenom, telephone, email, grade_nom, specialite_nom 
FROM master_enseignant 
WHERE nom ILIKE 'TALI';
