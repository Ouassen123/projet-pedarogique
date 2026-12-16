-- Créer le département "Sciences Economiques et de Gestion" s'il n'existe pas
INSERT INTO master_departement (nom)
SELECT 'Sciences Economiques et de Gestion'
WHERE NOT EXISTS (
    SELECT 1 FROM master_departement WHERE nom = 'Sciences Economiques et de Gestion'
);

-- Lier le département à la filière IAENG
UPDATE master_filiere
SET departement_id = (
    SELECT id FROM master_departement 
    WHERE nom = 'Sciences Economiques et de Gestion' 
    LIMIT 1
)
WHERE code_filiere = 'IAENG';

-- Lier le coordonnateur ABDELHAK TALI ABDELHAK à la filière IAENG
UPDATE master_filiere
SET responsable_id = (
    SELECT id FROM master_enseignant 
    WHERE nom ILIKE '%TALI%' OR nom ILIKE '%ABDELHAK%'
    LIMIT 1
)
WHERE code_filiere = 'IAENG';

-- Vérification
SELECT 
    f.code_filiere,
    f.nom_filiere_fr,
    d.nom AS departement,
    e.nom || ' ' || e.prenom AS coordonnateur
FROM master_filiere f
LEFT JOIN master_departement d ON f.departement_id = d.id
LEFT JOIN master_enseignant e ON f.responsable_id = e.id
WHERE f.code_filiere = 'IAENG';
