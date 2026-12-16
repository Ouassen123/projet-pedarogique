# -*- coding: utf-8 -*-

from odoo.tests import common, tagged
from odoo.exceptions import ValidationError


@tagged('post_install', '-at_install')
class TestMarcheEngagement(common.TransactionCase):
    """Tests unitaires pour la gestion des marchés publics d'engagement (EPIC-15 / US-MAR-001)"""

    def setUp(self):
        super(TestMarcheEngagement, self).setUp()
        self.marche_model = self.env['marche.engagement']
        self.budget_rubrique_model = self.env['budget.rubrique']
        self.nature_depense_model = self.env['nature.depense']
        self.partner_model = self.env['res.partner']

        # Création des référentiels de test
        self.budget_rubrique = self.budget_rubrique_model.create({
            'annee_budgetaire': '2026',
            'article_code': '60',
            'paragraphe_code': '20',
            'rubrique_code': '01',
            'budget_abreviation': 'MDD',
            'chapitre_numero': 'CHP-JARD',
            'intitule_rubrique': 'Entretien et Aménagement des Espaces Verts',
            'code_cgnc': '613110',
        })

        self.nature_depense = self.nature_depense_model.create({
            'name': 'Prestation Jardinage et Espaces Verts',
            'categorie': 'services_conventions',
            'retenue_source': False,
        })

        self.beneficiaire = self.partner_model.create({
            'name': 'Société Marocaine de Jardinage et Services SARL',
            'is_company': True,
        })

    def test_01_creation_valide(self):
        """Test de création valide d'un marché avec les 10 champs sources"""
        marche = self.marche_model.create({
            'numero_marche': '04/2026/FSJEST',
            'date_marche': '2026-01-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'rap': 50000.0,
            'montant_annuel': 300000.0,
            'montant_mensuel': 40000.0,
        })

        self.assertTrue(marche, "Le marché doit être créé avec succès")
        self.assertEqual(marche.numero_marche, '04/2026/FSJEST')
        self.assertEqual(str(marche.date_marche), '2026-01-10')
        self.assertEqual(marche.exercice_origine, '2026')
        self.assertEqual(marche.budget_rubrique_id.id, self.budget_rubrique.id)
        self.assertEqual(marche.nature_depense_id.id, self.nature_depense.id)
        self.assertEqual(marche.beneficiaire_id.id, self.beneficiaire.id)
        self.assertEqual(marche.rap, 50000.0)
        self.assertEqual(marche.montant_annuel, 300000.0)
        self.assertEqual(marche.montant_mensuel, 40000.0)
        self.assertTrue(marche.active)

    def test_02_champs_obligatoires(self):
        """Test que les champs obligatoires bloquent la création si omis"""
        # Manque exercice_origine
        with self.assertRaises(Exception):
            self.marche_model.create({
                'numero_marche': '05/2026/FSJEST',
                'date_marche': '2026-01-15',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant_annuel': 200000.0,
                'montant_mensuel': 20000.0,
            })

        # Manque budget_rubrique_id
        with self.assertRaises(Exception):
            self.marche_model.create({
                'numero_marche': '06/2026/FSJEST',
                'date_marche': '2026-01-15',
                'exercice_origine': '2026',
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant_annuel': 200000.0,
                'montant_mensuel': 20000.0,
            })

        # Manque beneficiaire_id
        with self.assertRaises(Exception):
            self.marche_model.create({
                'numero_marche': '07/2026/FSJEST',
                'date_marche': '2026-01-15',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'montant_annuel': 200000.0,
                'montant_mensuel': 20000.0,
            })

    def test_03_montant_annuel_positif(self):
        """Test de la contrainte montant_annuel strictement positif"""
        with self.assertRaises(ValidationError) as ctx:
            self.marche_model.create({
                'numero_marche': '08/2026/FSJEST',
                'date_marche': '2026-02-01',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant_annuel': 0.0,
                'montant_mensuel': 15000.0,
            })
        self.assertIn("montant annuel", str(ctx.exception).lower())

        with self.assertRaises(ValidationError):
            self.marche_model.create({
                'numero_marche': '09/2026/FSJEST',
                'date_marche': '2026-02-01',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant_annuel': -50000.0,
                'montant_mensuel': 15000.0,
            })

    def test_04_montant_mensuel_positif(self):
        """Test de la contrainte montant_mensuel strictement positif"""
        with self.assertRaises(ValidationError) as ctx:
            self.marche_model.create({
                'numero_marche': '10/2026/FSJEST',
                'date_marche': '2026-02-05',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant_annuel': 100000.0,
                'montant_mensuel': 0.0,
            })
        self.assertIn("montant mensuel", str(ctx.exception).lower())

        with self.assertRaises(ValidationError):
            self.marche_model.create({
                'numero_marche': '11/2026/FSJEST',
                'date_marche': '2026-02-05',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant_annuel': 100000.0,
                'montant_mensuel': -10000.0,
            })

    def test_05_independance_montants_annuel_et_mensuel(self):
        """Test de l'indépendance des montants annuel et mensuel (ex: 300 000 DH et 40 000 DH)"""
        marche = self.marche_model.create({
            'numero_marche': '12/2026/FSJEST',
            'date_marche': '2026-03-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 300000.0,
            'montant_mensuel': 40000.0,
        })
        self.assertEqual(marche.montant_annuel, 300000.0)
        self.assertEqual(marche.montant_mensuel, 40000.0)

    def test_06_conservation_rap(self):
        """Test de conservation exacte du champ RAP saisi sans calcul inventé"""
        marche = self.marche_model.create({
            'numero_marche': '13/2026/FSJEST',
            'date_marche': '2026-03-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'rap': 75432.50,
            'montant_annuel': 150000.0,
            'montant_mensuel': 12500.0,
        })
        self.assertEqual(marche.rap, 75432.50)

    def test_07_heritage_donnees_budget(self):
        """Test de déduction automatique des données de nomenclature depuis budget.rubrique"""
        marche = self.marche_model.create({
            'numero_marche': '14/2026/FSJEST',
            'date_marche': '2026-03-15',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 180000.0,
            'montant_mensuel': 15000.0,
        })
        self.assertEqual(marche.intitule_rubrique, 'Entretien et Aménagement des Espaces Verts')
        self.assertEqual(marche.code_cgnc, '613110')
        self.assertEqual(marche.chapitre, 'CHP-JARD')

    def test_08_date_marche_sans_default(self):
        """Test que date_marche est obligatoire et ne se pré-remplit pas automatiquement sans saisie"""
        with self.assertRaises(Exception):
            self.marche_model.create({
                'numero_marche': '15/2026/FSJEST',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant_annuel': 120000.0,
                'montant_mensuel': 10000.0,
            })

    def test_09_normalisation_espaces_numero_marche(self):
        """Test du nettoyage automatique des espaces (strip) sur numero_marche"""
        marche = self.marche_model.create({
            'numero_marche': '   16/2026/FSJEST   ',
            'date_marche': '2026-04-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 150000.0,
            'montant_mensuel': 12500.0,
        })
        self.assertEqual(marche.numero_marche, '16/2026/FSJEST')

        marche.write({'numero_marche': '  16-BIS/2026/FSJEST  '})
        self.assertEqual(marche.numero_marche, '16-BIS/2026/FSJEST')

    def test_10_unicite_numero_marche_date_marche(self):
        """Test de la contrainte d'unicité sur le couple (numero_marche, date_marche)"""
        self.marche_model.create({
            'numero_marche': '17/2026/FSJEST',
            'date_marche': '2026-04-15',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 240000.0,
            'montant_mensuel': 20000.0,
        })

        # Même numéro ET même date -> doit lever une ValidationError
        with self.assertRaises(ValidationError) as ctx:
            self.marche_model.create({
                'numero_marche': '17/2026/FSJEST',
                'date_marche': '2026-04-15',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant_annuel': 100000.0,
                'montant_mensuel': 8000.0,
            })
        self.assertIn("existe déjà", str(ctx.exception))

        # Même numéro mais date différente -> autorisé
        marche_autre_date = self.marche_model.create({
            'numero_marche': '17/2026/FSJEST',
            'date_marche': '2026-05-15',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 100000.0,
            'montant_mensuel': 8000.0,
        })
        self.assertTrue(marche_autre_date)

    def test_11_non_regression_marche_autonome(self):
        """Test que le marché existe de façon autonome sans nécessiter d'Ordre de Paiement"""
        marche = self.marche_model.create({
            'numero_marche': '18/2026/FSJEST',
            'date_marche': '2026-05-20',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 360000.0,
            'montant_mensuel': 30000.0,
        })
        self.assertTrue(marche.id > 0)
        self.assertEqual(marche.name_get()[0][1] if hasattr(marche, 'name_get') else marche.display_name, '18/2026/FSJEST')
