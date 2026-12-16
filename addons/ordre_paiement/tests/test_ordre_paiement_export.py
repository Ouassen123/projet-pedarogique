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


class TestOrdrePaiementExport(TransactionCase):
    """
    Tests unitaires pour US-OP-002 : Export Excel & CSV des Ordres de Paiement.
    Vérifie la conformité des 16 colonnes, les formats Excel/CSV, les filtres,
    les calculs/totaux, la sécurité et la non-régression.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_obj = cls.env['res.partner']
        cls.nature_obj = cls.env['nature.depense']
        cls.rubrique_obj = cls.env['budget.rubrique']
        cls.op_obj = cls.env['ordre.paiement']
        cls.wizard_obj = cls.env['ordre.paiement.export.wizard']

        # Partenaires
        cls.beneficiaire_1 = cls.partner_obj.create({
            'name': 'FOURNISSEUR ALPHA SARL TEST EXP',
            'supplier_rank': 1,
        })
        cls.beneficiaire_2 = cls.partner_obj.create({
            'name': 'BUREAUTIQUE ET SERVICES MAROC TEST EXP',
            'supplier_rank': 1,
        })

        # Nature de dépense
        cls.nature_fournitures = cls.nature_obj.create({
            'name': 'Fournitures de bureau test exp',
            'categorie': 'fournitures',
        })
        cls.nature_services = cls.nature_obj.create({
            'name': 'Maintenance technique test exp',
            'categorie': 'services',
        })

        # Rubriques budgétaires
        cls.rubrique_1 = cls.rubrique_obj.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'intitule_rubrique': 'Achats de Fournitures Test',
        })
        cls.rubrique_2 = cls.rubrique_obj.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'PERS',
            'article_code': '10',
            'paragraphe_code': '30',
            'rubrique_code': '40',
            'intitule_rubrique': 'Prestations et Maintenance Test',
        })

        # OP 1 : Brouillon / Exploitation / Fournitures / MDD
        cls.op_1 = cls.op_obj.create({
            'numero_op': 'OP-EXP-2026-001',
            'date_op': date(2026, 3, 10),
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'budget_abreviation': 'MDD',
            'budget_rubrique_id': cls.rubrique_1.id,
            'beneficiaire_id': cls.beneficiaire_1.id,
            'categorie_depense': 'fournitures',
            'nature_depense_id': cls.nature_fournitures.id,
            'montant_chiffre': 10000.0,
        })

        # OP 2 : Payé / Fond propre / Services / PERS
        cls.op_2 = cls.op_obj.create({
            'numero_op': 'OP-EXP-2026-002',
            'date_op': date(2026, 4, 15),
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'fond_propre',
            'budget_abreviation': 'PERS',
            'budget_rubrique_id': cls.rubrique_2.id,
            'beneficiaire_id': cls.beneficiaire_2.id,
            'categorie_depense': 'services',
            'nature_depense_id': cls.nature_services.id,
            'montant_chiffre': 25000.0,
            'state': 'paid',
            'date_paiement': date(2026, 4, 20),
            'cheque_numero': 'CHQ-998877',
        })

        # OP 3 : Soumis / Exploitation / 2025
        cls.op_3 = cls.op_obj.create({
            'numero_op': 'OP-EXP-2025-099',
            'date_op': date(2025, 11, 5),
            'exercice_origine': '2025',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'budget_abreviation': 'MDD',
            'budget_rubrique_id': cls.rubrique_1.id,
            'beneficiaire_id': cls.beneficiaire_1.id,
            'categorie_depense': 'fournitures',
            'nature_depense_id': cls.nature_fournitures.id,
            'montant_chiffre': 5000.0,
            'state': 'submitted',
        })

    def test_01_export_excel_complet(self):
        """Vérifie la génération complète du fichier Excel avec les 16 colonnes et totaux."""
        if not openpyxl:
            self.skipTest("openpyxl non installé")

        wizard = self.wizard_obj.create({
            'export_type': 'excel',
        })
        wizard.action_generate_export()

        self.assertEqual(wizard.state, 'get')
        self.assertTrue(wizard.file_data)
        self.assertTrue(wizard.file_name.endswith('.xlsx'))

        # Charger le classeur Excel généré en mémoire
        excel_bytes = base64.b64decode(wizard.file_data)
        wb = openpyxl.load_workbook(io.BytesIO(excel_bytes), data_only=False)
        ws = wb.active

        self.assertEqual(ws.title, "Ordres de Paiement")
        self.assertIn("LISTE DES ORDRES DE PAIEMENT", ws['A5'].value)

        # Vérifier les 16 colonnes d'en-tête (ligne 9)
        expected_headers = [
            "N° OP",
            "Date OP",
            "Exercice Budgétaire",
            "Exercice d'Origine",
            "Type de Compte",
            "Compte Bancaire",
            "Bénéficiaire",
            "Budget / Imputation",
            "Rubrique Budgétaire",
            "Catégorie de Dépense",
            "Nature de Dépense",
            "Montant Chiffré Brut",
            "Retenue Source (75%)",
            "Montant Net à Payer",
            "État",
            "Date de Paiement"
        ]
        for col_idx, expected_title in enumerate(expected_headers, 1):
            self.assertEqual(ws.cell(row=9, column=col_idx).value, expected_title)

        records = wizard._get_records_to_export()
        self.assertTrue(len(records) >= 3)

        # Vérifier la présence des 3 OP créés dans les cellules de la colonne N° OP
        col_op_values = [ws.cell(row=r, column=1).value for r in range(10, 10 + len(records))]
        self.assertIn('OP-EXP-2025-099', col_op_values)
        self.assertIn('OP-EXP-2026-001', col_op_values)
        self.assertIn('OP-EXP-2026-002', col_op_values)

        # Ligne de totalisation
        total_row = 10 + len(records)
        self.assertEqual(ws.cell(row=total_row, column=1).value, "TOTAL GÉNÉRAL")
        self.assertEqual(ws.cell(row=total_row, column=12).value, f"=SUM(L10:L{total_row - 1})")
        self.assertEqual(ws.cell(row=total_row, column=13).value, f"=SUM(M10:M{total_row - 1})")
        self.assertEqual(ws.cell(row=total_row, column=14).value, f"=SUM(N10:N{total_row - 1})")

    def test_02_export_csv_complet(self):
        """Vérifie la génération complète du fichier CSV en UTF-8 BOM avec délimiteur ';'."""
        wizard = self.wizard_obj.create({
            'export_type': 'csv',
        })
        wizard.action_generate_export()

        self.assertEqual(wizard.state, 'get')
        self.assertTrue(wizard.file_data)
        self.assertTrue(wizard.file_name.endswith('.csv'))

        raw_bytes = base64.b64decode(wizard.file_data)
        # Vérifier l'en-tête BOM UTF-8
        self.assertTrue(raw_bytes.startswith(b'\xef\xbb\xbf'))

        csv_text = raw_bytes.decode('utf-8-sig')
        reader = list(csv.reader(io.StringIO(csv_text), delimiter=';'))

        # Ligne 0 : En-têtes (16 colonnes)
        headers = reader[0]
        self.assertEqual(len(headers), 16)
        self.assertEqual(headers[0], "N° OP")
        self.assertEqual(headers[14], "État")
        self.assertEqual(headers[15], "Date de Paiement")

        records = wizard._get_records_to_export()
        self.assertEqual(len(reader), len(records) + 1)

        # Ligne de données de OP-EXP-2026-002
        row_op2 = [r for r in reader[1:] if r[0] == 'OP-EXP-2026-002'][0]
        self.assertEqual(row_op2[4], "Fond propre")
        self.assertEqual(row_op2[6], "BUREAUTIQUE ET SERVICES MAROC TEST EXP")
        self.assertEqual(row_op2[11], "25000.00")
        self.assertEqual(row_op2[14], "Payé")
        self.assertEqual(row_op2[15], "20/04/2026")

    def test_03_export_active_ids_selection(self):
        """Vérifie que l'export restreint aux active_ids s'ils sont fournis dans le contexte."""
        wizard = self.wizard_obj.with_context(
            active_ids=[self.op_2.id],
            active_model='ordre.paiement'
        ).create({'export_type': 'csv'})
        
        wizard.action_generate_export()
        csv_text = base64.b64decode(wizard.file_data).decode('utf-8-sig')
        reader = list(csv.reader(io.StringIO(csv_text), delimiter=';'))

        # Uniquement l'en-tête et OP-EXP-2026-002
        self.assertEqual(len(reader), 2)
        self.assertEqual(reader[1][0], 'OP-EXP-2026-002')

    def test_04_export_filtres_wizard(self):
        """Vérifie le fonctionnement des critères de filtrage dans le wizard."""
        # 1. Filtre par état 'paid'
        wizard_paid = self.wizard_obj.create({
            'export_type': 'csv',
            'state_filter': 'paid'
        })
        wizard_paid.action_generate_export()
        records_paid = wizard_paid._get_records_to_export()
        self.assertIn(self.op_2, records_paid)
        self.assertTrue(all(r.state == 'paid' for r in records_paid))

        # 2. Filtre par type_compte 'exploitation'
        wizard_exp = self.wizard_obj.create({
            'export_type': 'csv',
            'type_compte': 'exploitation'
        })
        records_exp = wizard_exp._get_records_to_export()
        self.assertIn(self.op_1, records_exp)
        self.assertNotIn(self.op_2, records_exp)
        self.assertTrue(all(r.type_compte == 'exploitation' for r in records_exp))

        # 3. Filtre par exercice_origine '2025'
        wizard_2025 = self.wizard_obj.create({
            'export_type': 'csv',
            'exercice_origine': '2025'
        })
        records_2025 = wizard_2025._get_records_to_export()
        self.assertIn(self.op_3, records_2025)
        self.assertNotIn(self.op_1, records_2025)
        self.assertTrue(all(r.exercice_origine == '2025' for r in records_2025))

        # 4. Filtre par période de dates
        wizard_dates = self.wizard_obj.create({
            'export_type': 'csv',
            'date_debut': date(2026, 4, 1),
            'date_fin': date(2026, 4, 30),
        })
        records_dates = wizard_dates._get_records_to_export()
        self.assertIn(self.op_2, records_dates)
        self.assertTrue(all(r.date_op >= date(2026, 4, 1) and r.date_op <= date(2026, 4, 30) for r in records_dates))

        # 5. Filtre par bénéficiaire
        wizard_part = self.wizard_obj.create({
            'export_type': 'csv',
            'beneficiaire_id': self.beneficiaire_1.id
        })
        records_part = wizard_part._get_records_to_export()
        self.assertIn(self.op_1, records_part)
        self.assertNotIn(self.op_2, records_part)
        self.assertTrue(all(r.beneficiaire_id == self.beneficiaire_1 for r in records_part))

    def test_05_export_traduction_etats(self):
        """Vérifie la traduction française de tous les états des OP lors de l'export."""
        op_draft = self.op_1
        op_sub = self.op_3
        op_paid = self.op_2
        op_app1 = self.op_obj.create({
            'numero_op': 'OP-TEST-APP1',
            'date_op': date(2026, 5, 1),
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.beneficiaire_1.id,
            'budget_abreviation': 'MDD',
            'montant_chiffre': 1000.0,
            'state': 'approved_1',
        })
        op_app2 = self.op_obj.create({
            'numero_op': 'OP-TEST-APP2',
            'date_op': date(2026, 5, 2),
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.beneficiaire_1.id,
            'budget_abreviation': 'MDD',
            'montant_chiffre': 2000.0,
            'state': 'approved_2',
        })
        op_cancel = self.op_obj.create({
            'numero_op': 'OP-TEST-CANCEL',
            'date_op': date(2026, 5, 3),
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.beneficiaire_1.id,
            'budget_abreviation': 'MDD',
            'montant_chiffre': 3000.0,
            'state': 'cancel',
        })

        test_ops = [op_draft, op_sub, op_app1, op_app2, op_paid, op_cancel]
        wizard = self.wizard_obj.with_context(
            active_ids=[o.id for o in test_ops],
            active_model='ordre.paiement'
        ).create({'export_type': 'csv'})
        wizard.action_generate_export()
        csv_text = base64.b64decode(wizard.file_data).decode('utf-8-sig')
        reader = list(csv.reader(io.StringIO(csv_text), delimiter=';'))

        state_by_num = {r[0]: r[14] for r in reader[1:]}
        self.assertEqual(state_by_num['OP-EXP-2026-001'], 'Brouillon')
        self.assertEqual(state_by_num['OP-EXP-2025-099'], 'Soumis')
        self.assertEqual(state_by_num['OP-TEST-APP1'], 'Validé Sous-ordonnateur')
        self.assertEqual(state_by_num['OP-TEST-APP2'], 'Validé Fondé de Pouvoir')
        self.assertEqual(state_by_num['OP-EXP-2026-002'], 'Payé')
        self.assertEqual(state_by_num['OP-TEST-CANCEL'], 'Annulé')

    def test_06_aucun_resultat_leve_user_error(self):
        """Vérifie qu'une UserError explicite est levée si aucun OP ne correspond aux filtres."""
        wizard = self.wizard_obj.create({
            'export_type': 'excel',
            'exercice_budgetaire': '2090',  # Année sans aucun OP
        })
        with self.assertRaises(UserError) as cm:
            wizard.action_generate_export()
        self.assertIn("Aucun ordre de paiement", str(cm.exception))

    def test_07_droits_acces_wizard(self):
        """Vérifie la présence et la configuration des ACL pour le wizard d'export."""
        # 1. Droits pour base.group_user
        access_base = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'ordre.paiement.export.wizard'),
            ('group_id', '=', self.env.ref('base.group_user').id),
        ])
        self.assertTrue(access_base)
        self.assertEqual(access_base.perm_read, 1)
        self.assertEqual(access_base.perm_create, 1)

        # 2. Droits pour group_ordre_paiement_comptable
        access_cpt = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'ordre.paiement.export.wizard'),
            ('group_id', '=', self.env.ref('ordre_paiement.group_ordre_paiement_comptable').id),
        ])
        self.assertTrue(access_cpt)
        self.assertEqual(access_cpt.perm_read, 1)
        self.assertEqual(access_cpt.perm_create, 1)

        # 3. Exécution du wizard
        wizard = self.wizard_obj.create({'export_type': 'csv'})
        self.assertTrue(wizard.id)
        wizard.action_generate_export()
        self.assertEqual(wizard.state, 'get')
