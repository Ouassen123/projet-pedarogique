# -*- coding: utf-8 -*-

from datetime import date
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


class TestSituationTresorerie(TransactionCase):
    """
    US-TRE-001 & US-TRE-002 : Situation de Trésorerie 2 Comptes & Arrêtés Périodiques (EPIC-18)
    Tests unitaires exhaustifs pour les calculs automatiques et arrêtés mensuels/annuels.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.journal_obj = cls.env['journal.financier.ligne']
        cls.situation_obj = cls.env['situation.tresorerie']
        cls.op_obj = cls.env['ordre.paiement']
        cls.partner_obj = cls.env['res.partner']
        cls.nature_obj = cls.env['nature.depense']
        cls.rubrique_obj = cls.env['budget.rubrique']

        cls.fournisseur = cls.partner_obj.create({
            'name': 'FOURNISSEUR TRESORERIE TEST',
            'supplier_rank': 1,
        })
        cls.nature = cls.nature_obj.create({
            'name': 'Nature Trésorerie Test',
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

    def test_01_creation_situation_tresorerie_base(self):
        """TEST 1: Création d'un enregistrement situation.tresorerie avec calcul automatique."""
        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'personnalise',
            'date_arrete': date(2026, 12, 31),
        })
        self.assertTrue(sit.id, "La situation de trésorerie doit être créée avec succès.")
        self.assertIn("Situation de Trésorerie", sit.name)
        self.assertEqual(sit.exercice, '2026')
        self.assertEqual(sit.date_arrete, date(2026, 12, 31))
        self.assertEqual(sit.state, 'draft')

    def test_02_calcul_disponible_initial_deux_comptes(self):
        """TEST 2: Calcul du disponible initial N-1 pour Subventions et Fonds Propres."""
        # 1. Ouverture Subventions 2026 : 2 338 069.11 DH
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025 - Subventions',
            'montant_recette': 2338069.11,
        })
        # 2. Ouverture Fonds Propres 2026 : 15 292 646.92 DH
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025 - FP',
            'montant_recette': 15292646.92,
        })

        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'personnalise',
            'date_arrete': date(2026, 1, 31),
        })

        self.assertAlmostEqual(sit.subvention_disponible_initial, 2338069.11, places=2)
        self.assertAlmostEqual(sit.fonds_propres_disponible_initial, 15292646.92, places=2)
        self.assertAlmostEqual(sit.total_disponible_initial_global, 17630716.03, places=2)

    def test_03_calcul_recettes_et_depenses_periodiques(self):
        """TEST 3: Calcul cumulé des recettes et dépenses de la période sur chaque compte."""
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025 - Subv',
            'montant_recette': 1000000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025 - FP',
            'montant_recette': 5000000.0,
        })

        # Recette Subventions : 300 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 3, 10),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Subvention tranche 1',
            'montant_recette': 300000.0,
        })

        # Dépense Subventions : 150 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 3, 15),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'depense_op',
            'libelle': 'Paiement OP Fournisseur',
            'montant_depense': 150000.0,
        })

        # Recette Fonds Propres : 400 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 4, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'recette',
            'libelle': 'Recette Formation Continue',
            'montant_recette': 400000.0,
        })

        # Dépense Fonds Propres : 50 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 4, 20),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'divers',
            'libelle': 'Dépense logistique FP',
            'montant_depense': 50000.0,
        })

        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '04',
        })

        self.assertEqual(sit.date_arrete, date(2026, 4, 30))
        self.assertEqual(sit.subvention_disponible_initial, 1000000.0)
        self.assertEqual(sit.subvention_total_recettes, 300000.0)
        self.assertEqual(sit.subvention_total_depenses, 150000.0)
        self.assertEqual(sit.subvention_solde_final, 1150000.0)

        self.assertEqual(sit.fonds_propres_disponible_initial, 5000000.0)
        self.assertEqual(sit.fonds_propres_total_recettes, 400000.0)
        self.assertEqual(sit.fonds_propres_total_depenses, 50000.0)
        self.assertEqual(sit.fonds_propres_solde_final, 5350000.0)

        self.assertEqual(sit.total_disponible_initial_global, 6000000.0)
        self.assertEqual(sit.total_recettes_globales, 700000.0)
        self.assertEqual(sit.total_depenses_globales, 200000.0)
        self.assertEqual(sit.solde_global, 6500000.0)

    def test_04_arretes_mensuels_et_bissextiles(self):
        """TEST 4 (US-TRE-002): Validation des dates d'arrêté mensuel (Janvier, Février bissextile/normal, Mars, Décembre)."""
        # 1. Arrêté Janvier 2026 -> 31/01/2026
        sit_jan = self.situation_obj.new({'type_arrete': 'mensuel', 'exercice': '2026', 'mois': '01'})
        sit_jan._onchange_periode_params()
        self.assertEqual(sit_jan.date_arrete, date(2026, 1, 31))

        # 2. Arrêté Février 2025 (année normale non-bissextile) -> 28/02/2025
        sit_feb_norm = self.situation_obj.new({'type_arrete': 'mensuel', 'exercice': '2025', 'mois': '02'})
        sit_feb_norm._onchange_periode_params()
        self.assertEqual(sit_feb_norm.date_arrete, date(2025, 2, 28))

        # 3. Arrêté Février 2028 (année bissextile) -> 29/02/2028
        sit_feb_leap = self.situation_obj.new({'type_arrete': 'mensuel', 'exercice': '2028', 'mois': '02'})
        sit_feb_leap._onchange_periode_params()
        self.assertEqual(sit_feb_leap.date_arrete, date(2028, 2, 29))

        # 4. Arrêté Mars 2026 -> 31/03/2026
        sit_mar = self.situation_obj.new({'type_arrete': 'mensuel', 'exercice': '2026', 'mois': '03'})
        sit_mar._onchange_periode_params()
        self.assertEqual(sit_mar.date_arrete, date(2026, 3, 31))

        # 5. Arrêté Décembre 2026 -> 31/12/2026
        sit_dec = self.situation_obj.new({'type_arrete': 'mensuel', 'exercice': '2026', 'mois': '12'})
        sit_dec._onchange_periode_params()
        self.assertEqual(sit_dec.date_arrete, date(2026, 12, 31))

    def test_05_arrete_annuel_et_personnalise(self):
        """TEST 5 (US-TRE-002): Arrêté annuel (31/12) et arrêté à date personnalisée."""
        # Arrêté Annuel 2026
        sit_annuel = self.situation_obj.new({'type_arrete': 'annuel', 'exercice': '2026'})
        sit_annuel._onchange_periode_params()
        self.assertEqual(sit_annuel.date_arrete, date(2026, 12, 31))
        self.assertIn("Annuelle 2026", sit_annuel.name)

        # Arrêté Personnalisé au 15/04/2026
        sit_perso = self.situation_obj.new({'type_arrete': 'personnalise', 'exercice': '2026', 'date_arrete': date(2026, 4, 15)})
        sit_perso._onchange_periode_params()
        self.assertEqual(sit_perso.date_arrete, date(2026, 4, 15))
        self.assertIn("15/04/2026", sit_perso.name)

    def test_06_effet_coupure_cutoff_temporel(self):
        """TEST 6 (US-TRE-002): Prise en compte stricte de la date d'arrêté (cutoff)."""
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 100000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 2, 15),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'depense_op',
            'libelle': 'Dépense Février',
            'montant_depense': 20000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 5, 15),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'depense_op',
            'libelle': 'Dépense Mai',
            'montant_depense': 30000.0,
        })

        # Arrêté Mensuel Mars 2026 (31/03/2026) -> ignore mai
        sit_mars = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '03',
        })
        self.assertEqual(sit_mars.date_arrete, date(2026, 3, 31))
        self.assertEqual(sit_mars.subvention_total_depenses, 20000.0)
        self.assertEqual(sit_mars.subvention_solde_final, 80000.0)

        # Arrêté Mensuel Juin 2026 (30/06/2026) -> intègre mai
        sit_juin = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '06',
        })
        self.assertEqual(sit_juin.date_arrete, date(2026, 6, 30))
        self.assertEqual(sit_juin.subvention_total_depenses, 50000.0)
        self.assertEqual(sit_juin.subvention_solde_final, 50000.0)

    def test_07_workflow_confirmation_et_protection(self):
        """TEST 7 (US-TRE-002): Confirmation de l'arrêté, passage d'état et protection contre modifications."""
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 200000.0,
        })

        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '01',
        })
        self.assertEqual(sit.state, 'draft')
        self.assertEqual(sit.subvention_solde_final, 200000.0)

        # Confirmation
        sit.action_confirm()
        self.assertEqual(sit.state, 'confirmed')

        # Tentative de modification de la période alors que confirmé -> rejet
        with self.assertRaises(ValidationError):
            sit.write({'mois': '02'})

        # Remise en brouillon autorisée
        sit.action_draft()
        self.assertEqual(sit.state, 'draft')
        sit.write({'mois': '02'})
        self.assertEqual(sit.mois, '02')
        self.assertEqual(sit.date_arrete, date(2026, 2, 28))

    def test_08_coherence_parfaite_journal_financier(self):
        """TEST 8 (US-TRE-002): Cohérence continue : Solde final = Solde initial + Recettes - Dépenses."""
        # Ouverture : 1 000 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025',
            'montant_recette': 1000000.0,
        })
        # Recette : 250 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 2, 10),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette OR',
            'montant_recette': 250000.0,
        })
        # Dépense OP : 180 000 DH
        op = self.op_obj.create({
            'numero_op': 'OP/2026/COH_TEST',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_chiffre': 180000.0,
            'date_paiement': date(2026, 2, 20),
        })
        op.action_mark_paid()

        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '02',
        })

        self.assertEqual(sit.subvention_disponible_initial, 1000000.0)
        self.assertEqual(sit.subvention_total_recettes, 250000.0)
        self.assertEqual(sit.subvention_total_depenses, 180000.0)
        self.assertEqual(sit.subvention_solde_final, 1070000.0)  # 1M + 250k - 180k

    # =========================================================================
    # TESTS US-TRE-003 : VIREMENTS INTERNES & NEUTRALISATION (EPIC-18)
    # =========================================================================

    def test_09_virement_subvention_vers_fonds_propres_neutralisation(self):
        """TEST 9 (US-TRE-003): Virement Subventions -> FP avec impact sur chaque compte et neutralisation globale."""
        # 1. Ouverture
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025 Subv',
            'montant_recette': 1000000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'ouverture',
            'libelle': 'Disponible au 31/12/2025 FP',
            'montant_recette': 500000.0,
        })

        # 2. Virement interne : 200 000 DH de Subventions vers Fonds Propres
        # Sortie Subventions (Dépense)
        self.journal_obj.create({
            'numero_op': '01/T',
            'date_operation': date(2026, 2, 10),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'virement_interne',
            'libelle': 'Transfert vers Fonds Propres',
            'montant_depense': 200000.0,
        })
        # Entrée Fonds Propres (Recette)
        self.journal_obj.create({
            'numero_op': '01/T',
            'date_operation': date(2026, 2, 10),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'virement_interne',
            'libelle': 'Transfert depuis Subventions',
            'montant_recette': 200000.0,
        })

        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '02',
        })

        # Bloc Subventions : Solde diminué de 200k
        self.assertEqual(sit.subvention_disponible_initial, 1000000.0)
        self.assertEqual(sit.subvention_total_recettes, 0.0)
        self.assertEqual(sit.subvention_total_depenses, 200000.0)
        self.assertEqual(sit.subvention_solde_final, 800000.0)

        # Bloc Fonds Propres : Solde augmenté de 200k
        self.assertEqual(sit.fonds_propres_disponible_initial, 500000.0)
        self.assertEqual(sit.fonds_propres_total_recettes, 200000.0)
        self.assertEqual(sit.fonds_propres_total_depenses, 0.0)
        self.assertEqual(sit.fonds_propres_solde_final, 700000.0)

        # Bloc Synthèse Globale : NEUTRALISATION PARFAITE
        # Aucune fausse recette externe, aucune fausse dépense externe
        self.assertEqual(sit.total_disponible_initial_global, 1500000.0)
        self.assertEqual(sit.total_recettes_globales, 0.0)
        self.assertEqual(sit.total_depenses_globales, 0.0)
        self.assertEqual(sit.solde_global, 1500000.0)

    def test_10_virement_fonds_propres_vers_subvention(self):
        """TEST 10 (US-TRE-003): Virement inverse Fonds Propres -> Subventions (50k DH)."""
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture Subv',
            'montant_recette': 200000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture FP',
            'montant_recette': 100000.0,
        })

        # Transfert 50k FP vers Subv
        self.journal_obj.create({
            'numero_op': '02/T',
            'date_operation': date(2026, 3, 5),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'virement_interne',
            'libelle': 'Alimentation compte Subvention',
            'montant_depense': 50000.0,
        })
        self.journal_obj.create({
            'numero_op': '02/T',
            'date_operation': date(2026, 3, 5),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'virement_interne',
            'libelle': 'Réception virement FP',
            'montant_recette': 50000.0,
        })

        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '03',
        })

        self.assertEqual(sit.subvention_solde_final, 250000.0)
        self.assertEqual(sit.fonds_propres_solde_final, 50000.0)
        self.assertEqual(sit.total_recettes_globales, 0.0)
        self.assertEqual(sit.total_depenses_globales, 0.0)
        self.assertEqual(sit.solde_global, 300000.0)

    def test_11_cohabitation_flux_externes_et_virements_internes(self):
        """TEST 11 (US-TRE-003): Cohabitation Recettes externes + Dépenses OP + Virements internes."""
        # 1. Ouvertures
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture Subv',
            'montant_recette': 500000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture FP',
            'montant_recette': 300000.0,
        })

        # 2. Recette externe Subv : +100 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 2, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette Ministère',
            'montant_recette': 100000.0,
        })
        # 3. Recette externe FP : +60 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 2, 5),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'recette',
            'libelle': 'Recette Prestations FP',
            'montant_recette': 60000.0,
        })
        # 4. Dépense externe Subv : -40 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 2, 10),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'depense_op',
            'libelle': 'Paiement Fournisseur',
            'montant_depense': 40000.0,
        })
        # 5. Dépense externe FP : -20 000 DH
        self.journal_obj.create({
            'date_operation': date(2026, 2, 12),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'divers',
            'libelle': 'Frais généraux FP',
            'montant_depense': 20000.0,
        })
        # 6. Virement interne : Subv -> FP : 70 000 DH
        self.journal_obj.create({
            'numero_op': '03/T',
            'date_operation': date(2026, 2, 15),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'virement_interne',
            'libelle': 'Virement vers FP',
            'montant_depense': 70000.0,
        })
        self.journal_obj.create({
            'numero_op': '03/T',
            'date_operation': date(2026, 2, 15),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'virement_interne',
            'libelle': 'Virement reçu de Subv',
            'montant_recette': 70000.0,
        })

        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '02',
        })

        # Subventions : Init 500k + Recette 100k - Dépenses (40k OP + 70k Vir = 110k) = 490k
        self.assertEqual(sit.subvention_disponible_initial, 500000.0)
        self.assertEqual(sit.subvention_total_recettes, 100000.0)
        self.assertEqual(sit.subvention_total_depenses, 110000.0)
        self.assertEqual(sit.subvention_solde_final, 490000.0)

        # Fonds Propres : Init 300k + Recettes (60k Ext + 70k Vir = 130k) - Dépenses 20k = 410k
        self.assertEqual(sit.fonds_propres_disponible_initial, 300000.0)
        self.assertEqual(sit.fonds_propres_total_recettes, 130000.0)
        self.assertEqual(sit.fonds_propres_total_depenses, 20000.0)
        self.assertEqual(sit.fonds_propres_solde_final, 410000.0)

        # Synthèse Globale Consolidée :
        # - Recettes Globales = 100k + 60k = 160k (Virement de 70k exclu)
        # - Dépenses Globales = 40k + 20k = 60k (Virement de 70k exclu)
        # - Solde Global = 490k + 410k = 900k = (Init 800k + Rec 160k - Dep 60k)
        self.assertEqual(sit.total_disponible_initial_global, 800000.0)
        self.assertEqual(sit.total_recettes_globales, 160000.0)
        self.assertEqual(sit.total_depenses_globales, 60000.0)
        self.assertEqual(sit.solde_global, 900000.0)

    def test_12_cutoff_temporel_sur_virements_internes(self):
        """TEST 12 (US-TRE-003): Cutoff temporel sur virements (virement d'avril exclu de l'arrêté de mars)."""
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture Subv',
            'montant_recette': 100000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture FP',
            'montant_recette': 100000.0,
        })

        # Virement en Avril
        self.journal_obj.create({
            'numero_op': '04/T',
            'date_operation': date(2026, 4, 10),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'virement_interne',
            'libelle': 'Virement vers FP',
            'montant_depense': 30000.0,
        })
        self.journal_obj.create({
            'numero_op': '04/T',
            'date_operation': date(2026, 4, 10),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'virement_interne',
            'libelle': 'Virement reçu de Subv',
            'montant_recette': 30000.0,
        })

        # Arrêté au 31/03/2026 -> virement non inclus
        sit_mars = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '03',
        })
        self.assertEqual(sit_mars.subvention_total_depenses, 0.0)
        self.assertEqual(sit_mars.subvention_solde_final, 100000.0)
        self.assertEqual(sit_mars.fonds_propres_total_recettes, 0.0)
        self.assertEqual(sit_mars.fonds_propres_solde_final, 100000.0)
        self.assertEqual(sit_mars.solde_global, 200000.0)

        # Arrêté Annuel au 31/12/2026 -> virement inclus
        sit_annuel = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'annuel',
        })
        self.assertEqual(sit_annuel.subvention_total_depenses, 30000.0)
        self.assertEqual(sit_annuel.subvention_solde_final, 70000.0)
        self.assertEqual(sit_annuel.fonds_propres_total_recettes, 30000.0)
        self.assertEqual(sit_annuel.fonds_propres_solde_final, 130000.0)
        self.assertEqual(sit_annuel.total_recettes_globales, 0.0)
        self.assertEqual(sit_annuel.total_depenses_globales, 0.0)
        self.assertEqual(sit_annuel.solde_global, 200000.0)

    # =========================================================================
    # TESTS US-TRE-005 : ÉDITION OFFICIELLE & ZONES DE SIGNATURES (EPIC-18)
    # =========================================================================

    def test_13_generation_rapport_pdf_qweb(self):
        """TEST 13 (US-TRE-005): Génération du flux binaire PDF du rapport de situation de trésorerie."""
        # Initialisation d'une situation
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture Subv',
            'montant_recette': 800000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture FP',
            'montant_recette': 400000.0,
        })

        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '01',
        })
        sit.action_confirm()

        report_action = self.env.ref('ordre_paiement.action_report_situation_tresorerie')
        self.assertTrue(report_action, "L'action de rapport doit exister.")
        self.assertEqual(report_action.model, 'situation.tresorerie')
        self.assertEqual(report_action.report_name, 'ordre_paiement.report_situation_tresorerie_document')

        # Test rendu QWeb HTML
        html_content, _ = report_action._render_qweb_html(report_action, [sit.id])
        self.assertTrue(len(html_content) > 0, "Le rendu QWeb HTML ne doit pas être vide.")

        # Test rendu QWeb PDF binaire
        pdf_content, content_type = report_action._render_qweb_pdf(report_action, [sit.id])
        self.assertTrue(len(pdf_content) > 0, "Le flux PDF binaire ne doit pas être vide.")
        self.assertIn(content_type, ('pdf', 'html'))

    def test_14_contenu_rapport_3_blocs_et_donnees(self):
        """TEST 14 (US-TRE-005): Vérification de la présence des 3 blocs et des montants dans le rapport."""
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture Subv',
            'montant_recette': 500000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 1, 1),
            'compte_financier': 'fonds_propres',
            'type_ecriture': 'ouverture',
            'libelle': 'Ouverture FP',
            'montant_recette': 200000.0,
        })
        self.journal_obj.create({
            'date_operation': date(2026, 2, 10),
            'compte_financier': 'subvention_exploitation',
            'type_ecriture': 'recette',
            'libelle': 'Recette Subv Fev',
            'montant_recette': 150000.0,
        })

        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '02',
        })

        report_action = self.env.ref('ordre_paiement.action_report_situation_tresorerie')
        html_content, _ = report_action._render_qweb_html(report_action.id, [sit.id])
        html_str = html_content.decode('utf-8') if isinstance(html_content, bytes) else str(html_content)

        # Vérification des 3 blocs
        self.assertIn("Subventions d'exploitation", html_str)
        self.assertIn("Compte Fonds Propres", html_str)
        self.assertIn("Synthèse Globale Consolidée", html_str)

        # Vérification des métadonnées
        self.assertIn("2026", html_str)
        self.assertIn("28/02/2026", html_str)
        self.assertIn("Arrêté Mensuel", html_str)

    def test_15_presence_zones_de_signature_officielles(self):
        """TEST 15 (US-TRE-005): Présence impérative des 2 cadres officiels : Fondé de Pouvoirs et Sous-Ordonnateur."""
        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'annuel',
        })

        report_action = self.env.ref('ordre_paiement.action_report_situation_tresorerie')
        html_content, _ = report_action._render_qweb_html(report_action.id, [sit.id])
        html_str = html_content.decode('utf-8') if isinstance(html_content, bytes) else str(html_content)

        # Vérification des 2 signataires légaux
        self.assertIn("Le Fondé de Pouvoirs", html_str, "Le cadre du Fondé de Pouvoirs doit être présent.")
        self.assertIn("Le Sous-Ordonnateur", html_str, "Le cadre du Sous-Ordonnateur doit être présent.")
        self.assertIn("Cachet et Signature", html_str)

    def test_16_workflow_validation_et_verrouillage_integral(self):
        """TEST 16 (US-TRE-005): Workflow complet draft -> confirmed (verrouillé) -> draft (déverrouillé)."""
        sit = self.situation_obj.create({
            'exercice': '2026',
            'type_arrete': 'mensuel',
            'mois': '03',
        })
        self.assertEqual(sit.state, 'draft')

        # Modification autorisée en brouillon
        sit.write({'mois': '04'})
        self.assertEqual(sit.date_arrete, date(2026, 4, 30))

        # Confirmation
        sit.action_confirm()
        self.assertEqual(sit.state, 'confirmed')

        # Modification bloquée
        with self.assertRaises(ValidationError):
            sit.write({'mois': '05'})

        # Réouverture autorisée
        sit.action_draft()
        self.assertEqual(sit.state, 'draft')
        sit.write({'mois': '05'})
        self.assertEqual(sit.date_arrete, date(2026, 5, 31))


