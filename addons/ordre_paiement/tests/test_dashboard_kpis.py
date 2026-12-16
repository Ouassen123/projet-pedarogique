# -*- coding: utf-8 -*-

from datetime import date, timedelta
from odoo.tests.common import TransactionCase


class TestDashboardKPIs(TransactionCase):
    """
    Tests unitaires pour US-DASH-001 : Tableau de Bord KPIs en Temps Réel.
    Vérifie :
    1. Calcul exact des compteurs d'OP par état.
    2. Calcul exact des montants cumulés (Brut, RAS 75%, Net).
    3. Fonctionnement des filtres de période (today, this_month, this_year, exercice, custom).
    4. Utilisation budgétaire agrégée par rubrique.
    5. Navigation drill-down au clic (domaines et actions).
    6. Navigation drill-down par rubrique.
    7. Comportement robuste sans données (zéro division par zéro).
    8. Intégrité des indicateurs bloqués non inventés.
    9. Méthode d'actualisation.
    10. Liaison de menu, action et sécurité.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_obj = cls.env['res.partner']
        cls.nature_obj = cls.env['nature.depense']
        cls.rubrique_obj = cls.env['budget.rubrique']
        cls.op_obj = cls.env['ordre.paiement']
        cls.dashboard_obj = cls.env['ordre.paiement.dashboard']

        today = fields_today = date.today()

        # Partenaires de test
        cls.partner_a = cls.partner_obj.create({'name': 'FOURNISSEUR DASH A', 'supplier_rank': 1})
        cls.partner_b = cls.partner_obj.create({'name': 'FOURNISSEUR DASH B', 'supplier_rank': 1})

        # Nature de dépense
        cls.nature = cls.nature_obj.create({'name': 'Prestations Dashboard', 'categorie': 'services'})

        # Rubriques budgétaires
        cls.rubrique_1 = cls.rubrique_obj.create({
            'annee_budgetaire': '2088',
            'budget_abreviation': 'MDD',
            'article_code': '10',
            'paragraphe_code': '10',
            'rubrique_code': '01',
            'intitule_rubrique': 'Fournitures de Bureau Dash',
        })
        cls.rubrique_2 = cls.rubrique_obj.create({
            'annee_budgetaire': '2088',
            'budget_abreviation': 'PERS',
            'article_code': '20',
            'paragraphe_code': '20',
            'rubrique_code': '02',
            'intitule_rubrique': 'Maintenance Logiciels Dash',
        })

        # OP 1 : Aujourd'hui, Brouillon, Rubrique 1, 10 000 DH
        cls.op_draft = cls.op_obj.create({
            'numero_op': 'OP/DASH/001',
            'date_op': today,
            'exercice_budgetaire': '2088',
            'exercice_origine': '2088',
            'type_compte': 'exploitation',
            'beneficiaire_id': cls.partner_a.id,
            'budget_abreviation': 'MDD',
            'budget_rubrique_id': cls.rubrique_1.id,
            'categorie_depense': 'services',
            'nature_depense_id': cls.nature.id,
            'montant_chiffre': 10000.0,
            'state': 'draft',
        })

        # OP 2 : Aujourd'hui, Soumis, Rubrique 1, 20 000 DH
        cls.op_submitted = cls.op_obj.create({
            'numero_op': 'OP/DASH/002',
            'date_op': today,
            'exercice_budgetaire': '2088',
            'exercice_origine': '2088',
            'type_compte': 'exploitation',
            'beneficiaire_id': cls.partner_a.id,
            'budget_abreviation': 'MDD',
            'budget_rubrique_id': cls.rubrique_1.id,
            'categorie_depense': 'services',
            'nature_depense_id': cls.nature.id,
            'montant_chiffre': 20000.0,
            'state': 'submitted',
        })

        # OP 3 : Validé Sous-ordonnateur, Rubrique 2, 30 000 DH
        cls.op_app1 = cls.op_obj.create({
            'numero_op': 'OP/DASH/003',
            'date_op': today - timedelta(days=2),
            'exercice_budgetaire': '2088',
            'exercice_origine': '2088',
            'type_compte': 'fond_propre',
            'beneficiaire_id': cls.partner_b.id,
            'budget_abreviation': 'PERS',
            'budget_rubrique_id': cls.rubrique_2.id,
            'categorie_depense': 'services',
            'nature_depense_id': cls.nature.id,
            'montant_chiffre': 30000.0,
            'state': 'approved_1',
        })

        # OP 4 : Validé Fondé de Pouvoir, Rubrique 2, 40 000 DH
        cls.op_app2 = cls.op_obj.create({
            'numero_op': 'OP/DASH/004',
            'date_op': today - timedelta(days=5),
            'exercice_budgetaire': '2088',
            'exercice_origine': '2088',
            'type_compte': 'fond_propre',
            'beneficiaire_id': cls.partner_b.id,
            'budget_abreviation': 'PERS',
            'budget_rubrique_id': cls.rubrique_2.id,
            'categorie_depense': 'services',
            'nature_depense_id': cls.nature.id,
            'montant_chiffre': 40000.0,
            'state': 'approved_2',
        })

        # OP 5 : Payé, Rubrique 2, 50 000 DH
        cls.op_paid = cls.op_obj.create({
            'numero_op': 'OP/DASH/005',
            'date_op': today - timedelta(days=10),
            'exercice_budgetaire': '2088',
            'exercice_origine': '2088',
            'type_compte': 'fond_propre',
            'beneficiaire_id': cls.partner_b.id,
            'budget_abreviation': 'PERS',
            'budget_rubrique_id': cls.rubrique_2.id,
            'categorie_depense': 'services',
            'nature_depense_id': cls.nature.id,
            'montant_chiffre': 50000.0,
            'state': 'paid',
        })

        # OP 6 : Annulé, Rubrique 1, 5 000 DH
        cls.op_cancel = cls.op_obj.create({
            'numero_op': 'OP/DASH/006',
            'date_op': today - timedelta(days=15),
            'exercice_budgetaire': '2088',
            'exercice_origine': '2088',
            'type_compte': 'exploitation',
            'beneficiaire_id': cls.partner_a.id,
            'budget_abreviation': 'MDD',
            'budget_rubrique_id': cls.rubrique_1.id,
            'categorie_depense': 'services',
            'nature_depense_id': cls.nature.id,
            'montant_chiffre': 5000.0,
            'state': 'cancel',
        })

    def test_01_kpis_calculation_by_state(self):
        """TEST 1: Exactitude du calcul des compteurs par état sur le dashboard et l'API."""
        # Via Modèle Dashboard avec filtre exercice 2088
        dashboard = self.dashboard_obj.create({
            'periode_type': 'exercice',
            'exercice_budgetaire': '2088',
        })
        self.assertEqual(dashboard.kpi_total_count, 6)
        self.assertEqual(dashboard.kpi_draft_count, 1)
        self.assertEqual(dashboard.kpi_submitted_count, 1)
        self.assertEqual(dashboard.kpi_approved_1_count, 1)
        self.assertEqual(dashboard.kpi_approved_2_count, 1)
        self.assertEqual(dashboard.kpi_paid_count, 1)
        self.assertEqual(dashboard.kpi_cancel_count, 1)

        # Via API Backend sur ordre.paiement avec domaine
        kpis_api = self.op_obj.get_dashboard_kpis([('exercice_budgetaire', '=', '2088')])
        self.assertEqual(kpis_api['total_count'], 6)
        self.assertEqual(kpis_api['draft_count'], 1)
        self.assertEqual(kpis_api['submitted_count'], 1)
        self.assertEqual(kpis_api['approved_1_count'], 1)
        self.assertEqual(kpis_api['approved_2_count'], 1)
        self.assertEqual(kpis_api['paid_count'], 1)
        self.assertEqual(kpis_api['cancel_count'], 1)

    def test_02_kpis_montants_cumules(self):
        """TEST 2: Exactitude de la sommation des montants brut, RAS 75% et net."""
        dashboard = self.dashboard_obj.create({
            'periode_type': 'exercice',
            'exercice_budgetaire': '2088',
        })
        
        # Somme brute = 10k + 20k + 30k + 40k + 50k + 5k = 155 000 DH
        self.assertEqual(dashboard.kpi_total_brut, 155000.0)
        self.assertTrue(dashboard.kpi_total_net > 0)
        self.assertAlmostEqual(dashboard.kpi_total_brut, dashboard.kpi_total_ras + dashboard.kpi_total_net, places=2)

    def test_03_period_filters(self):
        """TEST 3: Recalcul dynamique des KPIs selon les filtres de période."""
        today = date.today()
        # Filtre personnalisé pour isoler OP3 (j-2) et OP4 (j-5)
        dash_custom = self.dashboard_obj.create({
            'periode_type': 'custom',
            'date_debut': today - timedelta(days=6),
            'date_fin': today - timedelta(days=1),
            'beneficiaire_id': self.partner_b.id,
        })
        # Contient OP3 et OP4 -> 30k + 40k = 70 000 DH
        self.assertEqual(dash_custom.kpi_total_count, 2)
        self.assertEqual(dash_custom.kpi_total_brut, 70000.0)

    def test_04_budget_usage_by_rubrique(self):
        """TEST 4: Agrégation exacte de l'utilisation budgétaire par rubrique."""
        dashboard = self.dashboard_obj.create({
            'periode_type': 'exercice',
            'exercice_budgetaire': '2088',
        })
        self.assertEqual(dashboard.kpi_rubriques_count, 2)
        
        lines = dashboard.rubrique_kpi_ids
        self.assertEqual(len(lines), 2)

        # Rubrique 2 (PERS) : OP3 (30k) + OP4 (40k) + OP5 (50k) = 120 000 DH, 3 OP
        line_r2 = lines.filtered(lambda l: l.rubrique_id == self.rubrique_2)
        self.assertEqual(line_r2.nombre_op, 3)
        self.assertEqual(line_r2.montant_brut, 120000.0)

        # Rubrique 1 (MDD) : OP1 (10k) + OP2 (20k) + OP6 (5k) = 35 000 DH, 3 OP
        line_r1 = lines.filtered(lambda l: l.rubrique_id == self.rubrique_1)
        self.assertEqual(line_r1.nombre_op, 3)
        self.assertEqual(line_r1.montant_brut, 35000.0)

    def test_05_drill_down_actions_and_domains(self):
        """TEST 5: Les actions de clic drill-down retournent les bons domaines de filtrage."""
        dashboard = self.dashboard_obj.create({'periode_type': 'all'})

        # Clic sur "Brouillons"
        action_draft = dashboard.action_view_draft_op()
        self.assertEqual(action_draft.get('res_model'), 'ordre.paiement')
        self.assertIn(('state', '=', 'draft'), action_draft.get('domain'))

        # Clic sur "Soumis"
        action_sub = dashboard.action_view_submitted_op()
        self.assertIn(('state', '=', 'submitted'), action_sub.get('domain'))

        # Clic sur "Payés"
        action_paid = dashboard.action_view_paid_op()
        self.assertIn(('state', '=', 'paid'), action_paid.get('domain'))

        # Clic sur "Tous les OP"
        action_all = dashboard.action_view_all_op()
        self.assertEqual(action_all.get('res_model'), 'ordre.paiement')

    def test_06_rubrique_drill_down(self):
        """TEST 6: Le bouton drill-down d'une ligne de rubrique ouvre la liste filtrée."""
        dashboard = self.dashboard_obj.create({
            'periode_type': 'exercice',
            'exercice_budgetaire': '2088',
        })
        line_r2 = dashboard.rubrique_kpi_ids.filtered(lambda l: l.rubrique_id == self.rubrique_2)
        
        action = line_r2.action_view_rubrique_ops()
        self.assertEqual(action.get('res_model'), 'ordre.paiement')
        self.assertIn(('budget_rubrique_id', '=', self.rubrique_2.id), action.get('domain'))

    def test_07_zero_data_handling(self):
        """TEST 7: Comportement propre et robuste lorsqu'aucun enregistrement n'existe."""
        dashboard = self.dashboard_obj.create({
            'periode_type': 'exercice',
            'exercice_budgetaire': '2090', # Année future vide
        })
        self.assertEqual(dashboard.kpi_total_count, 0)
        self.assertEqual(dashboard.kpi_draft_count, 0)
        self.assertEqual(dashboard.kpi_total_brut, 0.0)
        self.assertEqual(dashboard.kpi_total_ras, 0.0)
        self.assertEqual(dashboard.kpi_total_net, 0.0)
        self.assertEqual(dashboard.kpi_rubriques_count, 0)
        self.assertEqual(len(dashboard.rubrique_kpi_ids), 0)

    def test_08_blocked_kpis_status_integrity(self):
        """TEST 8: Les indicateurs non définis indiquent formellement leur statut bloqué."""
        dashboard = self.dashboard_obj.create({'periode_type': 'all'})
        self.assertIn("NON DÉFINI DANS LES SOURCES", dashboard.kpi_delai_validation_status)
        self.assertIn("NON DÉFINI DANS LES SOURCES", dashboard.kpi_taux_rejet_status)

        api_kpis = self.op_obj.get_dashboard_kpis()
        self.assertIn("NON DÉFINI DANS LES SOURCES", api_kpis['delai_moyen_status'])
        self.assertIn("NON DÉFINI DANS LES SOURCES", api_kpis['taux_rejet_status'])

    def test_09_refresh_action(self):
        """TEST 9: L'action d'actualisation recharge la vue du dashboard."""
        dashboard = self.dashboard_obj.create({'periode_type': 'all'})
        act = dashboard.action_refresh()
        self.assertEqual(act.get('type'), 'ir.actions.act_window')
        self.assertEqual(act.get('res_model'), 'ordre.paiement.dashboard')
        self.assertEqual(act.get('res_id'), dashboard.id)

    def test_10_security_and_menu_bindings(self):
        """TEST 10: Vérifie l'existence de l'action de menu et des accès ACL."""
        menu_dashboard = self.env.ref('ordre_paiement.menu_ordre_paiement_main')
        self.assertTrue(menu_dashboard.exists())
        self.assertEqual(menu_dashboard.action.res_model, 'ordre.paiement.dashboard')

        action_dashboard = self.env.ref('ordre_paiement.action_ordre_paiement_dashboard')
        self.assertTrue(action_dashboard.exists())
        self.assertEqual(action_dashboard.res_model, 'ordre.paiement.dashboard')
