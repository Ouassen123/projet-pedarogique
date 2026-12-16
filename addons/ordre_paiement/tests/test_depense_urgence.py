# -*- coding: utf-8 -*-

from odoo.tests import common, tagged
from odoo.exceptions import ValidationError


@tagged('post_install', '-at_install')
class TestDepenseUrgence(common.TransactionCase):
    """Tests pour la gestion des dépenses urgentes (US-URG-001 & US-URG-002)"""

    def setUp(self):
        super(TestDepenseUrgence, self).setUp()
        self.depense_urgence_model = self.env['depense.urgence']
        self.budget_rubrique_model = self.env['budget.rubrique']
        self.nature_depense_model = self.env['nature.depense']
        self.partner_model = self.env['res.partner']

        # Créer les référentiels requis pour les tests
        self.budget_rubrique = self.budget_rubrique_model.create({
            'annee_budgetaire': '2026',
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'chapitre_numero': 'CHP-01',
            'intitule_rubrique': 'Achat de fournitures urgentes',
            'code_cgnc': '612200',
        })

        self.nature_depense = self.nature_depense_model.search([], limit=1)
        if not self.nature_depense:
            self.nature_depense = self.nature_depense_model.create({
                'name': 'Fournitures de bureau urgentes',
                'categorie': 'fournitures',
                'retenue_source': False,
            })

        self.beneficiaire = self.partner_model.create({
            'name': 'Fournisseur Express SARL',
            'is_company': True,
        })

    def test_01_creation_depense_urgence_valide(self):
        """Test de création valide d'une dépense urgente avec les 10 champs"""
        depense = self.depense_urgence_model.create({
            'numero_bc': 'bc-urg-2026-001',
            'date_bc': '2026-02-15',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'rap': 50000.0,
            'montant': 12500.0,
        })

        self.assertTrue(depense, "La dépense urgente doit être créée avec succès")
        self.assertEqual(depense.numero_bc, 'BC-URG-2026-001', "Le N° BC doit être automatiquement mis en majuscules")
        self.assertEqual(depense.mode_engagement, 'Certificat administratif', "Le mode d'engagement par défaut doit être 'Certificat administratif'")
        self.assertEqual(depense.intitule_rubrique, 'Achat de fournitures urgentes', "L'intitulé doit être déduit de la rubrique")
        self.assertEqual(depense.code_cgnc, '612200', "Le code CGNC doit être déduit de la rubrique")
        self.assertEqual(depense.chapitre, 'CHP-01', "Le chapitre doit être déduit de la rubrique")
        self.assertEqual(depense.rap, 50000.0, "Le montant RAP doit être conservé exactement")
        self.assertEqual(depense.montant, 12500.0, "Le montant doit être fidèlement enregistré")
        self.assertEqual(depense.state, 'draft', "L'état initial doit être 'draft'")

    def test_02_valeurs_par_defaut(self):
        """Test des valeurs par défaut et de l'obligation de date_bc"""
        # Vérifier que date_bc est obligatoire
        with self.assertRaises(Exception):
            self.depense_urgence_model.create({
                'numero_bc': 'BC-TEST-002',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': 5000.0,
                # date_bc intentionnellement omise
            })

    def test_03_deduction_automatique_rubrique(self):
        """Test de la déduction automatique des attributs de la rubrique budgétaire"""
        depense = self.depense_urgence_model.create({
            'numero_bc': 'BC-DED-001',
            'date_bc': '2026-03-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 3000.0,
        })

        self.assertEqual(depense.intitule_rubrique, self.budget_rubrique.intitule_rubrique)
        self.assertEqual(depense.code_cgnc, self.budget_rubrique.code_cgnc)
        self.assertEqual(depense.chapitre, self.budget_rubrique.chapitre_numero)

    def test_04_conservation_valeur_rap(self):
        """Test que le champ RAP conserve fidèlement la valeur sans calcul automatique"""
        depense = self.depense_urgence_model.create({
            'numero_bc': 'BC-RAP-001',
            'date_bc': '2026-03-05',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'rap': 78945.60,
            'montant': 1500.0,
        })

        self.assertEqual(depense.rap, 78945.60, "Le RAP doit être préservé sans altération")

    def test_05_unicite_couple_numero_bc_date_bc(self):
        """Test de la contrainte d'unicité sur le couple (N° BC, Date BC)"""
        self.depense_urgence_model.create({
            'numero_bc': 'BC-UNIQ-001',
            'date_bc': '2026-04-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 4000.0,
        })

        # Tentative avec le même numéro et la même date -> doit échouer
        with self.assertRaises(ValidationError):
            self.depense_urgence_model.create({
                'numero_bc': ' bc-uniq-001 ',  # même numéro avec casse/espaces différents
                'date_bc': '2026-04-10',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': 6000.0,
            })

        # Même numéro mais date différente -> autorisé
        depense_date_diff = self.depense_urgence_model.create({
            'numero_bc': 'BC-UNIQ-001',
            'date_bc': '2026-04-11',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 6000.0,
        })
        self.assertTrue(depense_date_diff)

    def test_06_contrainte_montant_positif(self):
        """Test que le montant doit être strictement supérieur à zéro"""
        with self.assertRaises(ValidationError):
            self.depense_urgence_model.create({
                'numero_bc': 'BC-MONTANT-001',
                'date_bc': '2026-05-01',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': 0.0,
            })

        with self.assertRaises(ValidationError):
            self.depense_urgence_model.create({
                'numero_bc': 'BC-MONTANT-002',
                'date_bc': '2026-05-01',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': -250.0,
            })

    def test_07_workflow_etats(self):
        """Test des transitions d'état draft -> confirmed -> cancel -> draft"""
        depense = self.depense_urgence_model.create({
            'numero_bc': 'BC-STATE-001',
            'date_bc': '2026-06-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 8000.0,
        })

        self.assertEqual(depense.state, 'draft')
        depense.action_confirm()
        self.assertEqual(depense.state, 'confirmed')
        depense.action_cancel()
        self.assertEqual(depense.state, 'cancel')
        depense.action_draft()
        self.assertEqual(depense.state, 'draft')
