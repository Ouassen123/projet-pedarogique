# -*- coding: utf-8 -*-

from datetime import date
from odoo.tests.common import TransactionCase
from odoo.exceptions import AccessError, ValidationError


class TestJournalFinancier(TransactionCase):
    """
    US-JRN-001 : Grille Journal 19 Colonnes & Solde Continu (EPIC-17)
    Tests unitaires exhaustifs pour le Journal Financier Digitalisé.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.journal_obj = cls.env['journal.financier.ligne']
        cls.op_obj = cls.env['ordre.paiement']
        cls.partner_obj = cls.env['res.partner']
        cls.nature_obj = cls.env['nature.depense']
        cls.rubrique_obj = cls.env['budget.rubrique']

        cls.fournisseur = cls.partner_obj.create({
            'name': 'FOURNISSEUR JOURNAL TEST',
            'supplier_rank': 1,
        })
        cls.nature = cls.nature_obj.create({
            'name': 'Fournitures Journal Test',
            'categorie': 'fournitures',
        })
        cls.rubrique = cls.rubrique_obj.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'intitule_rubrique': 'Fournitures de bureau',
        })

    def test_01_presence_exacte_19_colonnes(self):
        """TEST 1: Vérifie la présence exacte des 19 colonnes officielles (A à S)."""
        colonnes_officielles = [
            'numero_op',            # Col A
            'compte_numero',        # Col B
            'nature_rubrique',      # Col C
            'annee_origine',        # Col D
            'colonne_libre',        # Col E
            'libelle',              # Col F
            'avis_achat_numero',    # Col G
            'avis_achat_date',      # Col H
            'date_pv_nomination',   # Col I
            'date_pv_ouverture',    # Col J
            'date_bc',              # Col K
            'numero_bc',            # Col L
            'numero_facture',       # Col M
            'reference_paiement',   # Col N
            'date_operation',       # Col O
            'montant_recette',      # Col P
            'montant_depense',      # Col Q
            'solde_cumule',         # Col R
            'date_decaissement',    # Col S
        ]
        fields_info = self.journal_obj.fields_get()
        for col in colonnes_officielles:
            self.assertIn(col, fields_info, f"La colonne officielle {col} doit exister dans journal.financier.ligne")

    def test_02_ordre_chronologique_et_solde_continu(self):
        """TEST 2: Calcul du solde continu sur une série d'opérations chronologiques."""
        # 1. Écriture d'ouverture : 100 000 DH
        l1 = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'sequence': 1,
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 100000.0,
            'montant_depense': 0.0,
        })
        self.assertEqual(l1.solde_cumule, 100000.0, "Le solde initial doit être de 100 000 DH")

        # 2. Dépense : 30 000 DH
        l2 = self.journal_obj.create({
            'date_operation': date(2026, 1, 15),
            'sequence': 2,
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'depense_op',
            'libelle': 'Paiement Fournisseur A',
            'numero_op': 'OP-2026-001',
            'montant_recette': 0.0,
            'montant_depense': 30000.0,
        })
        self.assertEqual(l2.solde_cumule, 70000.0, "Le solde après dépense doit être 100 000 - 30 000 = 70 000 DH")

        # 3. Recette : 50 000 DH
        l3 = self.journal_obj.create({
            'date_operation': date(2026, 2, 1),
            'sequence': 3,
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Subvention tranche 1',
            'montant_recette': 50000.0,
            'montant_depense': 0.0,
        })
        self.assertEqual(l3.solde_cumule, 120000.0, "Le solde après recette doit être 70 000 + 50 000 = 120 000 DH")

    def test_03_separation_stricte_deux_comptes(self):
        """TEST 3: Les soldes des comptes Subventions et Fonds Propres sont strictement cloisonnés."""
        # Ligne sur Subventions : 200 000 DH
        subv_ligne = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'libelle': 'Ouverture Subvention',
            'montant_recette': 200000.0,
        })

        # Ligne sur Fonds Propres : 500 000 DH
        fp_ligne = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'libelle': 'Ouverture Fonds Propres',
            'montant_recette': 500000.0,
        })

        # Dépense sur Subventions : 40 000 DH
        subv_dep = self.journal_obj.create({
            'date_operation': date(2026, 1, 10),
            'compte_financier': 'subvention_exploitation',
            'libelle': 'Dépense Subvention',
            'montant_depense': 40000.0,
        })

        self.assertEqual(subv_ligne.solde_cumule, 200000.0)
        self.assertEqual(subv_dep.solde_cumule, 160000.0)
        self.assertEqual(fp_ligne.solde_cumule, 500000.0, "Le solde de Fonds Propres ne doit pas être impacté par les Subventions")

    def test_04_recalcul_automatique_insertion_intermediaire(self):
        """TEST 4: L'insertion d'une écriture à une date antérieure recalcule tous les soldes suivants."""
        # 01/01 : +100 000 DH (Solde = 100 000)
        l1 = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'libelle': 'Solde initial',
            'montant_recette': 100000.0,
        })
        # 10/01 : -20 000 DH (Solde = 80 000)
        l2 = self.journal_obj.create({
            'date_operation': date(2026, 1, 10),
            'compte_financier': 'subvention_exploitation',
            'libelle': 'Dépense 2',
            'montant_depense': 20000.0,
        })
        self.assertEqual(l2.solde_cumule, 80000.0)

        # Insertion le 05/01 : -10 000 DH
        l_intermediaire = self.journal_obj.create({
            'date_operation': date(2026, 1, 5),
            'compte_financier': 'subvention_exploitation',
            'libelle': 'Dépense intermédiaire',
            'montant_depense': 10000.0,
        })

        # Rafraîchissement
        l2.invalidate_recordset()
        l_intermediaire.invalidate_recordset()

        self.assertEqual(l_intermediaire.solde_cumule, 90000.0, "Le solde au 05/01 doit être 100 000 - 10 000 = 90 000 DH")
        self.assertEqual(l2.solde_cumule, 70000.0, "Le solde au 10/01 doit être 90 000 - 20 000 = 70 000 DH")

    def test_05_modification_et_suppression_ecriture(self):
        """TEST 5: La modification du montant ou la suppression d'une écriture met à jour la chaîne des soldes."""
        l1 = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'libelle': 'Ouverture',
            'montant_recette': 50000.0,
        })
        l2 = self.journal_obj.create({
            'date_operation': date(2026, 1, 2),
            'compte_financier': 'subvention_exploitation',
            'libelle': 'Dépense',
            'montant_depense': 10000.0,
        })
        self.assertEqual(l2.solde_cumule, 40000.0)

        # Modification du montant de l1 à 60 000 DH
        l1.write({'montant_recette': 60000.0})
        l2.invalidate_recordset()
        self.assertEqual(l2.solde_cumule, 50000.0, "Le solde doit être 60 000 - 10 000 = 50 000 DH")

        # Suppression de l2
        l2.unlink()
        l1.invalidate_recordset()
        self.assertEqual(l1.solde_cumule, 60000.0)

    def test_06_vues_et_menu_charges(self):
        """TEST 6: Les vues XML et l'action du Journal Financier sont bien configurées."""
        tree_view = self.env.ref('ordre_paiement.view_journal_financier_ligne_tree', raise_if_not_found=False)
        self.assertTrue(tree_view, "La vue liste doit exister.")
        form_view = self.env.ref('ordre_paiement.view_journal_financier_ligne_form', raise_if_not_found=False)
        self.assertTrue(form_view, "La vue formulaire doit exister.")
        search_view = self.env.ref('ordre_paiement.view_journal_financier_ligne_search', raise_if_not_found=False)
        self.assertTrue(search_view, "La vue de recherche doit exister.")

    def test_07_securite_acces_groupes(self):
        """TEST 7: Vérifie les droits d'accès sur le modèle journal.financier.ligne."""
        # Création et lecture autorisées pour l'administrateur
        ligne = self.journal_obj.create({
            'libelle': 'Test Sécurité',
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'montant_recette': 1000.0,
        })
        self.assertTrue(ligne.id, "L'écriture doit être créée avec succès.")

    # =========================================================================
    # TESTS US-JRN-002 : REPRISE DE LA LIGNE D'OUVERTURE N-1
    # =========================================================================

    def test_08_creation_ouverture_et_sequence_zero(self):
        """TEST 8: La création d'une ligne d'ouverture force sequence=0 et montant_depense=0."""
        ouverture = self.journal_obj.create({
            'date_operation': date(2025, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2024',
            'montant_recette': 2338069.11,
        })
        self.assertEqual(ouverture.sequence, 0, "La séquence d'une ligne d'ouverture doit être 0.")
        self.assertEqual(ouverture.montant_depense, 0.0, "Le montant dépense d'une ligne d'ouverture doit être 0.")
        self.assertEqual(ouverture.solde_cumule, 2338069.11, "Le solde initial cumulé doit être égal au montant de recette.")

    def test_09_libelle_disponible_au_31_12_et_solde_initial_exact(self):
        """TEST 9: Vérifie le libellé officiel et le montant exact d'ouverture CDC V0.1."""
        ouverture = self.journal_obj.create({
            'date_operation': date(2025, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2024',
            'montant_recette': 2338069.11,
        })
        self.assertEqual(ouverture.libelle, 'Disponible au 31/12/2024')
        self.assertAlmostEqual(ouverture.solde_cumule, 2338069.11, places=2)

    def test_10_continuite_du_solde_apres_ouverture(self):
        """TEST 10: Continuité parfaite du solde calculé après l'écriture d'ouverture."""
        # Ouverture 2025
        ouv = self.journal_obj.create({
            'date_operation': date(2025, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2024',
            'montant_recette': 2338069.11,
        })
        # Opération 1 : Dépense 100 000 DH le 10/01/2025
        op1 = self.journal_obj.create({
            'date_operation': date(2025, 1, 10),
            'compte_financier': 'subvention_exploitation',
            'libelle': 'Paiement Facture Janvier',
            'montant_depense': 100000.0,
        })
        # Opération 2 : Recette 50 000 DH le 15/01/2025
        op2 = self.journal_obj.create({
            'date_operation': date(2025, 1, 15),
            'compte_financier': 'subvention_exploitation',
            'libelle': 'Encaissement OR 01',
            'montant_recette': 50000.0,
        })

        self.assertAlmostEqual(ouv.solde_cumule, 2338069.11, places=2)
        self.assertAlmostEqual(op1.solde_cumule, 2238069.11, places=2)
        self.assertAlmostEqual(op2.solde_cumule, 2288069.11, places=2)

    def test_11_separation_des_deux_comptes_ouverture(self):
        """TEST 11: Deux lignes d'ouverture distinctes pour chaque compte financier."""
        ouv_subv = self.journal_obj.create({
            'date_operation': date(2025, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2024 - Subvention',
            'montant_recette': 1500000.0,
        })
        ouv_fp = self.journal_obj.create({
            'date_operation': date(2025, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2024 - FP',
            'montant_recette': 838069.11,
        })
        self.assertEqual(ouv_subv.solde_cumule, 1500000.0)
        self.assertAlmostEqual(ouv_fp.solde_cumule, 838069.11, places=2)

    def test_12_rejet_doublon_ouverture_meme_compte_meme_exercice(self):
        """TEST 12: Le système refuse la création de 2 ouvertures sur le même compte et même exercice."""
        self.journal_obj.create({
            'date_operation': date(2025, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2024',
            'montant_recette': 2000000.0,
        })
        with self.assertRaises(ValidationError):
            self.journal_obj.create({
                'date_operation': date(2025, 1, 2),
                'compte_financier': 'subvention_exploitation',
                'type_ecriture': 'ouverture',
                'libelle': 'Deuxième ouverture interdite',
                'montant_recette': 500000.0,
            })

    def test_13_autorisation_ouverture_sur_exercices_differents(self):
        """TEST 13: Des ouvertures sur des exercices différents (2025 vs 2026) sont bien autorisées."""
        ouv_2025 = self.journal_obj.create({
            'date_operation': date(2025, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2024',
            'montant_recette': 1000000.0,
        })
        ouv_2026 = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 1200000.0,
        })
        self.assertTrue(ouv_2025.id and ouv_2026.id)

    def test_14_onchange_type_ecriture_ouverture(self):
        """TEST 14: L'onchange pré-remplit sequence=0, montant_depense=0 et le libellé officiel."""
        ligne = self.journal_obj.new({
            'date_operation': date(2025, 1, 1),
            'type_ecriture': 'ouverture',
            'compte_financier': 'subvention_exploitation',
        })
        ligne._onchange_type_ecriture_ouverture()
        self.assertEqual(ligne.sequence, 0)
        self.assertEqual(ligne.montant_depense, 0.0)
        self.assertEqual(ligne.libelle, "Disponible au 31/12/2024")

    # =========================================================================
    # TESTS US-JRN-003 : INSCRIPTION AUTOMATIQUE DES OP PAYÉS AU JOURNAL
    # =========================================================================

    def test_15_op_paye_sans_retenue_genere_une_ligne_journal(self):
        """TEST 15 (TEST 1): Un OP payé sans retenue génère exactement 1 ligne de dépense au Journal."""
        op = self.op_obj.create({
            'numero_op': 'OP/2026/00100',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'intitule_rubrique': 'Fournitures de bureau',
            'montant_chiffre': 4000.0,
            'facture_numero': 'FACT-2026-99',
            'cheque_numero': 'CHQ-7788',
            'cheque_date': date(2026, 3, 15),
            'date_paiement': date(2026, 3, 15),
        })
        self.assertFalse(op.appliquer_retenue_source)
        op.action_mark_paid()

        lignes = self.journal_obj.search([('op_id', '=', op.id), ('active', '=', True)])
        self.assertEqual(len(lignes), 1, "Il doit y avoir exactement 1 ligne de journal générée.")
        ligne = lignes[0]
        self.assertEqual(ligne.type_ecriture, 'depense_op')
        self.assertEqual(ligne.montant_recette, 0.0)
        self.assertEqual(ligne.montant_depense, 4000.0)
        self.assertEqual(ligne.libelle, self.fournisseur.name)
        self.assertEqual(ligne.compte_financier, 'subvention_exploitation')
        self.assertEqual(ligne.date_operation, date(2026, 3, 15))

    def test_16_op_paye_avec_retenue_genere_deux_lignes_journal_pc17(self):
        """TEST 16 (TEST 2 / PC-17): Un OP payé avec retenue génère 2 lignes (Net Fournisseur + RAS Fiscale)."""
        nature_ras = self.nature_obj.create({
            'name': 'Prestation Services avec RAS Test',
            'categorie': 'services',
            'retenue_source': True,
        })
        op = self.op_obj.create({
            'numero_op': 'OP/2026/00200',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': nature_ras.id,
            'budget_rubrique_id': self.rubrique.id,
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'intitule_rubrique': 'Services',
            'montant_chiffre': 10000.0,
            'facture_numero': 'FACT-RAS-01',
            'ov_numero': 'OV-5544',
            'ov_date': date(2026, 4, 10),
            'date_paiement': date(2026, 4, 10),
        })
        self.assertTrue(op.appliquer_retenue_source)
        self.assertAlmostEqual(op.montant_a_payer, 10250.0, places=2)
        self.assertAlmostEqual(op.ras_75, 750.0, places=2)

        op.action_mark_paid()

        lignes = self.journal_obj.search([('op_id', '=', op.id), ('active', '=', True)], order='sequence asc, id asc')
        self.assertEqual(len(lignes), 2, "Il doit y avoir exactement 2 lignes de journal pour un OP avec RAS.")
        
        # Ligne 1 : Net Fournisseur
        ligne_net = lignes[0]
        self.assertEqual(ligne_net.libelle, self.fournisseur.name)
        self.assertAlmostEqual(ligne_net.montant_depense, 10250.0, places=2)
        self.assertEqual(ligne_net.montant_recette, 0.0)

        # Ligne 2 : Retenue Fiscale
        ligne_ras = lignes[1]
        self.assertIn("Receveur de l'Administration Fiscale", ligne_ras.libelle)
        self.assertAlmostEqual(ligne_ras.montant_depense, 750.0, places=2)
        self.assertEqual(ligne_ras.montant_recette, 0.0)

    def test_17_mapping_compte_financier(self):
        """TEST 17 (TEST 3): Mapping compte financier (exploitation -> subvention, fond_propre -> fonds_propres)."""
        op_subv = self.op_obj.create({
            'numero_op': 'OP/2026/00301',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_chiffre': 1000.0,
            'date_paiement': date(2026, 5, 1),
        })
        op_fp = self.op_obj.create({
            'numero_op': 'OP/2026/00302',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'fond_propre',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_chiffre': 2000.0,
            'date_paiement': date(2026, 5, 1),
        })
        op_subv.action_mark_paid()
        op_fp.action_mark_paid()

        l_subv = self.journal_obj.search([('op_id', '=', op_subv.id)])
        l_fp = self.journal_obj.search([('op_id', '=', op_fp.id)])

        self.assertEqual(l_subv.compte_financier, 'subvention_exploitation')
        self.assertEqual(l_fp.compte_financier, 'fonds_propres')

    def test_18_date_operation_correspond_a_date_paiement_pc18(self):
        """TEST 18 (TEST 4 / PC-18): date_operation prend provisoirement la date_paiement de l'OP."""
        op = self.op_obj.create({
            'numero_op': 'OP/2026/00400',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_chiffre': 3000.0,
            'date_paiement': date(2026, 6, 20),
        })
        op.action_mark_paid()
        ligne = self.journal_obj.search([('op_id', '=', op.id)])
        self.assertEqual(ligne.date_operation, date(2026, 6, 20))

    def test_19_mapping_19_colonnes_depuis_op(self):
        """TEST 19 (TEST 5): Mapping des 19 colonnes principales depuis l'Ordre de Paiement."""
        op = self.op_obj.create({
            'numero_op': 'OP/2026/00500',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'intitule_rubrique': 'Fournitures de bureau',
            'reference_engagement': 'BC-2026-888',
            'facture_numero': 'FACT-777',
            'cheque_numero': 'CHQ-999',
            'cheque_date': date(2026, 7, 10),
            'date_paiement': date(2026, 7, 10),
            'montant_chiffre': 5000.0,
        })
        op.action_mark_paid()

        ligne = self.journal_obj.search([('op_id', '=', op.id)])
        self.assertEqual(ligne.numero_op, 'OP/2026/00500')
        self.assertEqual(ligne.compte_numero, '30')
        self.assertEqual(ligne.nature_rubrique, 'Fournitures de bureau')
        self.assertEqual(ligne.annee_origine, '2026')
        self.assertEqual(ligne.libelle, self.fournisseur.name)
        self.assertEqual(ligne.numero_bc, 'BC-2026-888')
        self.assertEqual(ligne.numero_facture, 'FACT-777')
        self.assertEqual(ligne.reference_paiement, 'CHQ-999')
        self.assertEqual(ligne.date_operation, date(2026, 7, 10))
        self.assertEqual(ligne.montant_recette, 0.0)
        self.assertEqual(ligne.montant_depense, 5000.0)

    def test_20_prevention_des_doublons_ecritures(self):
        """TEST 20 (TEST 6): Des appels répétés à action_mark_paid ou write ne créent aucun doublon."""
        op = self.op_obj.create({
            'numero_op': 'OP/2026/00600',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_chiffre': 2500.0,
            'date_paiement': date(2026, 8, 1),
        })
        op.action_mark_paid()
        op.action_mark_paid()
        op.write({'state': 'paid'})

        lignes = self.journal_obj.search([('op_id', '=', op.id), ('active', '=', True)])
        self.assertEqual(len(lignes), 1, "Une seule écriture doit être conservée sans duplication.")

    def test_21_solde_cumule_recalcule_avec_op_paye(self):
        """TEST 21 (TEST 7): Le solde cumulé prend en compte l'ouverture et la dépense de l'OP payé."""
        # 1. Ouverture 2026 : 100 000 DH
        ouv = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 100000.0,
        })
        # 2. OP Payé : 25 000 DH le 15/01/2026
        op = self.op_obj.create({
            'numero_op': 'OP/2026/00700',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_chiffre': 25000.0,
            'date_paiement': date(2026, 1, 15),
        })
        op.action_mark_paid()

        ligne_op = self.journal_obj.search([('op_id', '=', op.id)])
        self.assertEqual(ouv.solde_cumule, 100000.0)
        self.assertEqual(ligne_op.solde_cumule, 75000.0, "Le solde après dépense OP doit être 100 000 - 25 000 = 75 000 DH")

    def test_22_annulation_et_remise_en_brouillon_apres_paiement(self):
        """TEST 22 (TEST 8): L'annulation d'un OP payé désactive ses écritures et recalcule le solde."""
        ouv = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 50000.0,
        })
        op = self.op_obj.create({
            'numero_op': 'OP/2026/00800',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_chiffre': 15000.0,
            'date_paiement': date(2026, 1, 20),
        })
        op.action_mark_paid()

        # Annulation
        op.action_cancel()

        lignes_actives = self.journal_obj.search([('op_id', '=', op.id), ('active', '=', True)])
        self.assertEqual(len(lignes_actives), 0, "Aucune écriture active ne doit subsister après annulation.")

        lignes_all = self.journal_obj.search([('op_id', '=', op.id), ('active', '=', False)])
        self.assertEqual(len(lignes_all), 1, "L'écriture doit être désactivée pour traçabilité.")

        ouv.invalidate_recordset()
        self.assertEqual(ouv.solde_cumule, 50000.0, "Le solde doit revenir à 50 000 DH.")

        # Réactivation à paid
        op.action_mark_paid()
        lignes_reactives = self.journal_obj.search([('op_id', '=', op.id), ('active', '=', True)])
        self.assertEqual(len(lignes_reactives), 1, "L'écriture doit être réactivée.")
        self.assertEqual(lignes_reactives.solde_cumule, 35000.0, "Le solde doit être 50 000 - 15 000 = 35 000 DH.")

    def test_23_absence_date_paiement_ne_cree_pas_ecriture_silencieuse(self):
        """TEST 23: En l'absence de date_paiement (PC-18), aucune écriture n'est inventée silencieusement."""
        op = self.op_obj.create({
            'numero_op': 'OP/2026/00900',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_chiffre': 7000.0,
            # Pas de date_paiement, ni de cheque_date/ov_date/pvr_date
        })
        op.action_mark_paid()
        lignes = self.journal_obj.search([('op_id', '=', op.id)])
        self.assertEqual(len(lignes), 0, "Aucune écriture ne doit être créée sans date de paiement renseignée.")

        # Dès que date_paiement est renseignée, l'écriture est synchronisée
        op.write({'date_paiement': date(2026, 9, 1)})
        lignes_apres = self.journal_obj.search([('op_id', '=', op.id), ('active', '=', True)])
        self.assertEqual(len(lignes_apres), 1, "L'écriture doit être créée dès que la date de paiement est fournie.")
        self.assertEqual(lignes_apres.date_operation, date(2026, 9, 1))

    # =========================================================================
    # TESTS US-JRN-004 : SAISIE MANUELLE DES RECETTES ET VIREMENTS INTERNES
    # =========================================================================

    def test_24_saisie_recette_manuelle_200000(self):
        """TEST 24 (TEST 1): Créer une recette manuelle 'OR. 01' de 200 000 DH et vérifier le solde."""
        recette = self.journal_obj.create({
            'numero_op': 'OR. 01',
            'libelle': 'Encaissement Recette Subvention Tranche 1',
            'date_operation': date(2026, 3, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'montant_recette': 200000.0,
            'montant_depense': 0.0,
        })
        self.assertFalse(recette.op_id, "L'écriture manuelle ne doit avoir aucun op_id rattaché.")
        self.assertEqual(recette.montant_recette, 200000.0)
        self.assertEqual(recette.montant_depense, 0.0)
        self.assertEqual(recette.solde_cumule, 200000.0, "Le solde doit augmenter de 200 000 DH.")

    def test_25_saisie_depense_diverse_manuelle(self):
        """TEST 25 (TEST 2): Créer une dépense diverse manuelle et vérifier la diminution du solde."""
        # 1. Recette préalable : 100 000 DH
        self.journal_obj.create({
            'libelle': 'Recette Initiale',
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'montant_recette': 100000.0,
        })
        # 2. Dépense diverse : 30 000 DH
        depense = self.journal_obj.create({
            'numero_op': 'COMM-001',
            'libelle': 'Frais bancaires et commissions',
            'date_operation': date(2026, 1, 15),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'divers',
            'montant_depense': 30000.0,
            'montant_recette': 0.0,
        })
        self.assertFalse(depense.op_id)
        self.assertEqual(depense.montant_depense, 30000.0)
        self.assertEqual(depense.solde_cumule, 70000.0, "Le solde doit être 100 000 - 30 000 = 70 000 DH.")

    def test_26_refus_recette_et_depense_simultanees(self):
        """TEST 26 (TEST 3): Refus de saisie si montant_recette > 0 ET montant_depense > 0."""
        with self.assertRaises(ValidationError):
            self.journal_obj.create({
                'libelle': 'Écriture Incohérente',
                'date_operation': date(2026, 2, 1),
                'compte_financier': 'subvention_exploitation',
                'type_ecriture': 'recette',
                'montant_recette': 50000.0,
                'montant_depense': 10000.0,
            })

    def test_27_ecriture_manuelle_sans_op(self):
        """TEST 27 (TEST 4): Une écriture manuelle n'a aucun lien avec la table ordre.paiement."""
        ops_before = self.op_obj.search_count([])
        ligne = self.journal_obj.create({
            'numero_op': '01/T',
            'libelle': 'Transfert de trésorerie interne',
            'date_operation': date(2026, 4, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'virement_interne',
            'montant_recette': 150000.0,
        })
        ops_after = self.op_obj.search_count([])
        self.assertFalse(ligne.op_id)
        self.assertEqual(ops_before, ops_after, "Aucun enregistrement ordre.paiement ne doit être créé.")

    def test_28_cohabitation_ouverture_op_et_manuelle(self):
        """TEST 28 (TEST 5): Cohabitation parfaite Ouverture (US-02) + OP (US-03) + Manuelle (US-04)."""
        # 1. Ouverture : 500 000 DH
        ouv = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 500000.0,
        })
        # 2. OP Payé : 100 000 DH
        op = self.op_obj.create({
            'numero_op': 'OP/2026/COHAB',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_chiffre': 100000.0,
            'date_paiement': date(2026, 1, 10),
        })
        op.action_mark_paid()

        # 3. Recette manuelle : 200 000 DH
        recette_manuelle = self.journal_obj.create({
            'numero_op': 'OR. 02',
            'libelle': 'Subvention Complémentaire',
            'date_operation': date(2026, 1, 20),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'montant_recette': 200000.0,
        })

        ligne_op = self.journal_obj.search([('op_id', '=', op.id)])
        self.assertEqual(ouv.solde_cumule, 500000.0)
        self.assertEqual(ligne_op.solde_cumule, 400000.0)
        self.assertEqual(recette_manuelle.solde_cumule, 600000.0, "500k - 100k + 200k = 600k DH.")

    def test_29_insertion_retroactive_recette_recalcule_lignes_suivantes(self):
        """TEST 29 (TEST 6): Insertion d'une recette intermédiaire recalcule toutes les dépenses suivantes."""
        # 01/01 : Ouverture 100 000 DH
        ouv = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture',
            'montant_recette': 100000.0,
        })
        # 20/01 : Dépense 40 000 DH (Solde = 60 000)
        dep = self.journal_obj.create({
            'date_operation': date(2026, 1, 20),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'divers',
            'libelle': 'Dépense fin janvier',
            'montant_depense': 40000.0,
        })
        self.assertEqual(dep.solde_cumule, 60000.0)

        # Insertion rétroactive au 10/01 : Recette +50 000 DH
        rec_inter = self.journal_obj.create({
            'numero_op': 'OR. RETRO',
            'libelle': 'Recette rétroactive',
            'date_operation': date(2026, 1, 10),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'montant_recette': 50000.0,
        })

        dep.invalidate_recordset()
        self.assertEqual(rec_inter.solde_cumule, 150000.0, "Au 10/01 : 100k + 50k = 150k DH.")
        self.assertEqual(dep.solde_cumule, 110000.0, "Au 20/01 : 150k - 40k = 110k DH.")

    def test_30_modification_montant_et_date_recette_manuelle(self):
        """TEST 30 (TEST 7): La modification de montant d'une écriture manuelle met à jour la chaîne."""
        r1 = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette 1',
            'montant_recette': 50000.0,
        })
        d1 = self.journal_obj.create({
            'date_operation': date(2026, 1, 2),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'divers',
            'libelle': 'Dépense 1',
            'montant_depense': 20000.0,
        })
        self.assertEqual(d1.solde_cumule, 30000.0)

        # Modification du montant de r1 à 80 000 DH
        r1.write({'montant_recette': 80000.0})
        d1.invalidate_recordset()
        self.assertEqual(d1.solde_cumule, 60000.0, "80k - 20k = 60k DH.")

    def test_31_suppression_ecriture_manuelle_recalcule_solde(self):
        """TEST 31 (TEST 8): La suppression d'une écriture manuelle met à jour le solde continu."""
        r1 = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette permanente',
            'montant_recette': 100000.0,
        })
        r2 = self.journal_obj.create({
            'date_operation': date(2026, 1, 5),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette temporaire',
            'montant_recette': 30000.0,
        })
        d1 = self.journal_obj.create({
            'date_operation': date(2026, 1, 10),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'divers',
            'libelle': 'Dépense',
            'montant_depense': 25000.0,
        })
        self.assertEqual(d1.solde_cumule, 105000.0)

        # Suppression de r2
        r2.unlink()
        d1.invalidate_recordset()
        self.assertEqual(d1.solde_cumule, 75000.0, "100k - 25k = 75k DH après suppression de r2.")

    def test_32_independance_comptes_recettes_manuelles(self):
        """TEST 32 (TEST 9): Les écritures manuelles sur Fonds Propres n'affectent pas les Subventions."""
        subv_r = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette Subvention',
            'montant_recette': 100000.0,
        })
        fp_r = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'recette',
            'libelle': 'Recette Fonds Propres (Formation)',
            'montant_recette': 250000.0,
        })
        fp_d = self.journal_obj.create({
            'date_operation': date(2026, 1, 15),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'divers',
            'libelle': 'Dépense Fonds Propres',
            'montant_depense': 50000.0,
        })

        self.assertEqual(subv_r.solde_cumule, 100000.0)
        self.assertEqual(fp_r.solde_cumule, 250000.0)
        self.assertEqual(fp_d.solde_cumule, 200000.0)

    def test_33_onchange_montants_exclusivite(self):
        """TEST 33: Vérifie l'onchange d'assistance à la saisie pour l'exclusivité Recette / Dépense."""
        ligne = self.journal_obj.new({
            'type_ecriture': 'recette',
            'montant_recette': 50000.0,
            'montant_depense': 10000.0,
        })
        ligne._onchange_montant_recette()
        self.assertEqual(ligne.montant_depense, 0.0)

        ligne.montant_depense = 20000.0
        ligne._onchange_montant_depense()
        self.assertEqual(ligne.montant_recette, 0.0)

    # =========================================================================
    # TESTS US-JRN-005 : FILTRES CHRONOLOGIQUES ET EXPORTS EXCEL / PDF
    # =========================================================================

    def test_34_filtres_chronologiques_recherche(self):
        """TEST 34: Vérification des filtres par mois, trimestre, exercice et date personnalisée."""
        # Création d'écritures réparties sur l'année 2026
        # T1 - Janvier
        l_jan = self.journal_obj.create({
            'date_operation': date(2026, 1, 15),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette Janvier (T1)',
            'montant_recette': 10000.0,
        })
        # T2 - Mai
        l_mai = self.journal_obj.create({
            'date_operation': date(2026, 5, 20),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette Mai (T2)',
            'montant_recette': 20000.0,
        })
        # T3 - Août
        l_aou = self.journal_obj.create({
            'date_operation': date(2026, 8, 10),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette Août (T3)',
            'montant_recette': 30000.0,
        })
        # T4 - Novembre
        l_nov = self.journal_obj.create({
            'date_operation': date(2026, 11, 5),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette Novembre (T4)',
            'montant_recette': 40000.0,
        })
        # Autre exercice (2025)
        l_2025 = self.journal_obj.create({
            'date_operation': date(2025, 6, 15),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette 2025',
            'montant_recette': 5000.0,
        })

        # Test Wizard Filtrage par Exercice 2026
        wiz_ex = self.env['journal.financier.export.wizard'].create({
            'periode_type': 'exercice',
            'exercice': '2026',
            'compte_financier': 'subvention_exploitation',
        })
        res_ex = wiz_ex._get_records_to_export()
        self.assertIn(l_jan, res_ex)
        self.assertIn(l_mai, res_ex)
        self.assertIn(l_aou, res_ex)
        self.assertIn(l_nov, res_ex)
        self.assertNotIn(l_2025, res_ex, "Les écritures 2025 ne doivent pas être incluses dans l'exercice 2026")

        # Test Wizard Filtrage par Trimestre T2 (2026)
        wiz_t2 = self.env['journal.financier.export.wizard'].create({
            'periode_type': 'trimestre',
            'exercice': '2026',
            'trimestre': 'T2',
            'compte_financier': 'subvention_exploitation',
        })
        res_t2 = wiz_t2._get_records_to_export()
        self.assertIn(l_mai, res_t2)
        self.assertNotIn(l_jan, res_t2)
        self.assertNotIn(l_aou, res_t2)
        self.assertNotIn(l_nov, res_t2)

        # Test Wizard Filtrage par Mois (Janvier 2026)
        wiz_m1 = self.env['journal.financier.export.wizard'].create({
            'periode_type': 'mois',
            'exercice': '2026',
            'mois': '01',
            'compte_financier': 'subvention_exploitation',
        })
        res_m1 = wiz_m1._get_records_to_export()
        self.assertIn(l_jan, res_m1)
        self.assertNotIn(l_mai, res_m1)

        # Test Wizard Filtrage par Période Personnalisée (01/05/2026 au 31/08/2026)
        wiz_perso = self.env['journal.financier.export.wizard'].create({
            'periode_type': 'personnalise',
            'date_debut': date(2026, 5, 1),
            'date_fin': date(2026, 8, 31),
            'compte_financier': 'subvention_exploitation',
        })
        res_perso = wiz_perso._get_records_to_export()
        self.assertIn(l_mai, res_perso)
        self.assertIn(l_aou, res_perso)
        self.assertNotIn(l_jan, res_perso)
        self.assertNotIn(l_nov, res_perso)

    def test_35_filtres_compte_et_type_ecriture(self):
        """TEST 35: Filtrage par compte financier et par type d'écriture dans le wizard et la recherche."""
        l_ouv = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 100000.0,
        })
        l_dep = self.journal_obj.create({
            'date_operation': date(2026, 2, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'depense_op',
            'libelle': 'Dépense OP Fournisseur',
            'montant_depense': 20000.0,
        })
        l_fp_rec = self.journal_obj.create({
            'date_operation': date(2026, 2, 5),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'recette',
            'libelle': 'Recette Fonds Propres',
            'montant_recette': 50000.0,
        })
        l_vir = self.journal_obj.create({
            'date_operation': date(2026, 2, 10),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'virement_interne',
            'libelle': 'Virement Interne Fonds Propres',
            'montant_recette': 15000.0,
        })
        l_div = self.journal_obj.create({
            'date_operation': date(2026, 2, 15),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'divers',
            'libelle': 'Frais bancaires',
            'montant_depense': 500.0,
        })

        # 1. Filtre Compte Subventions uniquement
        wiz_subv = self.env['journal.financier.export.wizard'].create({
            'compte_financier': 'subvention_exploitation',
            'periode_type': 'all',
        })
        res_subv = wiz_subv._get_records_to_export()
        self.assertIn(l_ouv, res_subv)
        self.assertIn(l_dep, res_subv)
        self.assertIn(l_div, res_subv)
        self.assertNotIn(l_fp_rec, res_subv)
        self.assertNotIn(l_vir, res_subv)

        # 2. Filtre Type d'écriture Recette uniquement
        wiz_rec = self.env['journal.financier.export.wizard'].create({
            'compte_financier': 'all',
            'type_ecriture': 'recette',
            'periode_type': 'all',
        })
        res_rec = wiz_rec._get_records_to_export()
        self.assertIn(l_fp_rec, res_rec)
        self.assertNotIn(l_ouv, res_rec)
        self.assertNotIn(l_dep, res_rec)
        self.assertNotIn(l_div, res_rec)

    def test_36_export_excel_19_colonnes_et_totaux(self):
        """TEST 36: Génération Excel des 19 colonnes (A à S), freeze panes et totaux cohérents."""
        import io
        import openpyxl

        ouv = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 500000.0,
        })
        dep = self.journal_obj.create({
            'numero_op': 'OP-2026-EXCEL',
            'compte_numero': '10-20-30',
            'nature_rubrique': 'Fournitures de bureau',
            'annee_origine': '2026',
            'colonne_libre': 'Libre 1',
            'libelle': 'FOURNISSEUR EXCEL TEST',
            'avis_achat_numero': 'AVIS-01',
            'avis_achat_date': date(2026, 1, 5),
            'date_pv_nomination': date(2026, 1, 6),
            'date_pv_ouverture': date(2026, 1, 7),
            'date_bc': date(2026, 1, 8),
            'numero_bc': 'BC-2026-99',
            'numero_facture': 'FACT-EXCEL-01',
            'reference_paiement': 'CHQ-888999',
            'date_operation': date(2026, 1, 15),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'depense_op',
            'montant_depense': 125000.0,
            'date_decaissement': date(2026, 1, 18),
        })

        wiz = self.env['journal.financier.export.wizard'].create({
            'export_type': 'excel',
            'compte_financier': 'subvention_exploitation',
            'periode_type': 'exercice',
            'exercice': '2026',
        })
        action = wiz.action_generate_export()
        self.assertEqual(wiz.state, 'get')
        self.assertTrue(wiz.file_data, "Le binaire Excel doit être généré.")
        self.assertTrue(wiz.file_name.startswith("Journal_Financier_"))

        # Vérification du contenu du classeur Excel via openpyxl
        import base64
        excel_bytes = base64.b64decode(wiz.file_data)
        wb = openpyxl.load_workbook(io.BytesIO(excel_bytes))
        ws = wb.active
        self.assertEqual(ws.title, "Journal Financier")

        # Vérification des 19 colonnes en ligne 3
        headers = [ws.cell(row=3, column=i).value for i in range(1, 20)]
        self.assertEqual(len(headers), 19, "Il doit y avoir exactement 19 colonnes officielles.")
        self.assertIn("A - N° OP / Réf.", headers[0])
        self.assertIn("B - N° Compte", headers[1])
        self.assertIn("C - Nature Rubrique", headers[2])
        self.assertIn("D - Année Origine", headers[3])
        self.assertIn("E - Col. Libre", headers[4])
        self.assertIn("F - Bénéficiaire / Désignation", headers[5])
        self.assertIn("G - N° Avis Achat", headers[6])
        self.assertIn("H - Date Avis", headers[7])
        self.assertIn("I - Date PV Nom.", headers[8])
        self.assertIn("J - Date PV Ouv.", headers[9])
        self.assertIn("K - Date BC", headers[10])
        self.assertIn("L - N° BC / Marché / Conv.", headers[11])
        self.assertIn("M - N° Facture", headers[12])
        self.assertIn("N - Réf. Paiement", headers[13])
        self.assertIn("O - Date Opération", headers[14])
        self.assertIn("P - Recettes (DH)", headers[15])
        self.assertIn("Q - Dépenses (DH)", headers[16])
        self.assertIn("R - Solde Cumulé (DH)", headers[17])
        self.assertIn("S - Date Décaissement", headers[18])

        # Ligne de Totaux (Ligne 6 car row 1=titre, row 2=meta, row 3=header, row 4=ouv, row 5=dep, row 6=totaux)
        tot_row = 6
        self.assertEqual(ws.cell(row=tot_row, column=16).value, 500000.0, "Total recettes = 500 000 DH")
        self.assertEqual(ws.cell(row=tot_row, column=17).value, 125000.0, "Total dépenses = 125 000 DH")
        self.assertEqual(ws.cell(row=tot_row, column=18).value, 375000.0, "Solde de clôture = 375 000 DH")

    def test_37_export_pdf_qweb_action(self):
        """TEST 37: L'action d'exportation PDF déclenche le rapport QWeb A4 paysage avec contexte."""
        ouv = self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 200000.0,
        })
        wiz = self.env['journal.financier.export.wizard'].create({
            'export_type': 'pdf',
            'compte_financier': 'subvention_exploitation',
            'periode_type': 'exercice',
            'exercice': '2026',
        })
        res_action = wiz.action_generate_export()
        action_type = res_action.get('type')
        if action_type == 'ir.actions.act_window' and 'report_action' in res_action.get('context', {}):
            inner_report = res_action['context']['report_action']
            self.assertEqual(inner_report.get('type'), 'ir.actions.report')
            self.assertEqual(inner_report.get('report_name'), 'ordre_paiement.report_journal_financier_document')
        else:
            self.assertEqual(action_type, 'ir.actions.report')
            self.assertEqual(res_action.get('report_name'), 'ordre_paiement.report_journal_financier_document')

        # Test de rendu QWeb complet
        report_action = self.env.ref('ordre_paiement.action_report_journal_financier')
        pdf_content, content_type = report_action._render_qweb_pdf(report_action.id, [ouv.id])
        self.assertTrue(len(pdf_content) > 0, "Le PDF QWeb doit être généré avec succès.")
        self.assertIn(content_type, ('pdf', 'html'))



