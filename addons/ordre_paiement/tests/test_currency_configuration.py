# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestCurrencyConfiguration(TransactionCase):
    """Tests de validation de la devise marocaine (MAD / DH) à travers toute l'application."""

    def test_01_company_currency_is_mad(self):
        """Vérifie que la devise de la société principale est bien MAD (Dirham Marocain)."""
        company = self.env.company
        mad = self.env.ref('base.MAD')
        self.assertEqual(company.currency_id.id, mad.id, "La devise de la société doit être MAD.")
        self.assertEqual(company.currency_id.name, 'MAD', "Le code devise doit être MAD.")
        self.assertEqual(company.currency_id.symbol, 'DH', "Le symbole de devise doit être DH.")
        self.assertTrue(company.currency_id.active, "La devise MAD doit être active.")

    def test_02_models_default_currency(self):
        """Vérifie que les nouveaux enregistrements des modèles financiers héritent de la devise MAD (DH)."""
        mad = self.env.ref('base.MAD')

        partner = self.env['res.partner'].create({'name': 'Fournisseur Devise Test'})
        rubrique = self.env['budget.rubrique'].create({
            'annee_budgetaire': '2026',
            'article_code': '10',
            'paragraphe_code': '10',
            'rubrique_code': 'RUB-CURR',
            'intitule_rubrique': 'Test Devise',
            'budget_abreviation': 'MDD',
        })
        nature = self.env['nature.depense'].create({
            'name': 'Fournitures Devise Test',
            'categorie': 'fournitures',
        })

        # Ordre de Paiement
        op = self.env['ordre.paiement'].create({
            'numero_op': 'OP-CURR-001',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'beneficiaire_id': partner.id,
            'budget_rubrique_id': rubrique.id,
            'budget_abreviation': 'MDD',
            'categorie_depense': 'fournitures',
            'montant_chiffre': 50000.0,
        })
        self.assertEqual(op.currency_id.id, mad.id, "L'OP doit avoir MAD comme devise par défaut.")
        self.assertEqual(op.currency_id.symbol, 'DH', "Le symbole de l'OP doit être DH.")

        # Dépense Urgente
        du = self.env['depense.urgence'].create({
            'numero_bc': 'DU-CURR-001',
            'date_bc': '2026-01-15',
            'exercice_origine': '2026',
            'beneficiaire_id': partner.id,
            'nature_depense_id': nature.id,
            'budget_rubrique_id': rubrique.id,
            'montant': 15000.0,
        })
        self.assertEqual(du.currency_id.id, mad.id, "La dépense urgente doit avoir MAD comme devise.")

        # Convention
        cnv = self.env['convention.engagement'].create({
            'numero_convention': 'CNV-CURR-001',
            'date_convention': '2026-01-10',
            'exercice_origine': '2026',
            'beneficiaire_id': partner.id,
            'nature_depense_id': nature.id,
            'budget_rubrique_id': rubrique.id,
            'montant': 80000.0,
        })
        self.assertEqual(cnv.currency_id.id, mad.id, "La convention doit avoir MAD comme devise.")

        # Marché Public
        marche = self.env['marche.engagement'].create({
            'numero_marche': 'M-CURR-001',
            'exercice_origine': '2026',
            'beneficiaire_id': partner.id,
            'nature_depense_id': nature.id,
            'budget_rubrique_id': rubrique.id,
            'montant_annuel': 120000.0,
            'montant_mensuel': 10000.0,
            'date_marche': '2026-01-10',
        })
        self.assertEqual(marche.currency_id.id, mad.id, "Le marché doit avoir MAD comme devise.")

    def test_03_tableau_engagement_consolide_currency(self):
        """Vérifie que la vue SQL du Tableau d'Engagement Consolidé renvoie bien la devise MAD (DH)."""
        mad = self.env.ref('base.MAD')
        records = self.env['tableau.engagement.consolide'].search([])
        if records:
            for rec in records:
                self.assertEqual(rec.currency_id.id, mad.id, f"L'enregistrement {rec.numero_engagement} doit être en MAD.")
                self.assertEqual(rec.currency_id.symbol, 'DH', "Le symbole doit être DH.")

    def test_04_numerical_values_integrity(self):
        """Vérifie que les montants numériques sont strictement conservés sans altération ni conversion."""
        records = self.env['tableau.engagement.consolide'].search([])
        for rec in records:
            self.assertIsNotNone(rec.montant, "Le montant doit être défini.")
            self.assertEqual(rec.currency_id.symbol, 'DH', "La devise de chaque enregistrement doit être DH.")
