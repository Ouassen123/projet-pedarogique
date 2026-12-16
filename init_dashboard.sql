-- Initialiser le dashboard s'il n'existe pas
INSERT INTO master_dashboard (workflow_step)
SELECT 1
WHERE NOT EXISTS (
    SELECT 1 FROM master_dashboard LIMIT 1
);

-- Vérification
SELECT 'Dashboard initialisé avec workflow_step = ' || workflow_step as message
FROM master_dashboard
LIMIT 1;
