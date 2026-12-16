# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError, UserError
from datetime import date


class TestMarcheReport(TransactionCase):
    """
    US-MAR-004 : Édition et Documents Récapitulatifs du Marché
    Tests unitaires automatisés pour le rapport QWeb PDF Fiche Marché & Suivi d'Exécution.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.marche_model = cls.env['marche.engagement']
        cls.echeance_model = cls.env['marche.echeance']
        cls.ordre_paiement_model = cls.env['ordre.paiement']
        cls.partner_model = cls.env['res.partner']
        cls.budget_model = cls.env['budget.rubrique']
        cls.nature_model = cls.env['nature.depense']
        cls.report_action_model = cls.env['ir.actions.report']

        # Création des données de base
        cls.beneficiaire = cls.partner_model.create({
            'name': 'ATLAS SERVICES SARL',
            'is_company': True,
        })

        cls.budget_rubrique = cls.budget_model.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'chapitre_numero': '10',
            'article_code': '20',
            'paragraphe_code': '05',
            'rubrique_code': '01',
            'article_intitule': 'SERVICES EXTERIEURS',
            'paragraphe_intitule': 'GARDIENNAGE ET SURVEILLANCE',
            'intitule_rubrique': 'Prestations de Gardiennage des Locaux',
            'code_cgnc': '61110000',
        })

        cls.nature_depense = cls.nature_model.create({
            'name': 'Gardiennage et Sécurité',
            'categorie': 'services_conventions',
            'retenue_source': False,
        })

        # Marché avec échéancier complet sur 2 exercices
        cls.marche_complet = cls.marche_model.create({
            'numero_marche': '08/2026/FSJEST',
            'date_marche': date(2026, 1, 15),
            'date_debut': date(2026, 1, 1),
            'duree_mois': 24,
            'exercice_origine': '2026',
            'beneficiaire_id': cls.beneficiaire.id,
            'budget_rubrique_id': cls.budget_rubrique.id,
            'nature_depense_id': cls.nature_depense.id,
            'montant_annuel': 120000.0,
            'montant_mensuel': 10000.0,
            'rap': 5000.0,
        })

        cls.echeance_1 = cls.echeance_model.create({
            'marche_id': cls.marche_complet.id,
            'sequence': 1,
            'exercice': '2026',
            'date_echeance': date(2026, 12, 31),
            'montant_prevu': 120000.0,
        })

        cls.echeance_2 = cls.echeance_model.create({
            'marche_id': cls.marche_complet.id,
            'sequence': 2,
            'exercice': '2027',
            'date_echeance': date(2027, 12, 31),
            'montant_prevu': 120000.0,
        })

        # OP rattachés
        cls.op_1 = cls.ordre_paiement_model.create({
            'numero_op': 'OP-REP-001',
            'marche_id': cls.marche_complet.id,
            'marche_echeance_id': cls.echeance_1.id,
            'montant_chiffre': 40000.0,
            'type_compte': 'exploitation',
            'state': 'approved_1',
        })

        cls.op_2 = cls.ordre_paiement_model.create({
            'numero_op': 'OP-REP-002',
            'marche_id': cls.marche_complet.id,
            'marche_echeance_id': cls.echeance_1.id,
            'montant_chiffre': 80000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
        })

        cls.op_3 = cls.ordre_paiement_model.create({
            'numero_op': 'OP-REP-003',
            'marche_id': cls.marche_complet.id,
            'marche_echeance_id': cls.echeance_2.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        cls.op_4 = cls.ordre_paiement_model.create({
            'numero_op': 'OP-REP-004',
            'marche_id': cls.marche_complet.id,
            'marche_echeance_id': cls.echeance_2.id,
            'montant_chiffre': 20000.0,
            'type_compte': 'exploitation',
            'state': 'cancel',
        })

        # Marché minimal sans dates et sans échéancier
        cls.marche_simple = cls.marche_model.create({
            'numero_marche': '09/2026/SIMPLE',
            'date_marche': date(2026, 2, 1),
            'exercice_origine': '2026',
            'beneficiaire_id': cls.beneficiaire.id,
            'budget_rubrique_id': cls.budget_rubrique.id,
            'nature_depense_id': cls.nature_depense.id,
            'montant_annuel': 50000.0,
            'montant_mensuel': 4166.67,
        })

    def test_01_action_report_existe(self):
        """TEST 1: L'action de rapport Fiche Marché existe dans ir.actions.report"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement', raise_if_not_found=False)
        self.assertTrue(report_action, "L'action 'action_report_marche_engagement' doit exister.")
        self.assertEqual(report_action.report_type, 'qweb-pdf')

    def test_02_rapport_lie_au_bon_modele(self):
        """TEST 2: Le rapport est correctement rattaché au modèle marche.engagement"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        self.assertEqual(report_action.model, 'marche.engagement')
        self.assertEqual(report_action.report_name, 'ordre_paiement.report_marche_engagement_document')

    def test_03_generation_pdf_valide(self):
        """TEST 3: Génération d'un flux PDF binaire valide pour le marché complet"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        pdf_content, content_type = report_action._render_qweb_pdf(report_action, [self.marche_complet.id])
        self.assertTrue(len(pdf_content) > 0, "Le PDF généré ne doit pas être vide.")
        self.assertIn(content_type, ('pdf', 'html'))

    def test_04_marche_avec_echeancier_rendu_html(self):
        """TEST 4: Rendu HTML/QWeb du marché avec échéancier"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        html_bytes, _ = report_action._render_qweb_html(report_action, [self.marche_complet.id])
        html_content = html_bytes.decode('utf-8')
        self.assertIn("Fiche Récapitulative du Marché Public", html_content)
        self.assertIn("SUIVI D'EXÉCUTION", html_content)

    def test_05_presence_donnees_contractuelles(self):
        """TEST 5: Présence des 10 attributs sources contractuels dans le rendu"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        html_bytes, _ = report_action._render_qweb_html(report_action, [self.marche_complet.id])
        html_content = html_bytes.decode('utf-8')
        self.assertIn(self.marche_complet.numero_marche, html_content)
        self.assertIn("ATLAS SERVICES SARL", html_content)
        self.assertIn("2026", html_content)
        self.assertIn("Gardiennage et Sécurité", html_content)
        self.assertIn("Services", html_content)
        self.assertIn("61110000", html_content)

    def test_06_presence_echeances(self):
        """TEST 6: Présence des lignes d'échéances dans le tableau de l'échéancier"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        html_bytes, _ = report_action._render_qweb_html(report_action, [self.marche_complet.id])
        html_content = html_bytes.decode('utf-8')
        self.assertIn("Échéancier Prévisionnel et Réalisé", html_content)
        self.assertIn("2026", html_content)
        self.assertIn("2027", html_content)

    def test_07_presence_totaux(self):
        """TEST 7: Présence des totaux calculés (Total Prévu, Total Payé, Solde Restant)"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        html_bytes, _ = report_action._render_qweb_html(report_action, [self.marche_complet.id])
        html_content = html_bytes.decode('utf-8')
        self.assertIn("Total Prévu", html_content)
        self.assertIn("Total Payé", html_content)
        self.assertIn("Solde Restant", html_content)

    def test_08_presence_op(self):
        """TEST 8: Présence des Ordres de Paiement rattachés dans le tableau"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        html_bytes, _ = report_action._render_qweb_html(report_action, [self.marche_complet.id])
        html_content = html_bytes.decode('utf-8')
        self.assertIn("Ordres de Paiement Rattachés", html_content)
        self.assertIn("OP-REP-001", html_content)
        self.assertIn("OP-REP-002", html_content)
        self.assertIn("OP-REP-003", html_content)
        self.assertIn("OP-REP-004", html_content)

    def test_09_marche_sans_echeancier(self):
        """TEST 9: Marché sans échéances génère le rapport avec message explicite sans erreur"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        pdf_content, _ = report_action._render_qweb_pdf(report_action, [self.marche_simple.id])
        self.assertTrue(len(pdf_content) > 0)
        html_bytes, _ = report_action._render_qweb_html(report_action, [self.marche_simple.id])
        html_content = html_bytes.decode('utf-8')
        self.assertIn("Aucun échéancier détaillé n'est enregistré pour ce marché.", html_content)

    def test_10_marche_avec_op_sans_echeance(self):
        """TEST 10: Marché avec des OP rattachés directement au marché sans passer par une échéance"""
        op_direct = self.ordre_paiement_model.create({
            'numero_op': 'OP-DIRECT-01',
            'marche_id': self.marche_simple.id,
            'montant_chiffre': 15000.0,
            'type_compte': 'exploitation',
            'state': 'approved_1',
        })
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        pdf_content, _ = report_action._render_qweb_pdf(report_action, [self.marche_simple.id])
        self.assertTrue(len(pdf_content) > 0)
        html_bytes, _ = report_action._render_qweb_html(report_action, [self.marche_simple.id])
        html_content = html_bytes.decode('utf-8')
        self.assertIn("OP-DIRECT-01", html_content)

    def test_11_etats_echeances_traduits(self):
        """TEST 11: Les états des échéances sont traduits en français lisible"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        html_bytes, _ = report_action._render_qweb_html(report_action, [self.marche_complet.id])
        html_content = html_bytes.decode('utf-8')
        self.assertIn("Payé", html_content)
        self.assertIn("En attente", html_content)

    def test_12_etats_op_traduits(self):
        """TEST 12: Les états des OP sont correctement traduits dans le tableau des OP"""
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        html_bytes, _ = report_action._render_qweb_html(report_action, [self.marche_complet.id])
        html_content = html_bytes.decode('utf-8')
        self.assertIn("Validation 1", html_content)
        self.assertIn("Payé", html_content)
        self.assertIn("Brouillon", html_content)
        self.assertIn("Annulé", html_content)

    def test_13_absence_erreur_si_dates_debut_fin_absentes(self):
        """TEST 13: Absence d'erreur si date_debut, duree_mois ou date_fin ne sont pas renseignées"""
        marche_vide_dates = self.marche_model.create({
            'numero_marche': '10/2026/NODATES',
            'date_marche': date(2026, 3, 1),
            'exercice_origine': '2026',
            'beneficiaire_id': self.beneficiaire.id,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'montant_annuel': 30000.0,
            'montant_mensuel': 2500.0,
            'date_debut': False,
            'duree_mois': False,
        })
        report_action = self.env.ref('ordre_paiement.action_report_marche_engagement')
        pdf_content, _ = report_action._render_qweb_pdf(report_action, [marche_vide_dates.id])
        self.assertTrue(len(pdf_content) > 0)

    def test_14_non_regression_rapport_op_existant(self):
        """TEST 14: Non-régression du rapport existant de l'Ordre de Paiement (action_report_ordre_paiement)"""
        op_report = self.env.ref('ordre_paiement.action_report_ordre_paiement', raise_if_not_found=False)
        self.assertTrue(op_report, "L'action 'action_report_ordre_paiement' doit toujours exister.")
        pdf_content, content_type = op_report._render_qweb_pdf(op_report, res_ids=[self.op_1.id])
        self.assertTrue(len(pdf_content) > 0, "Le PDF de l'OP doit être généré sans erreur.")
        self.assertIn(content_type, ('pdf', 'html'))
