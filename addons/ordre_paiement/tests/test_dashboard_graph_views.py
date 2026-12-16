# -*- coding: utf-8 -*-

from datetime import date, timedelta
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError


@tagged('post_install', '-at_install')
class TestDashboardGraphViews(TransactionCase):
    """Tests unitaires et d'intégration pour US-DASH-002 (Graphiques Interactifs)."""

    @classmethod
    def setUpClass(cls):
        super(TestDashboardGraphViews, cls).setUpClass()

        cls.partner_fournisseur = cls.env['res.partner'].create({
            'name': 'Fournisseur Graph Test',
            'supplier_rank': 1,
        })

        cls.partner_autre = cls.env['res.partner'].create({
            'name': 'Fournisseur Autre Graph',
            'supplier_rank': 1,
        })

        cls.rubrique_1 = cls.env['budget.rubrique'].create({
            'annee_budgetaire': '2025',
            'article_code': '10',
            'paragraphe_code': '10',
            'rubrique_code': 'RUB-G1',
            'intitule_rubrique': 'Fournitures Graph Test',
            'budget_abreviation': 'MDD',
        })

        cls.rubrique_2 = cls.env['budget.rubrique'].create({
            'annee_budgetaire': '2025',
            'article_code': '20',
            'paragraphe_code': '20',
            'rubrique_code': 'RUB-G2',
            'intitule_rubrique': 'Services Graph Test',
            'budget_abreviation': 'PERS',
        })

        # Création d'un jeu de données d'OP contrôlé
        cls.op_draft = cls.env['ordre.paiement'].create({
            'numero_op': 'OP-G-001',
            'date_op': date(2025, 1, 15),
            'exercice_origine': '2025',
            'exercice_budgetaire': '2025',
            'type_compte': 'exploitation',
            'beneficiaire_id': cls.partner_fournisseur.id,
            'budget_rubrique_id': cls.rubrique_1.id,
            'budget_abreviation': 'MDD',
            'categorie_depense': 'fournitures',
            'montant_chiffre': 10000.0,
            'state': 'draft',
        })

        cls.op_submitted = cls.env['ordre.paiement'].create({
            'numero_op': 'OP-G-002',
            'date_op': date(2025, 2, 20),
            'exercice_origine': '2025',
            'exercice_budgetaire': '2025',
            'type_compte': 'exploitation',
            'beneficiaire_id': cls.partner_fournisseur.id,
            'budget_rubrique_id': cls.rubrique_1.id,
            'budget_abreviation': 'MDD',
            'categorie_depense': 'fournitures',
            'montant_chiffre': 20000.0,
            'state': 'submitted',
        })

        cls.op_paid = cls.env['ordre.paiement'].create({
            'numero_op': 'OP-G-003',
            'date_op': date(2025, 2, 25),
            'exercice_origine': '2025',
            'exercice_budgetaire': '2025',
            'type_compte': 'fond_propre',
            'beneficiaire_id': cls.partner_autre.id,
            'budget_rubrique_id': cls.rubrique_2.id,
            'budget_abreviation': 'PERS',
            'categorie_depense': 'services',
            'montant_chiffre': 30000.0,
            'state': 'paid',
        })

        cls.op_cancel = cls.env['ordre.paiement'].create({
            'numero_op': 'OP-G-004',
            'date_op': date(2024, 11, 10),
            'exercice_origine': '2024',
            'exercice_budgetaire': '2024',
            'type_compte': 'exploitation',
            'beneficiaire_id': cls.partner_fournisseur.id,
            'budget_rubrique_id': cls.rubrique_1.id,
            'budget_abreviation': 'MDD',
            'categorie_depense': 'fournitures',
            'montant_chiffre': 5000.0,
            'state': 'cancel',
        })

    def test_01_graph_views_exist_and_valid(self):
        """Vérifie que les 4 vues graphiques XML existent et se chargent sans erreur."""
        views_to_check = [
            'ordre_paiement.view_ordre_paiement_graph',
            'ordre_paiement.view_ordre_paiement_graph_state',
            'ordre_paiement.view_ordre_paiement_graph_period',
            'ordre_paiement.view_ordre_paiement_graph_budget',
        ]
        for xml_id in views_to_check:
            view = self.env.ref(xml_id)
            self.assertTrue(view.exists(), f"La vue {xml_id} doit exister.")
            self.assertEqual(view.type, 'graph', f"La vue {xml_id} doit être de type graph.")
            # Vérifie que l'architecture XML est bien parsée
            self.assertIn('<graph', view.arch)

    def test_02_pivot_view_exists_and_valid(self):
        """Vérifie que la vue Pivot XML existe et se charge sans erreur."""
        pivot_view = self.env.ref('ordre_paiement.view_ordre_paiement_pivot')
        self.assertTrue(pivot_view.exists(), "La vue pivot doit exister.")
        self.assertEqual(pivot_view.type, 'pivot', "La vue doit être de type pivot.")
        self.assertIn('<pivot', pivot_view.arch)
        self.assertIn('budget_rubrique_id', pivot_view.arch)
        self.assertIn('state', pivot_view.arch)

    def test_03_graph_actions_and_view_modes(self):
        """Vérifie que l'action principale et les actions graphiques dédiées sont configurées."""
        main_action = self.env.ref('ordre_paiement.action_ordre_paiement')
        self.assertIn('graph', main_action.view_mode, "L'action principale doit inclure le mode graph.")
        self.assertIn('pivot', main_action.view_mode, "L'action principale doit inclure le mode pivot.")

        action_state = self.env.ref('ordre_paiement.action_ordre_paiement_graph_state')
        self.assertEqual(action_state.res_model, 'ordre.paiement')
        self.assertIn('graph', action_state.view_mode)

        action_period = self.env.ref('ordre_paiement.action_ordre_paiement_graph_period')
        self.assertEqual(action_period.res_model, 'ordre.paiement')
        self.assertIn('graph', action_period.view_mode)

        action_budget = self.env.ref('ordre_paiement.action_ordre_paiement_graph_budget')
        self.assertEqual(action_budget.res_model, 'ordre.paiement')
        self.assertIn('graph', action_budget.view_mode)

        action_pivot = self.env.ref('ordre_paiement.action_ordre_paiement_pivot')
        self.assertEqual(action_pivot.res_model, 'ordre.paiement')
        self.assertIn('pivot', action_pivot.view_mode)

    def test_04_dashboard_action_view_graph_state(self):
        """Vérifie l'action dashboard d'ouverture du graphique camembert par état."""
        dashboard = self.env['ordre.paiement.dashboard'].create({
            'periode_type': 'exercice',
            'exercice_budgetaire': '2025',
        })
        res = dashboard.action_view_graph_state()
        self.assertEqual(res['type'], 'ir.actions.act_window')
        self.assertEqual(res['res_model'], 'ordre.paiement')
        self.assertIn(('exercice_budgetaire', '=', '2025'), res['domain'])
        # Vérifie que la vue retournée est bien le graphique par état
        view_ids = [v[0] for v in res['views']]
        expected_view_id = self.env.ref('ordre_paiement.view_ordre_paiement_graph_state').id
        self.assertIn(expected_view_id, view_ids)

    def test_05_dashboard_action_view_graph_period(self):
        """Vérifie l'action dashboard d'ouverture du graphique chronologique des montants."""
        dashboard = self.env['ordre.paiement.dashboard'].create({
            'periode_type': 'custom',
            'date_debut': date(2025, 1, 1),
            'date_fin': date(2025, 12, 31),
        })
        res = dashboard.action_view_graph_period()
        self.assertEqual(res['type'], 'ir.actions.act_window')
        self.assertEqual(res['res_model'], 'ordre.paiement')
        self.assertIn(('date_op', '>=', date(2025, 1, 1)), res['domain'])
        self.assertIn(('date_op', '<=', date(2025, 12, 31)), res['domain'])
        view_ids = [v[0] for v in res['views']]
        expected_view_id = self.env.ref('ordre_paiement.view_ordre_paiement_graph_period').id
        self.assertIn(expected_view_id, view_ids)

    def test_06_dashboard_action_view_graph_budget(self):
        """Vérifie l'action dashboard d'ouverture du graphique barres d'utilisation budgétaire."""
        dashboard = self.env['ordre.paiement.dashboard'].create({
            'periode_type': 'all',
            'type_compte': 'exploitation',
        })
        res = dashboard.action_view_graph_budget()
        self.assertEqual(res['type'], 'ir.actions.act_window')
        self.assertEqual(res['res_model'], 'ordre.paiement')
        self.assertIn(('type_compte', '=', 'exploitation'), res['domain'])
        view_ids = [v[0] for v in res['views']]
        expected_view_id = self.env.ref('ordre_paiement.view_ordre_paiement_graph_budget').id
        self.assertIn(expected_view_id, view_ids)

    def test_07_dashboard_action_view_pivot(self):
        """Vérifie l'action dashboard d'ouverture de l'analyse pivot."""
        dashboard = self.env['ordre.paiement.dashboard'].create({
            'periode_type': 'exercice',
            'exercice_budgetaire': '2025',
            'beneficiaire_id': self.partner_fournisseur.id,
        })
        res = dashboard.action_view_pivot()
        self.assertEqual(res['type'], 'ir.actions.act_window')
        self.assertEqual(res['res_model'], 'ordre.paiement')
        self.assertIn(('exercice_budgetaire', '=', '2025'), res['domain'])
        self.assertIn(('beneficiaire_id', '=', self.partner_fournisseur.id), res['domain'])
        view_ids = [v[0] for v in res['views']]
        expected_view_id = self.env.ref('ordre_paiement.view_ordre_paiement_pivot').id
        self.assertIn(expected_view_id, view_ids)

    def test_08_data_aggregation_by_state(self):
        """Vérifie les agrégations par état pour le graphique camembert."""
        # Filtré sur 2025
        ops_2025 = self.env['ordre.paiement'].search([('exercice_budgetaire', '=', '2025')])
        self.assertEqual(len(ops_2025), 3)

        draft_ops = ops_2025.filtered(lambda r: r.state == 'draft')
        submitted_ops = ops_2025.filtered(lambda r: r.state == 'submitted')
        paid_ops = ops_2025.filtered(lambda r: r.state == 'paid')

        self.assertEqual(len(draft_ops), 1)
        self.assertEqual(len(submitted_ops), 1)
        self.assertEqual(len(paid_ops), 1)

    def test_09_data_aggregation_by_rubrique(self):
        """Vérifie les agrégations par rubrique budgétaire pour l'histogramme en barres."""
        ops_rubrique_1 = self.env['ordre.paiement'].search([('budget_rubrique_id', '=', self.rubrique_1.id)])
        total_brut_rub_1 = sum(ops_rubrique_1.mapped('montant_chiffre'))
        # OP-G-001 (10000) + OP-G-002 (20000) + OP-G-004 (5000) = 35000
        self.assertEqual(total_brut_rub_1, 35000.0)

        ops_rubrique_2 = self.env['ordre.paiement'].search([('budget_rubrique_id', '=', self.rubrique_2.id)])
        total_brut_rub_2 = sum(ops_rubrique_2.mapped('montant_chiffre'))
        self.assertEqual(total_brut_rub_2, 30000.0)

    def test_10_financial_measures_consistency(self):
        """Vérifie la cohérence des mesures financières (Brut, Net, RAS) pour les graphiques."""
        op_sans_ras = self.op_draft
        self.assertEqual(op_sans_ras.montant_chiffre, 10000.0)
        self.assertEqual(op_sans_ras.ras_75, 0.0)
        self.assertEqual(op_sans_ras.montant_a_payer, 10000.0)

        # Avec nature de dépense soumise à RAS
        nature_ras = self.env['nature.depense'].create({
            'name': 'Prestation Soumise RAS Graph',
            'categorie': 'services',
            'retenue_source': True,
        })
        op_avec_ras = self.env['ordre.paiement'].create({
            'numero_op': 'OP-G-RAS-001',
            'date_op': date(2025, 3, 1),
            'exercice_origine': '2025',
            'exercice_budgetaire': '2025',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.partner_fournisseur.id,
            'budget_rubrique_id': self.rubrique_1.id,
            'budget_abreviation': 'MDD',
            'nature_depense_id': nature_ras.id,
            'categorie_depense': 'services',
            'montant_chiffre': 10000.0,
            'state': 'draft',
        })
        self.assertEqual(op_avec_ras.montant_chiffre, 10000.0)
        self.assertEqual(op_avec_ras.ras_75, 750.0)
        self.assertEqual(op_avec_ras.montant_a_payer, 10250.0)
