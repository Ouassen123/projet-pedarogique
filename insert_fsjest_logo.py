#!/usr/bin/env python3
import base64

# Lire l'image
with open('FSJEST.png', 'rb') as f:
    image_data = base64.b64encode(f.read()).decode('utf-8')

# Générer le SQL
sql = f"""-- Insérer FSJEST comme partenaire avec logo
INSERT INTO master_partenaire (partenaire, logo)
VALUES ('FSJEST', decode('{image_data}', 'base64'))
ON CONFLICT DO NOTHING;

-- Ou mettre à jour si existe déjà
UPDATE master_partenaire 
SET logo = decode('{image_data}', 'base64')
WHERE partenaire = 'FSJEST';
"""

with open('insert_fsjest_logo.sql', 'w') as f:
    f.write(sql)

print("✅ SQL généré : insert_fsjest_logo.sql")
print(f"Taille image: {len(image_data)} caractères base64")
