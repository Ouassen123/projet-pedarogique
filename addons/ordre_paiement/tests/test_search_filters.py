# -*- coding: utf-8 -*-

from odoo.tests import common, tagged
from datetime import datetime, timedelta


@tagged('post_install', '-at_install')
class TestSearchFilters(common.TransactionCase):
    """Tests pour les filtres de recherche d'ordres de paiement (US-OP-001)"""

    def setUp(self):
        super(TestSearchFilters, self).setUp()
        self.ordre_paiement_model = self.env['ordre.paiement']
        self.budget_rubrique_model = self.env['budget.rubrique']
        self.nature_depense_model = self.env['nature.depense']
        self.beneficiaire_model = self.env['res.partner']
        
        # Créer des données de test
        self.budget_rubrique = self.budget_rubrique_model.create({
            'annee_budgetaire': '2026',
            'article_code': '01',
            'paragraphe_code': '01',
            'rubrique_code': '01',
            'intitule_rubrique': 'Test Rubrique',
        })
        
        self.nature_depense_fournitures = self.nature_depense_model.create({
            'name': 'Fournitures',
            'categorie': 'fournitures',
            'retenue_source': False,
        })
        
        self.nature_depense_services = self.nature_depense_model.create({
            'name': 'Services',
            'categorie': 'services',
            'retenue_source': False,
        })
        
        self.beneficiaire_1 = self.beneficiaire_model.create({
            'name': 'Beneficiary 1',
            'is_company': True,
        })
        
        self.beneficiaire_2 = self.beneficiaire_model.create({
            'name': 'Beneficiary 2',
            'is_company': True,
        })
        
        # Créer des OP de test
        self.op_draft_fournitures = self.ordre_paiement_model.create({
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense_fournitures.id,
            'beneficiaire_id': self.beneficiaire_1.id,
            'categorie_depense': 'fournitures',
            'montant_chiffre': 1000.0,
            'state': 'draft',
            'date_op': datetime.now().strftime('%Y-%m-%d'),
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'budget_abreviation': 'MDD',
        })
        
        self.op_submitted_services = self.ordre_paiement_model.create({
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense_services.id,
            'beneficiaire_id': self.beneficiaire_2.id,
            'categorie_depense': 'services',
            'montant_chiffre': 2000.0,
            'state': 'submitted',
            'date_op': (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d'),
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'budget_abreviation': 'MDD',
        })
        
        self.op_approved_1 = self.ordre_paiement_model.create({
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense_fournitures.id,
            'beneficiaire_id': self.beneficiaire_1.id,
            'categorie_depense': 'fournitures',
            'montant_chiffre': 3000.0,
            'state': 'approved_1',
            'date_op': (datetime.now() - timedelta(days=2)).strftime('%Y-%m-%d'),
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'budget_abreviation': 'MDD',
        })
        self.test_op_ids = [self.op_draft_fournitures.id, self.op_submitted_services.id, self.op_approved_1.id]

    def test_01_search_view_exists(self):
        """Test que la search view existe"""
        search_view = self.env.ref('ordre_paiement.view_ordre_paiement_search', raise_if_not_found=False)
        self.assertTrue(search_view, "La search view doit exister")

    def test_02_filter_by_state(self):
        """Test des filtres par état"""
        # Filtre par état draft
        ops_draft = self.ordre_paiement_model.search([('id', 'in', self.test_op_ids), ('state', '=', 'draft')])
        self.assertEqual(len(ops_draft), 1, "Il doit y avoir 1 OP en brouillon")
        self.assertEqual(ops_draft.id, self.op_draft_fournitures.id)
        
        # Filtre par état submitted
        ops_submitted = self.ordre_paiement_model.search([('id', 'in', self.test_op_ids), ('state', '=', 'submitted')])
        self.assertEqual(len(ops_submitted), 1, "Il doit y avoir 1 OP soumis")
        self.assertEqual(ops_submitted.id, self.op_submitted_services.id)
        
        # Filtre par état approved_1
        ops_approved_1 = self.ordre_paiement_model.search([('id', 'in', self.test_op_ids), ('state', '=', 'approved_1')])
        self.assertEqual(len(ops_approved_1), 1, "Il doit y avoir 1 OP approuvé niveau 1")
        self.assertEqual(ops_approved_1.id, self.op_approved_1.id)

    def test_03_filter_by_categorie(self):
        """Test des filtres par catégorie"""
        # Filtre par catégorie fournitures
        ops_fournitures = self.ordre_paiement_model.search([('id', 'in', self.test_op_ids), ('categorie_depense', '=', 'fournitures')])
        self.assertEqual(len(ops_fournitures), 2, "Il doit y avoir 2 OP de catégorie fournitures")
        
        # Filtre par catégorie services
        ops_services = self.ordre_paiement_model.search([('id', 'in', self.test_op_ids), ('categorie_depense', '=', 'services')])
        self.assertEqual(len(ops_services), 1, "Il doit y avoir 1 OP de catégorie services")
        self.assertEqual(ops_services.id, self.op_submitted_services.id)

    def test_04_filter_by_beneficiaire(self):
        """Test des filtres par bénéficiaire"""
        # Filtre par bénéficiaire 1
        ops_ben1 = self.ordre_paiement_model.search([('id', 'in', self.test_op_ids), ('beneficiaire_id', '=', self.beneficiaire_1.id)])
        self.assertEqual(len(ops_ben1), 2, "Il doit y avoir 2 OP pour le bénéficiaire 1")
        
        # Filtre par bénéficiaire 2
        ops_ben2 = self.ordre_paiement_model.search([('id', 'in', self.test_op_ids), ('beneficiaire_id', '=', self.beneficiaire_2.id)])
        self.assertEqual(len(ops_ben2), 1, "Il doit y avoir 1 OP pour le bénéficiaire 2")
        self.assertEqual(ops_ben2.id, self.op_submitted_services.id)

    def test_05_filter_by_date(self):
        """Test des filtres par date"""
        today = datetime.now().strftime('%Y-%m-%d')
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        # Filtre par date aujourd'hui
        ops_today = self.ordre_paiement_model.search([('id', 'in', self.test_op_ids), ('date_op', '=', today)])
        self.assertEqual(len(ops_today), 1, "Il doit y avoir 1 OP créé aujourd'hui")
        self.assertEqual(ops_today.id, self.op_draft_fournitures.id)
        
        # Filtre par date hier
        ops_yesterday = self.ordre_paiement_model.search([('id', 'in', self.test_op_ids), ('date_op', '=', yesterday)])
        self.assertEqual(len(ops_yesterday), 1, "Il doit y avoir 1 OP créé hier")
        self.assertEqual(ops_yesterday.id, self.op_submitted_services.id)

    def test_06_combined_filters(self):
        """Test des filtres combinés"""
        # Filtre combiné : état draft ET catégorie fournitures
        ops_combined = self.ordre_paiement_model.search([
            ('id', 'in', self.test_op_ids),
            ('state', '=', 'draft'),
            ('categorie_depense', '=', 'fournitures')
        ])
        self.assertEqual(len(ops_combined), 1, "Il doit y avoir 1 OP en brouillon de catégorie fournitures")
        self.assertEqual(ops_combined.id, self.op_draft_fournitures.id)
        
        # Filtre combiné : état submitted ET bénéficiaire 2
        ops_combined_2 = self.ordre_paiement_model.search([
            ('id', 'in', self.test_op_ids),
            ('state', '=', 'submitted'),
            ('beneficiaire_id', '=', self.beneficiaire_2.id)
        ])
        self.assertEqual(len(ops_combined_2), 1, "Il doit y avoir 1 OP soumis pour le bénéficiaire 2")
        self.assertEqual(ops_combined_2.id, self.op_submitted_services.id)


    def test_07_group_by_state(self):
        """Test du groupement par état"""
        # Groupement par état
        ops_grouped = self.ordre_paiement_model.read_group(
            [('id', 'in', [self.op_draft_fournitures.id, self.op_submitted_services.id, self.op_approved_1.id])],
            ['state'],
            ['state']
        )
        self.assertEqual(len(ops_grouped), 3, "Il doit y avoir 3 groupes par état")

    def test_08_search_by_numero_op(self):
        """Test de la recherche par numéro d'OP"""
        # Recherche par numéro d'OP spécifique
        op_by_numero = self.ordre_paiement_model.search([('numero_op', '=', self.op_draft_fournitures.numero_op)])
        self.assertGreaterEqual(len(op_by_numero), 1, "Il doit y avoir au moins 1 OP avec ce numéro")

    def test_09_search_by_montant(self):
        """Test de la recherche par montant"""
        # Recherche par montant
        ops_by_montant = self.ordre_paiement_model.search([('montant_chiffre', '=', 2000.0)])
        self.assertGreaterEqual(len(ops_by_montant), 1, "Il doit y avoir au moins 1 OP avec ce montant")
