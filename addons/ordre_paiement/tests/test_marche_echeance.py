# -*- coding: utf-8 -*-

from odoo.tests import common, tagged
from odoo.exceptions import ValidationError, UserError


@tagged('post_install', '-at_install')
class TestMarcheEcheance(common.TransactionCase):
    """Tests unitaires pour le suivi pluriannuel et l'échéancier du marché (EPIC-15 / US-MAR-002)"""

    def setUp(self):
        super(TestMarcheEcheance, self).setUp()
        self.marche_model = self.env['marche.engagement']
        self.echeance_model = self.env['marche.echeance']
        self.budget_rubrique_model = self.env['budget.rubrique']
        self.nature_depense_model = self.env['nature.depense']
        self.partner_model = self.env['res.partner']

        # Données de référence
        self.budget_rubrique = self.budget_rubrique_model.create({
            'annee_budgetaire': '2026',
            'article_code': '60',
            'paragraphe_code': '20',
            'rubrique_code': '02',
            'budget_abreviation': 'MDD',
            'chapitre_numero': 'CHP-NET',
            'intitule_rubrique': 'Prestations de Nettoyage et d Hygiène',
            'code_cgnc': '613120',
        })

        self.nature_depense = self.nature_depense_model.create({
            'name': 'Nettoyage des Locaux Administratifs',
            'categorie': 'services_conventions',
            'retenue_source': False,
        })

        self.beneficiaire = self.partner_model.create({
            'name': 'Société Marocaine de Propreté SARL',
            'is_company': True,
        })

    def _create_base_marche(self, **kwargs):
        vals = {
            'numero_marche': '01/2026/TEST',
            'date_marche': '2026-01-05',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 360000.0,
            'montant_mensuel': 30000.0,
        }
        vals.update(kwargs)
        return self.marche_model.create(vals)

    def test_01_creation_marche_avec_date_debut(self):
        """TEST 1: Création d'un marché avec date_debut et calcul initial"""
        marche = self._create_base_marche(
            numero_marche='M01/2026',
            date_debut='2026-01-01',
            duree_mois=12
        )
        self.assertEqual(str(marche.date_debut), '2026-01-01')
        self.assertEqual(marche.duree_mois, 12)
        self.assertEqual(str(marche.date_fin), '2026-12-31')

    def test_02_duree_libre_12_mois(self):
        """TEST 2: Durée de 12 mois -> date_fin exacte"""
        marche = self._create_base_marche(
            numero_marche='M02/2026',
            date_debut='2026-03-01',
            duree_mois=12
        )
        self.assertEqual(str(marche.date_fin), '2027-02-28')

    def test_03_duree_libre_24_mois(self):
        """TEST 3: Durée de 24 mois -> date_fin exacte sur 2 ans"""
        marche = self._create_base_marche(
            numero_marche='M03/2026',
            date_debut='2026-01-01',
            duree_mois=24
        )
        self.assertEqual(str(marche.date_fin), '2027-12-31')

    def test_04_duree_36_mois(self):
        """TEST 4: Durée de 36 mois (3 ans) -> date_fin exacte"""
        marche = self._create_base_marche(
            numero_marche='M04/2026',
            date_debut='2026-01-01',
            duree_mois=36
        )
        self.assertEqual(str(marche.date_fin), '2028-12-31')

    def test_05_generation_exacte_n_echeances(self):
        """TEST 5: Génération exacte de N échéances (ex: 36 mois -> 36 lignes)"""
        marche = self._create_base_marche(
            numero_marche='M05/2026',
            date_debut='2026-01-01',
            duree_mois=36
        )
        marche.action_generer_echeancier()
        self.assertEqual(len(marche.echeance_ids), 36)
        self.assertEqual(marche.nombre_echeances, 36)

    def test_06_continuite_des_mois(self):
        """TEST 6: Continuité mensuelle exacte des échéances générées"""
        marche = self._create_base_marche(
            numero_marche='M06/2026',
            date_debut='2026-01-01',
            duree_mois=12
        )
        marche.action_generer_echeancier()
        expected_months = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12']
        actual_months = marche.echeance_ids.sorted(lambda e: e.sequence).mapped('mois')
        self.assertEqual(actual_months, expected_months)

    def test_07_changement_annee(self):
        """TEST 7: Marché démarrant en octobre sur 6 mois -> passage sur l'année suivante"""
        marche = self._create_base_marche(
            numero_marche='M07/2026',
            date_debut='2026-10-01',
            duree_mois=6
        )
        marche.action_generer_echeancier()
        self.assertEqual(len(marche.echeance_ids), 6)
        echeances = marche.echeance_ids.sorted(lambda e: e.sequence)
        # Échéances 1 à 3 en 2026
        self.assertEqual(echeances[0].exercice, '2026')
        self.assertEqual(echeances[0].mois, '10')
        self.assertEqual(echeances[2].exercice, '2026')
        self.assertEqual(echeances[2].mois, '12')
        # Échéances 4 à 6 en 2027
        self.assertEqual(echeances[3].exercice, '2027')
        self.assertEqual(echeances[3].mois, '01')
        self.assertEqual(echeances[5].exercice, '2027')
        self.assertEqual(echeances[5].mois, '03')

    def test_08_exercice_correctement_deduit(self):
        """TEST 8: Exercice budgétaire déduit de la date d'échéance"""
        marche = self._create_base_marche(
            numero_marche='M08/2026',
            date_debut='2026-06-15',
            duree_mois=1
        )
        marche.action_generer_echeancier()
        ech = marche.echeance_ids[0]
        self.assertEqual(ech.exercice, '2026')
        self.assertEqual(ech.mois, '06')

    def test_09_montant_prevu_initialise_avec_montant_mensuel(self):
        """TEST 9: Montant prévu initialisé avec montant_mensuel pour toutes les échéances"""
        marche = self._create_base_marche(
            numero_marche='M09/2026',
            date_debut='2026-01-01',
            duree_mois=12,
            montant_mensuel=25000.0
        )
        marche.action_generer_echeancier()
        for ech in marche.echeance_ids:
            self.assertEqual(ech.montant_prevu, 25000.0)

    def test_10_modification_manuelle_echeance(self):
        """TEST 10: Modification manuelle du montant_prevu d'une échéance particulière"""
        marche = self._create_base_marche(
            numero_marche='M10/2026',
            date_debut='2026-01-01',
            duree_mois=3,
            montant_mensuel=10000.0
        )
        marche.action_generer_echeancier()
        echeances = marche.echeance_ids.sorted(lambda e: e.sequence)
        # Modification du 2e mois à 15 000 DH
        echeances[1].write({'montant_prevu': 15000.0})
        self.assertEqual(echeances[0].montant_prevu, 10000.0)
        self.assertEqual(echeances[1].montant_prevu, 15000.0)
        self.assertEqual(echeances[2].montant_prevu, 10000.0)
        self.assertEqual(marche.total_prevu, 35000.0)

    def test_11_montant_paye_initialise_a_zero(self):
        """TEST 11: montant_paye initialisé à 0.0 pour toute nouvelle échéance"""
        marche = self._create_base_marche(
            numero_marche='M11/2026',
            date_debut='2026-01-01',
            duree_mois=4
        )
        marche.action_generer_echeancier()
        for ech in marche.echeance_ids:
            self.assertEqual(ech.montant_paye, 0.0)

    def test_12_calcul_solde_echeance(self):
        """TEST 12: Calcul automatique du solde (montant_prevu - montant_paye)"""
        marche = self._create_base_marche(
            numero_marche='M12/2026',
            date_debut='2026-01-01',
            duree_mois=2,
            montant_mensuel=20000.0
        )
        marche.action_generer_echeancier()
        ech = marche.echeance_ids[0]
        self.assertEqual(ech.solde, 20000.0)
        ech.write({'montant_paye': 5000.0})
        self.assertEqual(ech.solde, 15000.0)

    def test_13_etat_pending(self):
        """TEST 13: État 'pending' quand montant_paye <= 0"""
        marche = self._create_base_marche(
            numero_marche='M13/2026',
            date_debut='2026-01-01',
            duree_mois=1
        )
        marche.action_generer_echeancier()
        ech = marche.echeance_ids[0]
        self.assertEqual(ech.state, 'pending')

    def test_14_etat_partial(self):
        """TEST 14: État 'partial' quand 0 < montant_paye < montant_prevu"""
        marche = self._create_base_marche(
            numero_marche='M14/2026',
            date_debut='2026-01-01',
            duree_mois=1,
            montant_mensuel=20000.0
        )
        marche.action_generer_echeancier()
        ech = marche.echeance_ids[0]
        ech.write({'montant_paye': 10000.0})
        self.assertEqual(ech.state, 'partial')

    def test_15_etat_paid(self):
        """TEST 15: État 'paid' quand montant_paye >= montant_prevu"""
        marche = self._create_base_marche(
            numero_marche='M15/2026',
            date_debut='2026-01-01',
            duree_mois=1,
            montant_mensuel=20000.0
        )
        marche.action_generer_echeancier()
        ech = marche.echeance_ids[0]
        ech.write({'montant_paye': 20000.0})
        self.assertEqual(ech.state, 'paid')

        ech.write({'montant_paye': 25000.0})
        self.assertEqual(ech.state, 'paid')

    def test_16_synthese_du_marche(self):
        """TEST 16: Synthèse financière sur le marché (total_prevu, total_paye, total_solde)"""
        marche = self._create_base_marche(
            numero_marche='M16/2026',
            date_debut='2026-01-01',
            duree_mois=3,
            montant_mensuel=10000.0
        )
        marche.action_generer_echeancier()
        echeances = marche.echeance_ids.sorted(lambda e: e.sequence)
        echeances[0].write({'montant_paye': 10000.0}) # payé complet
        echeances[1].write({'montant_paye': 4000.0})  # partiel

        self.assertEqual(marche.nombre_echeances, 3)
        self.assertEqual(marche.total_prevu, 30000.0)
        self.assertEqual(marche.total_paye, 14000.0)
        self.assertEqual(marche.total_solde, 16000.0)

    def test_17_generation_impossible_sans_date_debut(self):
        """TEST 17: UserError si tentative de génération sans date_debut"""
        marche = self._create_base_marche(
            numero_marche='M17/2026',
            duree_mois=12
        )
        with self.assertRaises(UserError) as ctx:
            marche.action_generer_echeancier()
        self.assertIn("date de début", str(ctx.exception).lower())

    def test_18_generation_impossible_sans_duree_mois(self):
        """TEST 18: UserError si tentative de génération sans duree_mois"""
        marche = self._create_base_marche(
            numero_marche='M18/2026',
            date_debut='2026-01-01'
        )
        with self.assertRaises(UserError) as ctx:
            marche.action_generer_echeancier()
        self.assertIn("durée", str(ctx.exception).lower())

    def test_19_duree_mois_non_positive_rejetee(self):
        """TEST 19: ValidationError si duree_mois <= 0"""
        with self.assertRaises(ValidationError):
            self._create_base_marche(
                numero_marche='M19-A/2026',
                date_debut='2026-01-01',
                duree_mois=0
            )

        with self.assertRaises(ValidationError):
            self._create_base_marche(
                numero_marche='M19-B/2026',
                date_debut='2026-01-01',
                duree_mois=-6
            )

    def test_20_absence_doublons_seconde_generation(self):
        """TEST 20: Blocage UserError lors d'une 2e tentative de génération sans suppression préalable"""
        marche = self._create_base_marche(
            numero_marche='M20/2026',
            date_debut='2026-01-01',
            duree_mois=6
        )
        marche.action_generer_echeancier()
        self.assertEqual(len(marche.echeance_ids), 6)

        with self.assertRaises(UserError) as ctx:
            marche.action_generer_echeancier()
        self.assertIn("existe déjà", str(ctx.exception).lower())

    def test_21_suppression_marche_cascade_echeances(self):
        """TEST 21: Suppression du marché entraîne la suppression en cascade de ses échéances"""
        marche = self._create_base_marche(
            numero_marche='M21/2026',
            date_debut='2026-01-01',
            duree_mois=12
        )
        marche.action_generer_echeancier()
        echeance_ids = marche.echeance_ids.ids
        self.assertEqual(len(echeance_ids), 12)

        marche.unlink()
        remaining = self.echeance_model.search([('id', 'in', echeance_ids)])
        self.assertEqual(len(remaining), 0, "Les échéances doivent être supprimées en cascade")

    def test_22_non_regression_us_mar_001(self):
        """TEST 22: Non-régression pour un marché US-MAR-001 sans date_debut ni échéancier"""
        marche = self._create_base_marche(numero_marche='M22/2026')
        self.assertEqual(marche.nombre_echeances, 0)
        self.assertEqual(marche.total_prevu, 0.0)
        self.assertEqual(marche.total_paye, 0.0)
        self.assertEqual(marche.total_solde, 0.0)
        self.assertFalse(marche.date_fin)
