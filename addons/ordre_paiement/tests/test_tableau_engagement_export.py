# -*- coding: utf-8 -*-

import io
import base64
from datetime import date
from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError

try:
    import openpyxl
except ImportError:
    openpyxl = None


class TestTableauEngagementExport(TransactionCase):
    """
    US-ENG-003 : Export du Tableau d'Engagement Consolidé (Excel .xlsx & PDF QWeb)
    Vérification de la génération, conformité des 16 colonnes, contenu des données et non-régression.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_obj = cls.env['res.partner']
        cls.nature_obj = cls.env['nature.depense']
        cls.rubrique_obj = cls.env['budget.rubrique']
        cls.avis_obj = cls.env['avis.achat']
        cls.depense_urgence_obj = cls.env['depense.urgence']
        cls.convention_obj = cls.env['convention.engagement']
        cls.marche_obj = cls.env['marche.engagement']
        cls.op_obj = cls.env['ordre.paiement']
        cls.tableau_obj = cls.env['tableau.engagement.consolide']
        cls.wizard_obj = cls.env['tableau.engagement.export.wizard']

        # Partenaire et nature
        cls.fournisseur = cls.partner_obj.create({
            'name': 'FOURNISSEUR EXPORT TEST',
            'supplier_rank': 1,
        })
        cls.nature = cls.nature_obj.create({
            'name': 'Services informatiques',
            'categorie': 'services_conventions',
        })
        cls.rubrique = cls.rubrique_obj.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'intitule_rubrique': 'Maintenance et Logiciels',
        })

        # 1. Avis d'achat
        cls.avis = cls.avis_obj.create({
            'numero_avis': 'AA-EXP-001',
            'bc_numero': 'BC-EXP-001',
            'date_bc': '2026-02-01',
            'objet': 'Licences serveurs',
            'fournisseur_id': cls.fournisseur.id,
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'montant': 12000.0,
        })

        # 2. Dépense urgente
        cls.du = cls.depense_urgence_obj.create({
            'numero_bc': 'BC-EXP-DU-01',
            'exercice_origine': '2026',
            'beneficiaire_id': cls.fournisseur.id,
            'nature_depense_id': cls.nature.id,
            'budget_rubrique_id': cls.rubrique.id,
            'montant': 5500.0,
            'date_bc': '2026-03-01',
            'state': 'confirmed',
        })

        # 3. Convention
        cls.cnv = cls.convention_obj.create({
            'numero_convention': 'CNV-EXP-01',
            'exercice_origine': '2026',
            'beneficiaire_id': cls.fournisseur.id,
            'nature_depense_id': cls.nature.id,
            'budget_rubrique_id': cls.rubrique.id,
            'montant': 60000.0,
            'date_convention': '2026-01-01',
        })

        # 4. Marché public
        cls.marche = cls.marche_obj.create({
            'numero_marche': 'M-EXP-01/2026',
            'exercice_origine': '2026',
            'beneficiaire_id': cls.fournisseur.id,
            'nature_depense_id': cls.nature.id,
            'budget_rubrique_id': cls.rubrique.id,
            'montant_annuel': 180000.0,
            'montant_mensuel': 15000.0,
            'date_marche': '2026-01-10',
        })

        # OP rattaché à l'avis d'achat (Payé)
        cls.op_avis = cls.op_obj.create({
            'numero_op': 'OP-EXP-001',
            'avis_achat_id': cls.avis.id,
            'beneficiaire_id': cls.fournisseur.id,
            'nature_depense_id': cls.nature.id,
            'budget_rubrique_id': cls.rubrique.id,
            'budget_abreviation': 'MDD',
            'exercice_budgetaire': '2026',
            'exercice_origine': '2026',
            'type_compte': 'exploitation',
            'montant_chiffre': 12000.0,
            'state': 'paid',
            'cheque_numero': 'CHQ-EXP-888',
            'cheque_date': '2026-02-15',
        })

        cls.env.flush_all()
        cls.env.invalidate_all()

    def test_01_generation_excel_binaire_valide(self):
        """TEST 1: La génération du flux binaire Excel crée un classeur openpyxl valide."""
        wizard = self.wizard_obj.create({'export_type': 'excel'})
        records = self.tableau_obj.search([])
        self.assertTrue(records, "Des enregistrements consolidés doivent exister.")
        
        excel_bytes = wizard._generate_excel_binary(records)
        self.assertTrue(excel_bytes, "Le binaire Excel généré ne doit pas être vide.")
        
        wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
        self.assertIn("Tableau d'Engagement", wb.sheetnames, "La feuille 'Tableau d'Engagement' doit être présente.")

    def test_02_presence_exacte_16_colonnes_excel(self):
        """TEST 2: L'en-tête Excel restitue exactement les 16 colonnes officielles dans l'ordre."""
        wizard = self.wizard_obj.create({'export_type': 'excel'})
        records = self.tableau_obj.search([])
        excel_bytes = wizard._generate_excel_binary(records)
        
        wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
        ws = wb["Tableau d'Engagement"]
        
        # En-têtes à la ligne 4
        headers_found = [ws.cell(row=4, column=c).value for c in range(1, 17)]
        expected_headers = [
            "N° OP",
            "Exercice d'origine",
            "Rubrique",
            "RAP (DH)",
            "Nature Dépense",
            "Intitulé Rubrique",
            "Libellé",
            "Mode d'engagement",
            "N° BC/Convention/Marché",
            "Date engagement",
            "N° Facture",
            "État",
            "Référence de paiement",
            "Date de paiement",
            "Montant (DH)",
            "Date décaissement",
        ]
        self.assertEqual(headers_found, expected_headers, "Les 16 en-têtes Excel doivent correspondre exactement.")
        self.assertEqual(ws.max_column, 16, "Le tableau Excel officiel par défaut doit comporter exactement 16 colonnes.")
        merged_str = [str(r) for r in ws.merged_cells.ranges]
        self.assertIn("A1:P1", merged_str, "Le titre doit être fusionné sur A1:P1.")
        self.assertIn("A2:P2", merged_str, "Le sous-titre doit être fusionné sur A2:P2.")

    def test_03_exactitude_donnees_excel(self):
        """TEST 3: Les données métier des 4 sources et les totaux sont correctement insérés."""
        wizard = self.wizard_obj.create({'export_type': 'excel'})
        records = self.tableau_obj.search([])
        excel_bytes = wizard._generate_excel_binary(records)
        
        wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
        ws = wb["Tableau d'Engagement"]
        
        # Recherche de la ligne marché dans le classeur
        marche_row_found = False
        for row in range(5, ws.max_row):
            ref_val = ws.cell(row=row, column=9).value
            if ref_val == 'M-EXP-01/2026':
                marche_row_found = True
                # Vérifier montant mensuel (colonne 15)
                montant_val = ws.cell(row=row, column=15).value
                self.assertEqual(montant_val, 15000.0, "Le montant dans l'export Excel pour le marché doit être le montant mensuel")
                # Mode engagement (colonne 8)
                mode_val = ws.cell(row=row, column=8).value
                self.assertEqual(mode_val, "Marché public")
                break
        self.assertTrue(marche_row_found, "La ligne du marché public doit être présente dans l'Excel.")

        # Vérification de la ligne de Total
        total_label = ws.cell(row=ws.max_row, column=1).value
        self.assertEqual(total_label, "TOTAL")

    def test_04_generation_pdf_qweb_valide(self):
        """TEST 4: L'action de rapport QWeb PDF génère un flux valide."""
        report_action = self.env.ref('ordre_paiement.action_report_tableau_engagement_consolide', raise_if_not_found=False)
        self.assertTrue(report_action, "L'action 'action_report_tableau_engagement_consolide' doit exister.")
        self.assertEqual(report_action.report_type, 'qweb-pdf')

        records = self.tableau_obj.search([], limit=5)
        pdf_content, content_type = report_action._render_qweb_pdf(report_action, records.ids)
        self.assertTrue(len(pdf_content) > 0, "Le contenu PDF ne doit pas être vide.")
        self.assertIn(content_type, ('pdf', 'html'))

    def test_05_contenu_rapport_html_qweb(self):
        """TEST 5: Le template QWeb contient le titre, les KPI et les 16 colonnes."""
        report_action = self.env.ref('ordre_paiement.action_report_tableau_engagement_consolide')
        records = self.tableau_obj.search([], limit=5)
        html_bytes, _ = report_action._render_qweb_html(report_action, records.ids)
        html_text = html_bytes.decode('utf-8')

        self.assertIn("Tableau d'Engagement Consolidé", html_text)
        self.assertIn("N° OP", html_text)
        self.assertIn("Nature Dépense", html_text)
        self.assertIn("Total Montant Engagé", html_text)

    def test_06_wizard_export_action_excel(self):
        """TEST 6: Le wizard en mode Excel génère le fichier et passe à l'état 'get'."""
        wizard = self.wizard_obj.create({'export_type': 'excel'})
        res = wizard.action_generate_export()
        
        self.assertEqual(wizard.state, 'get')
        self.assertTrue(wizard.file_data, "Le champ file_data doit être renseigné.")
        self.assertTrue(wizard.file_name.endswith('.xlsx'), "Le nom de fichier doit avoir l'extension .xlsx.")

    def test_07_wizard_export_action_pdf(self):
        """TEST 7: Le wizard en mode PDF renvoie l'action de rapport."""
        wizard = self.wizard_obj.create({'export_type': 'pdf'})
        res = wizard.action_generate_export()
        self.assertTrue(res, "L'action de rapport PDF doit être retournée.")
        self.assertIn(res.get('type'), ('ir.actions.report', 'ir.actions.act_window', 'ir.actions.act_url'))

    def test_08_wizard_avec_filtres(self):
        """TEST 8: Le wizard applique correctement les filtres sur mode_engagement ou exercice."""
        wizard = self.wizard_obj.create({
            'export_type': 'excel',
            'mode_engagement': 'marche',
            'exercice_origine': '2026',
        })
        records = wizard._get_records_to_export()
        self.assertTrue(all(r.mode_engagement == 'marche' for r in records))
        self.assertTrue(all(r.exercice_origine == '2026' for r in records))

    def test_09_action_helper_model_tableau(self):
        """TEST 9: Les méthodes d'action directe sur le modèle ouvrent le wizard ou impriment le PDF."""
        rec = self.tableau_obj.search([], limit=1)
        res_wiz = rec.action_open_export_wizard()
        self.assertEqual(res_wiz.get('res_model'), 'tableau.engagement.export.wizard')
        
        res_pdf = rec.action_print_pdf()
        self.assertTrue(res_pdf, "L'action d'impression PDF doit être retournée.")

    def test_10_non_regression_anciens_rapports(self):
        """TEST 10: Non-régression des rapports existants (OP et Marché)."""
        op_report = self.env.ref('ordre_paiement.action_report_ordre_paiement', raise_if_not_found=False)
        self.assertTrue(op_report, "L'action 'action_report_ordre_paiement' doit toujours exister.")
        
        marche_report = self.env.ref('ordre_paiement.action_report_marche_engagement', raise_if_not_found=False)
        self.assertTrue(marche_report, "L'action 'action_report_marche_engagement' doit toujours exister.")

    def test_11_export_excel_analytique_17_colonnes(self):
        """TEST 11: L'export analytique avec inclure_situation_financiere=True génère exactement 17 colonnes."""
        wizard = self.wizard_obj.create({
            'export_type': 'excel',
            'inclure_situation_financiere': True,
        })
        records = self.tableau_obj.search([])
        excel_bytes = wizard._generate_excel_binary(records)
        
        wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
        ws = wb["Tableau d'Engagement"]
        
        self.assertEqual(ws.max_column, 17, "L'export analytique doit comporter exactement 17 colonnes.")
        self.assertEqual(ws.cell(row=4, column=17).value, "Situation Financière", "La 17e colonne doit être 'Situation Financière'.")
        merged_str = [str(r) for r in ws.merged_cells.ranges]
        self.assertIn("A1:Q1", merged_str, "Le titre analytique doit être fusionné sur A1:Q1.")
        self.assertIn("A2:Q2", merged_str, "Le sous-titre analytique doit être fusionné sur A2:Q2.")
