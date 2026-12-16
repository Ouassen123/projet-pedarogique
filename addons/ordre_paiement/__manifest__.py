{
    'name': 'Gestion des Ordres de Paiement',
    'version': '1.0',
    'category': 'Accounting',
    'summary': 'Digitalisation et automatisation des ordres de paiement',
    'description': """
        Module Odoo permettant de digitaliser les ordres de paiement,
        gérer les bénéficiaires, les pièces justificatives,
        l’imputation comptable, le contrôle budgétaire
        et la génération PDF.
    """,
    'author': 'Loubna Ziani',
    'depends': [
        'base',
        'account',
    ],
    'data': [
        'security/ordre_paiement_security.xml',
        'security/record_rules.xml',
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'data/system_parameters.xml',
        'data/currency_data.xml',

        'views/res_config_settings_views.xml',

        'views/avis_achat_views.xml',
        'views/budget_rubrique_views.xml',
        'views/nature_depense_views.xml',
        'data/nature_depense_data.xml',
        'views/budget_import_wizard_views.xml',
        'views/import_suivi_bc_wizard_views.xml',
        'views/journal_financier_import_wizard_views.xml',

        'reports/ordre_paiement_report.xml',
        'reports/ordre_paiement_template.xml',
        'reports/marche_engagement_report.xml',
        'reports/marche_engagement_template.xml',
        'reports/tableau_engagement_report.xml',
        'reports/tableau_engagement_template.xml',
        'reports/journal_financier_report.xml',
        'reports/journal_financier_template.xml',
        'reports/situation_tresorerie_report.xml',
        'reports/situation_tresorerie_template.xml',

        'views/ordre_paiement_export_wizard_views.xml',
        'views/ordre_paiement_views.xml',
        'views/depense_urgence_views.xml',
        'views/convention_engagement_views.xml',
        'views/marche_engagement_views.xml',
        'views/tableau_engagement_views.xml',
        'views/tableau_engagement_export_wizard_views.xml',
        'views/journal_financier_views.xml',
        'views/journal_financier_export_wizard_views.xml',
        'views/situation_tresorerie_views.xml',
        'views/dashboard_views.xml',
        'views/menu.xml',
    ],
    
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}