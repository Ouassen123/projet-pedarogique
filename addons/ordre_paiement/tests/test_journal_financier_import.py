# -*- coding: utf-8 -*-

import os
import io
import base64
import openpyxl
from datetime import date, datetime
from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError


class TestJournalFinancierImport(TransactionCase):
    """
    US-JRN-IMPORT : Tests d'importation sécurisée du Journal Financier 2025.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.wizard_obj = cls.env['journal.financier.import.wizard']
        cls.journal_obj = cls.env['journal.financier.ligne']
        candidate_paths = [
            "/mnt/extra-addons/ordre_paiement/static/exports/loubna_ziani.xlsx",
            r"C:\ordre_paiement_project\addons\ordre_paiement\static\exports\loubna_ziani.xlsx",
            r"C:\Users\AFRICAGAMING\Downloads\loubna ziani.xlsx",
        ]
        cls.excel_path = next((p for p in candidate_paths if os.path.exists(p)), candidate_paths[0])

    def _create_sample_excel_bytes(self, rows_data):
        """Génère un binaire Excel simulant la feuille 'journal ' pour les tests isolés."""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "journal "

        # Métadonnées Lignes 1-7
        ws.cell(2, 15, "Compte d'exploitation")
        ws.cell(3, 15, "1749011")
        ws.cell(5, 1, "Le journal - 2025 - ")

        # Ligne 8 : En-têtes
        headers = [
            "N° OP", "N° Compte", "Nature/Intitulé de la Rubrique ", "Année d'origine",
            "Colonne1", "Libellé", "N° Avis d'achat ", "Date Avis d'achat ",
            "date Pv nomination", "date Pv Ouverture ", "Date BC", "N° BC",
            "N° Facture", "Référence de paiement", "Date de paiement",
            "Recettes", "Dépenses", "solde ", "Date décaissement "
        ]
        for c, h in enumerate(headers, 1):
            ws.cell(8, c, h)

        # Lignes de données
        for r_idx, row in enumerate(rows_data, 9):
            for c_idx, val in enumerate(row, 1):
                ws.cell(r_idx, c_idx, val)

        out = io.BytesIO()
        wb.save(out)
        out.seek(0)
        return base64.b64encode(out.getvalue())

    def test_01_parsing_and_mapping_19_colonnes(self):
        """TEST 1: Vérifie le parsing exact des 19 colonnes et la qualification des types."""
        sample_rows = [
            # Ligne ouverture
            [None, None, None, None, None, " Disponible au 31/12/2024", None, None, None, None, None, None, None, None, datetime(2025, 1, 1), 100000.0, None, 100000.0, None],
            # Ligne recette OR
            ["OR. 01", "718-27", "Recette test", "2025", None, "Partenaire A", None, None, None, None, None, None, None, "Vir reçu", datetime(2025, 1, 10), 50000.0, None, 150000.0, None],
            # Ligne dépense OP
            ["1", "920.11.16", "Nettoyage", "2024", None, "Fournisseur A", None, None, None, None, None, "BC-01", "Fact-01", "Vir 01", datetime(2025, 1, 15), None, 20000.0, 130000.0, datetime(2025, 1, 20)],
            # Ligne dépense RAS
            ["2", "920.11.16", "Nettoyage", "2024", None, "Receveur de l'Administration Fiscale - Tanger", None, None, None, None, None, "BC-01", "Fact-01", "Vir L01", datetime(2025, 1, 15), None, 3000.0, 127000.0, datetime(2025, 1, 25)],
            # Ligne virement interne
            ["01/T", None, "Transfert", "2025", None, "Compte Recettes Propres", None, None, None, None, None, None, None, "Vir T1", datetime(2025, 2, 1), None, 7000.0, 120000.0, None],
            # Ligne Total à reporter
            [None, None, None, None, None, "Total à reporter", None, None, None, None, None, None, None, None, None, 150000.0, 30000.0, 120000.0, None]
        ]
        b64_file = self._create_sample_excel_bytes(sample_rows)
        wiz = self.wizard_obj.create({
            'file': b64_file,
            'filename': 'test_sample.xlsx'
        })
        wiz.action_preview()

        self.assertEqual(wiz.lignes_valides_count, 5, "5 lignes opérationnelles valides doivent être détectées")
        self.assertEqual(wiz.lignes_ignorees_count, 1, "La ligne Total à reporter doit être ignorée")
        self.assertFalse(wiz.has_errors, "Aucune erreur bloquante")
        self.assertFalse(wiz.has_duplicates, "Aucun doublon")
        self.assertEqual(wiz.solde_ouverture, 100000.0)
        self.assertEqual(wiz.solde_final_calcule, 120000.0)

        # Import effectif dans la transaction de test isolée
        wiz.action_import()
        records = self.journal_obj.search([('compte_financier', '=', 'subvention_exploitation')], order='date_operation asc, sequence asc')
        self.assertEqual(len(records), 5)
        
        # Vérification des types
        types = records.mapped('type_ecriture')
        self.assertEqual(types, ['ouverture', 'recette', 'depense_op', 'depense_op', 'virement_interne'])
        self.assertEqual(records[-1].solde_cumule, 120000.0)

    def test_02_import_real_file_2025_et_solde_final(self):
        """TEST 2: Teste l'import réel des 404 lignes 2025 et valide le solde à 200 452,93 DH."""
        if not os.path.exists(self.excel_path):
            self.skipTest(f"Fichier réel non présent à {self.excel_path}")

        with open(self.excel_path, 'rb') as f:
            b64_data = base64.b64encode(f.read())

        wiz = self.wizard_obj.create({
            'file': b64_data,
            'filename': 'loubna ziani.xlsx'
        })
        wiz.action_preview()

        # Contrôles de simulation
        self.assertEqual(wiz.lignes_valides_count, 404, "Le fichier 2025 doit comporter exactement 404 lignes valides")
        self.assertFalse(wiz.has_errors, "Le contrôle de cohérence doit passer sans erreur")
        self.assertFalse(wiz.has_duplicates, "Aucun doublon ne doit être détecté")
        self.assertAlmostEqual(wiz.solde_ouverture, 2338069.11, places=2)
        self.assertAlmostEqual(wiz.total_recettes, 5150813.91, places=2)
        self.assertAlmostEqual(wiz.total_depenses, 4950360.98, places=2)
        self.assertAlmostEqual(wiz.solde_final_calcule, 200452.93, places=2)

        # Import dans la sous-transaction isolée
        wiz.action_import()

        # Vérifications post-import en base
        imported_records = self.journal_obj.search([
            ('compte_financier', '=', 'subvention_exploitation'),
            ('active', '=', True)
        ], order='date_operation asc, sequence asc, id asc')

        self.assertEqual(len(imported_records), 404, "404 enregistrements doivent exister en base")
        
        # Ligne d'ouverture
        first_rec = imported_records[0]
        self.assertEqual(first_rec.type_ecriture, 'ouverture')
        self.assertEqual(first_rec.sequence, 0)
        self.assertAlmostEqual(first_rec.montant_recette, 2338069.11, places=2)
        self.assertAlmostEqual(first_rec.solde_cumule, 2338069.11, places=2)

        # Dernier enregistrement et solde final
        last_rec = imported_records[-1]
        self.assertAlmostEqual(last_rec.solde_cumule, 200452.93, places=2, msg="Le solde final calculé en base doit être exactement 200 452,93 DH")

    def test_03_anti_doublon_detection_and_blocking(self):
        """TEST 3: Vérifie que toute tentative de réimportation détecte les collisions et bloque l'import."""
        if not os.path.exists(self.excel_path):
            self.skipTest("Fichier réel non présent")

        with open(self.excel_path, 'rb') as f:
            b64_data = base64.b64encode(f.read())

        # Premier import
        wiz1 = self.wizard_obj.create({'file': b64_data, 'filename': 'loubna ziani.xlsx'})
        wiz1.action_preview()
        wiz1.action_import()

        # Deuxième tentative d'import identique
        wiz2 = self.wizard_obj.create({'file': b64_data, 'filename': 'loubna ziani.xlsx'})
        wiz2.action_preview()

        self.assertTrue(wiz2.has_duplicates, "Les doublons doivent être détectés")
        self.assertIn("BLOCAGE", wiz2.log_details)

        # La confirmation d'import doit lever une UserError bloquante
        with self.assertRaises(UserError):
            wiz2.action_import()

    def test_04_preservation_ordre_intra_day(self):
        """TEST 4: Vérifie que les écritures de même date conservent strictement leur ordre d'origine."""
        if not os.path.exists(self.excel_path):
            self.skipTest("Fichier réel non présent")

        with open(self.excel_path, 'rb') as f:
            b64_data = base64.b64encode(f.read())

        wiz = self.wizard_obj.create({'file': b64_data, 'filename': 'loubna ziani.xlsx'})
        wiz.action_preview()
        wiz.action_import()

        same_date_records = self.journal_obj.search([
            ('compte_financier', '=', 'subvention_exploitation'),
            ('date_operation', '=', '2025-03-12')
        ], order='sequence asc')

        self.assertTrue(len(same_date_records) > 10, "Plusieurs écritures doivent exister au 12/03/2025")
        sequences = [r.sequence for r in same_date_records]
        self.assertEqual(sequences, sorted(sequences), "Les séquences doivent être strictement croissantes")

    def test_05_rejet_fichier_invalide(self):
        """TEST 5: Vérifie le rejet des fichiers sans feuille 'journal' ou avec anomalies."""
        # Fichier sans feuille journal
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "autre_feuille"
        out = io.BytesIO()
        wb.save(out)
        out.seek(0)
        b64_bad = base64.b64encode(out.getvalue())

        wiz = self.wizard_obj.create({'file': b64_bad, 'filename': 'bad.xlsx'})
        with self.assertRaises(UserError):
            wiz.action_preview()

    def test_06_atomicite_rollback_en_cas_erreur(self):
        """TEST 6: Vérifie qu'en cas d'erreur de solde ou de validation, aucun enregistrement partiel ne subsiste."""
        sample_rows_corrupted = [
            [None, None, None, None, None, " Disponible au 31/12/2024", None, None, None, None, None, None, None, None, datetime(2025, 1, 1), 100000.0, None, 100000.0, None],
            # Discordance intentionnelle de solde Excel (130000 vs calculé 120000)
            ["1", "920", "Test", "2024", None, "Fournisseur B", None, None, None, None, None, "BC", "Fact", "Vir", datetime(2025, 1, 15), None, 20000.0, 130000.0, None],
        ]
        b64_corrupt = self._create_sample_excel_bytes(sample_rows_corrupted)
        wiz = self.wizard_obj.create({'file': b64_corrupt, 'filename': 'corrupt.xlsx'})
        wiz.action_preview()
        self.assertTrue(wiz.has_errors)

        with self.assertRaises(UserError):
            wiz.action_import()

        # Vérification qu'aucune ligne n'a été insérée
        recs = self.journal_obj.search([('libelle', '=', 'Fournisseur B')])
        self.assertEqual(len(recs), 0)
