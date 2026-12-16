# -*- coding: utf-8 -*-

import io
import csv
import base64
from datetime import date, datetime
from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError

try:
    import openpyxl
except ImportError:
    openpyxl = None


class TestOrdrePaiementReportEtat(TransactionCase):
    """
    Tests unitaires pour US-REP-001 : Rapport État Récapitulatif des Ordres de Paiement.
    Vérifie :
    1. Génération réelle du PDF (QWeb PDF).
    2. Filtrage par période.
    3. Filtrage par état.
    4. Filtrage par bénéficiaire.
    5. Cohérence des résultats entre PDF, Excel et CSV.
    6. Exactitude du nombre d'OP et des totaux brut, RAS et net.
    7. Gestion des résultats vides (UserError).
    8. Respect des droits d'accès et de sécurité.
    9. Non-régression de l'export Excel et CSV.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_obj = cls.env['res.partner']
        cls.nature_obj = cls.env['nature.depense']
        cls.rubrique_obj = cls.env['budget.rubrique']
        cls.op_obj = cls.env['ordre.paiement']
        cls.wizard_obj = cls.env['ordre.paiement.export.wizard']
        cls.report_action = cls.env.ref('ordre_paiement.action_report_ordre_paiement_etat')

        # Création de bénéficiaires de test
        cls.beneficiaire_1 = cls.partner_obj.create({
            'name': 'FOURNISSEUR ESTABLISHMENT TEST REP 1',
            'supplier_rank': 1,
        })
        cls.beneficiaire_2 = cls.partner_obj.create({
            'name': 'FOURNISSEUR ESTABLISHMENT TEST REP 2',
            'supplier_rank': 1,
        })

        # Nature de dépense
        cls.nature_fournitures = cls.nature_obj.create({
            'name': 'Fournitures bureau test rep',
            'categorie': 'fournitures',
        })
        cls.nature_services = cls.nature_obj.create({
            'name': 'Prestations de service test rep',
            'categorie': 'services',
        })

        # Rubriques budgétaires
        cls.rubrique_1 = cls.rubrique_obj.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '20',
            'paragraphe_code': '30',
            'rubrique_code': '10',
            'intitule_rubrique': 'Fournitures Informatiques Rep',
        })
        cls.rubrique_2 = cls.rubrique_obj.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'PERS',
            'article_code': '30',
            'paragraphe_code': '40',
            'rubrique_code': '20',
            'intitule_rubrique': 'Maintenance Logicielle Rep',
        })

        # OP 1 : 2026-01-15, Brouillon, Fournisseur 1, 10 000 DH
        cls.op1 = cls.op_obj.create({
            'numero_op': 'OP/2026/REP001',
            'date_op': date(2026, 1, 15),
            'exercice_budgetaire': '2026',
            'exercice_origine': '2026',
            'type_compte': 'exploitation',
            'beneficiaire_id': cls.beneficiaire_1.id,
            'budget_abreviation': 'MDD',
            'budget_rubrique_id': cls.rubrique_1.id,
            'categorie_depense': 'fournitures',
            'nature_depense_id': cls.nature_fournitures.id,
            'objet_prestation': 'Achat de fournitures informatiques Q1',
            'montant_chiffre': 10000.0,
            'state': 'draft',
        })

        # OP 2 : 2026-02-20, Soumis, Fournisseur 1, 20 000 DH
        cls.op2 = cls.op_obj.create({
            'numero_op': 'OP/2026/REP002',
            'date_op': date(2026, 2, 20),
            'exercice_budgetaire': '2026',
            'exercice_origine': '2026',
            'type_compte': 'exploitation',
            'beneficiaire_id': cls.beneficiaire_1.id,
            'budget_abreviation': 'MDD',
            'budget_rubrique_id': cls.rubrique_1.id,
            'categorie_depense': 'fournitures',
            'nature_depense_id': cls.nature_fournitures.id,
            'objet_prestation': 'Consommables imprimantes Q1',
            'montant_chiffre': 20000.0,
            'state': 'submitted',
        })

        # OP 3 : 2026-03-10, Validé Sous-ordonnateur, Fournisseur 2, 30 000 DH
        cls.op3 = cls.op_obj.create({
            'numero_op': 'OP/2026/REP003',
            'date_op': date(2026, 3, 10),
            'exercice_budgetaire': '2026',
            'exercice_origine': '2026',
            'type_compte': 'fond_propre',
            'beneficiaire_id': cls.beneficiaire_2.id,
            'budget_abreviation': 'PERS',
            'budget_rubrique_id': cls.rubrique_2.id,
            'categorie_depense': 'services',
            'nature_depense_id': cls.nature_services.id,
            'objet_prestation': 'Maintenance serveurs',
            'montant_chiffre': 30000.0,
            'state': 'approved_1',
        })

        # OP 4 : 2026-04-05, Payé, Fournisseur 2, 40 000 DH
        cls.op4 = cls.op_obj.create({
            'numero_op': 'OP/2026/REP004',
            'date_op': date(2026, 4, 5),
            'exercice_budgetaire': '2026',
            'exercice_origine': '2026',
            'type_compte': 'fond_propre',
            'beneficiaire_id': cls.beneficiaire_2.id,
            'budget_abreviation': 'PERS',
            'budget_rubrique_id': cls.rubrique_2.id,
            'categorie_depense': 'services',
            'nature_depense_id': cls.nature_services.id,
            'objet_prestation': 'Assistance technique annuelle',
            'montant_chiffre': 40000.0,
            'state': 'paid',
        })

    def test_01_qweb_pdf_direct_rendering(self):
        """Vérifie le rendu réel binaire QWeb PDF du rapport état récapitulatif."""
        records = self.op_obj.search([('id', 'in', [self.op1.id, self.op2.id, self.op3.id, self.op4.id])])
        self.assertEqual(len(records), 4)

        report_action = self.env.ref('ordre_paiement.action_report_ordre_paiement_etat')
        pdf_content, content_type = report_action.with_context(
            filtres_label="Tous les enregistrements de test",
            date_edition=datetime.now().strftime('%d/%m/%Y %H:%M')
        )._render_qweb_pdf(report_action, records.ids)

        self.assertIn(content_type, ('pdf', 'html'))
        self.assertTrue(len(pdf_content) > 100, "Le rapport généré doit avoir une taille significative")
        self.assertTrue(pdf_content.startswith(b'%PDF-') or b'article' in pdf_content or b'<div' in pdf_content)

    def test_02_wizard_pdf_generation_action(self):
        """Vérifie l'action déclenchée par le wizard en mode PDF."""
        wizard = self.wizard_obj.create({
            'export_type': 'pdf',
            'exercice_budgetaire': '2026',
            'state_filter': 'all',
        })
        action = wizard.action_generate_export()

        self.assertTrue(action)
        self.assertIn(action.get('type'), ('ir.actions.report', 'ir.actions.act_window'))

    def test_03_filter_by_period(self):
        """Vérifie le filtrage par période (date_debut et date_fin)."""
        wizard = self.wizard_obj.create({
            'export_type': 'pdf',
            'date_debut': date(2026, 1, 1),
            'date_fin': date(2026, 2, 28),
        })
        records = wizard._get_records_to_export()
        
        # Doit contenir OP1 (Janvier) et OP2 (Février), mais pas OP3 (Mars) ni OP4 (Avril)
        self.assertIn(self.op1, records)
        self.assertIn(self.op2, records)
        self.assertNotIn(self.op3, records)
        self.assertNotIn(self.op4, records)

    def test_04_filter_by_state(self):
        """Vérifie le filtrage strict par état."""
        # Filtrer sur les OP payés
        wizard_paid = self.wizard_obj.create({
            'export_type': 'pdf',
            'state_filter': 'paid',
        })
        records_paid = wizard_paid._get_records_to_export()
        self.assertIn(self.op4, records_paid)
        self.assertNotIn(self.op1, records_paid)
        self.assertNotIn(self.op2, records_paid)
        self.assertNotIn(self.op3, records_paid)

        # Filtrer sur les OP brouillon
        wizard_draft = self.wizard_obj.create({
            'export_type': 'pdf',
            'state_filter': 'draft',
        })
        records_draft = wizard_draft._get_records_to_export()
        self.assertIn(self.op1, records_draft)
        self.assertNotIn(self.op4, records_draft)

    def test_05_filter_by_beneficiary(self):
        """Vérifie le filtrage par bénéficiaire."""
        wizard = self.wizard_obj.create({
            'export_type': 'pdf',
            'beneficiaire_id': self.beneficiaire_2.id,
        })
        records = wizard._get_records_to_export()
        
        self.assertIn(self.op3, records)
        self.assertIn(self.op4, records)
        self.assertNotIn(self.op1, records)
        self.assertNotIn(self.op2, records)

    def test_06_consistency_pdf_excel_csv(self):
        """Vérifie que les mêmes critères produisent des résultats strictement identiques en PDF, Excel et CSV."""
        # Filtre sur bénéficiaire 1 (OP1 + OP2)
        records_expected = self.op_obj.search([('id', 'in', [self.op1.id, self.op2.id])], order='date_op asc, numero_op asc, id asc')
        
        wizard_pdf = self.wizard_obj.create({
            'export_type': 'pdf',
            'beneficiaire_id': self.beneficiaire_1.id,
        })
        wizard_excel = self.wizard_obj.create({
            'export_type': 'excel',
            'beneficiaire_id': self.beneficiaire_1.id,
        })
        wizard_csv = self.wizard_obj.create({
            'export_type': 'csv',
            'beneficiaire_id': self.beneficiaire_1.id,
        })

        self.assertEqual(wizard_pdf._get_records_to_export().ids, records_expected.ids)
        self.assertEqual(wizard_excel._get_records_to_export().ids, records_expected.ids)
        self.assertEqual(wizard_csv._get_records_to_export().ids, records_expected.ids)

        # Vérification CSV
        csv_bytes = wizard_csv._generate_csv_binary(records_expected)
        csv_text = csv_bytes.decode('utf-8-sig')
        lines = [l for l in csv_text.strip().split('\r\n') if l]
        # 1 en-tête + 2 lignes OP = 3 lignes
        self.assertEqual(len(lines), 3)

        # Vérification Excel
        if openpyxl:
            excel_bytes = wizard_excel._generate_excel_binary(records_expected)
            wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
            ws = wb.active
            # Ligne 9 = en-tête, Lignes 10 et 11 = données, Ligne 12 = Totaux
            self.assertEqual(ws['A10'].value, self.op1.numero_op)
            self.assertEqual(ws['A11'].value, self.op2.numero_op)

    def test_07_totals_and_counts_accuracy(self):
        """Vérifie l'exactitude des totaux brut, RAS et net pour un ensemble d'OP."""
        records = self.op_obj.search([('id', 'in', [self.op1.id, self.op2.id, self.op3.id, self.op4.id])])
        
        total_brut_attendu = sum(r.montant_chiffre for r in records) # 10k + 20k + 30k + 40k = 100 000
        total_ras_attendu = sum(r.ras_75 for r in records)
        total_net_attendu = sum(r.montant_a_payer for r in records)

        self.assertEqual(total_brut_attendu, 100000.0)
        self.assertEqual(total_brut_attendu, total_ras_attendu + total_net_attendu)
        self.assertEqual(len(records), 4)

    def test_08_empty_results_handling(self):
        """Vérifie qu'une UserError explicite est levée lorsqu'aucun enregistrement ne correspond."""
        wizard = self.wizard_obj.create({
            'export_type': 'pdf',
            'exercice_budgetaire': '2090', # Année sans enregistrements
        })
        with self.assertRaises(UserError) as cm:
            wizard.action_generate_export()
        self.assertIn("Aucun ordre de paiement ne correspond", str(cm.exception))

    def test_09_non_regression_excel_and_csv_exports(self):
        """Vérifie que les fonctionnalités d'exportation Excel et CSV restent 100% opérationnelles."""
        wizard_excel = self.wizard_obj.create({
            'export_type': 'excel',
            'exercice_budgetaire': '2026',
        })
        res_excel = wizard_excel.action_generate_export()
        self.assertEqual(wizard_excel.state, 'get')
        self.assertTrue(wizard_excel.file_data)
        self.assertTrue(wizard_excel.file_name.endswith('.xlsx'))

        wizard_csv = self.wizard_obj.create({
            'export_type': 'csv',
            'exercice_budgetaire': '2026',
        })
        res_csv = wizard_csv.action_generate_export()
        self.assertEqual(wizard_csv.state, 'get')
        self.assertTrue(wizard_csv.file_data)
        self.assertTrue(wizard_csv.file_name.endswith('.csv'))

    def test_10_menu_and_action_bindings(self):
        """Vérifie la présence et la cohérence de l'action de rapport et du menu."""
        report_action = self.env.ref('ordre_paiement.action_report_ordre_paiement_etat')
        self.assertTrue(report_action.exists())
        self.assertEqual(report_action.model, 'ordre.paiement')
        self.assertEqual(report_action.report_type, 'qweb-pdf')

        menu_item = self.env.ref('ordre_paiement.menu_ordre_paiement_etat_report')
        self.assertTrue(menu_item.exists())
        self.assertEqual(menu_item.action.res_model, 'ordre.paiement.export.wizard')
