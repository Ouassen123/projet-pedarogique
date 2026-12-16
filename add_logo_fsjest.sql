-- Ajouter la colonne logo si elle n'existe pas
ALTER TABLE master_partenaire ADD COLUMN IF NOT EXISTS logo BYTEA;

-- Supprimer FSJEST s'il existe déjà
DELETE FROM master_partenaire WHERE partenaire = 'FSJEST';

-- Insérer FSJEST (sans logo pour l'instant, on l'ajoutera via l'interface)
INSERT INTO master_partenaire (partenaire) VALUES ('FSJEST');
