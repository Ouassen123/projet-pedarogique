# -*- coding: utf-8 -*-

from odoo.tests import common, tagged
from odoo.exceptions import ValidationError


@tagged('post_install', '-at_install')
class TestConventionEngagement(common.TransactionCase):
    """Tests unitaires pour la gestion des conventions d'engagement (EPIC-14 / US-CNV-001, US-CNV-002 & US-CNV-003)"""

    def setUp(self):
        super(TestConventionEngagement, self).setUp()
        self.convention_model = self.env['convention.engagement']
        self.budget_rubrique_model = self.env['budget.rubrique']
        self.nature_depense_model = self.env['nature.depense']
        self.partner_model = self.env['res.partner']
        self.ordre_paiement_model = self.env['ordre.paiement']

        # Création des référentiels de test
        self.budget_rubrique = self.budget_rubrique_model.create({
            'annee_budgetaire': '2026',
            'article_code': '20',
            'paragraphe_code': '10',
            'rubrique_code': '05',
            'budget_abreviation': 'MDD',
            'chapitre_numero': 'CHP-ELEC',
            'intitule_rubrique': 'Consommation Électricité et Eau',
            'code_cgnc': '612510',
        })

        self.budget_rubrique_2 = self.budget_rubrique_model.create({
            'annee_budgetaire': '2026',
            'article_code': '30',
            'paragraphe_code': '15',
            'rubrique_code': '02',
            'budget_abreviation': 'MDD',
            'chapitre_numero': 'CHP-EAU',
            'intitule_rubrique': 'Distribution Eau Potable',
            'code_cgnc': '612520',
        })

        self.nature_depense = self.nature_depense_model.create({
            'name': 'Électricité MT/BT Test Convention',
            'categorie': 'services_conventions',
            'retenue_source': False,
        })

        self.beneficiaire = self.partner_model.create({
            'name': 'Office National de l Électricité et de l Eau Potable (ONEE)',
            'is_company': True,
        })

        self.beneficiaire_2 = self.partner_model.create({
            'name': 'Société Nationale des Transports et Logistique (SNTL)',
            'is_company': True,
        })

    # =========================
    # Tests US-CNV-001 (Fiche Convention)
    # =========================

    def test_01_creation_valide(self):
        """Test de création valide d'une convention avec les 9 champs sources"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-ONEE-2026-001',
            'date_convention': '2026-01-15',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'rap': 250000.0,
            'montant': 180000.0,
        })

        self.assertTrue(convention, "La convention doit être créée avec succès")
        self.assertEqual(convention.numero_convention, 'CNV-ONEE-2026-001')
        self.assertEqual(str(convention.date_convention), '2026-01-15')
        self.assertEqual(convention.exercice_origine, '2026')
        self.assertEqual(convention.budget_rubrique_id.id, self.budget_rubrique.id)
        self.assertEqual(convention.nature_depense_id.id, self.nature_depense.id)
        self.assertEqual(convention.beneficiaire_id.id, self.beneficiaire.id)
        self.assertEqual(convention.rap, 250000.0)
        self.assertEqual(convention.montant, 180000.0)
        self.assertTrue(convention.active)

    def test_02_champs_obligatoires(self):
        """Test que les champs obligatoires bloquent la création si omis"""
        with self.assertRaises(Exception):
            self.convention_model.create({
                'numero_convention': 'CNV-TEST-002',
                'date_convention': '2026-01-20',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': 10000.0,
            })

        with self.assertRaises(Exception):
            self.convention_model.create({
                'numero_convention': 'CNV-TEST-003',
                'date_convention': '2026-01-20',
                'exercice_origine': '2026',
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': 10000.0,
            })

    def test_03_conservation_rap(self):
        """Test que la valeur du RAP saisie est préservée sans altération ni calcul"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-RAP-001',
            'date_convention': '2026-02-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'rap': 456789.12,
            'montant': 50000.0,
        })

        self.assertEqual(convention.rap, 456789.12, "Le RAP doit être conservé exactement à la valeur saisie")

    def test_04_deduction_intitule_rubrique(self):
        """Test de déduction automatique de l'intitulé de rubrique"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-DED-001',
            'date_convention': '2026-02-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 75000.0,
        })

        self.assertEqual(convention.intitule_rubrique, 'Consommation Électricité et Eau')

    def test_05_deduction_code_cgnc(self):
        """Test de déduction automatique du code CGNC"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-DED-002',
            'date_convention': '2026-02-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 75000.0,
        })

        self.assertEqual(convention.code_cgnc, '612510')

    def test_06_deduction_chapitre(self):
        """Test de déduction automatique du chapitre"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-DED-003',
            'date_convention': '2026-02-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 75000.0,
        })

        self.assertEqual(convention.chapitre, 'CHP-ELEC')

    def test_07_unicite_numero_convention_date_convention(self):
        """Test de l'unicité stricte du couple (N° Convention, Date Convention)"""
        self.convention_model.create({
            'numero_convention': 'CNV-UNIQ-001',
            'date_convention': '2026-03-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 20000.0,
        })

        with self.assertRaises(ValidationError):
            self.convention_model.create({
                'numero_convention': '  CNV-UNIQ-001  ',
                'date_convention': '2026-03-01',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': 30000.0,
            })

        cnv_autre_date = self.convention_model.create({
            'numero_convention': 'CNV-UNIQ-001',
            'date_convention': '2026-03-02',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 30000.0,
        })
        self.assertTrue(cnv_autre_date)

    def test_08_montant_positif(self):
        """Test que le montant doit être strictement supérieur à zéro"""
        with self.assertRaises(ValidationError):
            self.convention_model.create({
                'numero_convention': 'CNV-MONTANT-001',
                'date_convention': '2026-03-15',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': 0.0,
            })

        with self.assertRaises(ValidationError):
            self.convention_model.create({
                'numero_convention': 'CNV-MONTANT-002',
                'date_convention': '2026-03-15',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': -1500.0,
            })

    def test_09_date_convention_sans_default(self):
        """Test que la date_convention n'a pas de default et doit être fournie"""
        with self.assertRaises(Exception):
            self.convention_model.create({
                'numero_convention': 'CNV-DATE-001',
                'exercice_origine': '2026',
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'beneficiaire_id': self.beneficiaire.id,
                'montant': 10000.0,
            })

    def test_10_normalisation_espaces_numero_convention(self):
        """Test du nettoyage des espaces avant/arrière sur le N° Convention"""
        convention = self.convention_model.create({
            'numero_convention': '   CNV-SPACES-001   ',
            'date_convention': '2026-04-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 5000.0,
        })

        self.assertEqual(convention.numero_convention, 'CNV-SPACES-001')

    # =========================
    # Tests US-CNV-002 (Suivi Financier)
    # =========================

    def test_11_suivi_financier_sans_op(self):
        """Test 11: Convention 100 000 DH sans OP -> consommé = 0, solde = 100 000"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-EXEC-001',
            'date_convention': '2026-05-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        self.assertEqual(convention.montant_consomme, 0.0)
        self.assertEqual(convention.solde_restant, 100000.0)

    def test_12_suivi_financier_avec_op_valides(self):
        """Test 12: Convention 100 000 DH avec OP 1 = 30 000 (approved_1) et OP 2 = 30 000 (approved_2) -> consommé = 60 000, solde = 40 000"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-EXEC-002',
            'date_convention': '2026-05-05',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        self.ordre_paiement_model.create({
            'numero_op': 'OP-CNV-001',
            'convention_id': convention.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'approved_1',
        })

        self.ordre_paiement_model.create({
            'numero_op': 'OP-CNV-002',
            'convention_id': convention.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'approved_2',
        })

        convention.invalidate_recordset(['montant_consomme', 'solde_restant'])
        self.assertEqual(convention.montant_consomme, 60000.0)
        self.assertEqual(convention.solde_restant, 40000.0)

    def test_13_suivi_financier_exclusion_draft(self):
        """Test 13: Convention 100 000 DH avec OP draft = 15 000 -> consommé = 0, solde = 100 000"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-EXEC-003',
            'date_convention': '2026-05-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        self.ordre_paiement_model.create({
            'numero_op': 'OP-CNV-003',
            'convention_id': convention.id,
            'montant_chiffre': 15000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        convention.invalidate_recordset(['montant_consomme', 'solde_restant'])
        self.assertEqual(convention.montant_consomme, 0.0)
        self.assertEqual(convention.solde_restant, 100000.0)

    def test_14_suivi_financier_exclusion_cancel(self):
        """Test 14: Convention 100 000 DH avec OP cancel = 20 000 -> consommé = 0, solde = 100 000"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-EXEC-004',
            'date_convention': '2026-05-15',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        self.ordre_paiement_model.create({
            'numero_op': 'OP-CNV-004',
            'convention_id': convention.id,
            'montant_chiffre': 20000.0,
            'type_compte': 'exploitation',
            'state': 'cancel',
        })

        convention.invalidate_recordset(['montant_consomme', 'solde_restant'])
        self.assertEqual(convention.montant_consomme, 0.0)
        self.assertEqual(convention.solde_restant, 100000.0)

    def test_15_suivi_financier_exclusion_submitted(self):
        """Test 15: Convention 100 000 DH avec OP submitted = 25 000 -> exclu de montant_consomme"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-EXEC-005',
            'date_convention': '2026-05-20',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        self.ordre_paiement_model.create({
            'numero_op': 'OP-CNV-005',
            'convention_id': convention.id,
            'montant_chiffre': 25000.0,
            'type_compte': 'exploitation',
            'state': 'submitted',
        })

        convention.invalidate_recordset(['montant_consomme', 'solde_restant'])
        self.assertEqual(convention.montant_consomme, 0.0)
        self.assertEqual(convention.solde_restant, 100000.0)

    def test_16_suivi_financier_transition_etat_op(self):
        """Test 16: Convention 100 000 DH, OP draft = 15 000 puis passage à approved_1 -> consommé = 15 000, solde = 85 000"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-EXEC-006',
            'date_convention': '2026-05-25',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-CNV-006',
            'convention_id': convention.id,
            'montant_chiffre': 15000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        convention.invalidate_recordset(['montant_consomme', 'solde_restant'])
        self.assertEqual(convention.montant_consomme, 0.0)
        self.assertEqual(convention.solde_restant, 100000.0)

        op.write({'state': 'approved_1'})

        convention.invalidate_recordset(['montant_consomme', 'solde_restant'])
        self.assertEqual(convention.montant_consomme, 15000.0)
        self.assertEqual(convention.solde_restant, 85000.0)

    # =========================
    # Tests US-CNV-003 (Rattachement & Contrôle Plafond)
    # =========================

    def test_17_op_sans_convention_nominal(self):
        """TEST 1: Créer un OP sans convention -> comportement existant 100% inchangé"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-SANS-CNV-01',
            'beneficiaire_id': self.beneficiaire.id,
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '20',
            'paragraphe_code': '10',
            'rubrique_code': '05',
            'montant_chiffre': 5000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        self.assertTrue(op)
        self.assertFalse(op.convention_id)
        self.assertEqual(op.montant_chiffre, 5000.0)

    def test_18_heritage_automatique_convention(self):
        """TEST 2: Sélection d'une convention -> héritage automatique complet"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-HERIT-001',
            'date_convention': '2026-06-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'rap': 80000.0,
            'montant': 100000.0,
        })

        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-HERIT-001',
            'convention_id': convention.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 12000.0,
        })

        # Vérification des héritages automatiques
        self.assertEqual(op.beneficiaire_id.id, self.beneficiaire.id)
        self.assertEqual(op.budget_rubrique_id.id, self.budget_rubrique.id)
        self.assertEqual(op.article_code, '20')
        self.assertEqual(op.paragraphe_code, '10')
        self.assertEqual(op.rubrique_code, '05')
        self.assertEqual(op.budget_abreviation, 'MDD')
        self.assertEqual(op.chapitre, 'CHP-ELEC')
        self.assertEqual(op.intitule_rubrique, 'Consommation Électricité et Eau')
        self.assertEqual(op.code_cgnc_principal, '612510')
        self.assertEqual(op.nature_depense_id.id, self.nature_depense.id)
        self.assertEqual(op.categorie_depense, 'services_conventions')
        self.assertEqual(op.exercice_origine, '2026')
        self.assertEqual(op.exercice_budgetaire, '2026')
        self.assertEqual(op.rap, 80000.0)
        self.assertEqual(op.reference_engagement, 'CNV-HERIT-001')
        self.assertEqual(op.montant_chiffre, 12000.0, "Le montant_chiffre ne doit pas être écrasé par le montant convention")

    def test_19_cumul_multi_op_sous_plafond(self):
        """TEST 3, 4, 5: Convention 100 000 DH avec OP 1 (30k) + OP 2 (40k) + OP 3 (30k) -> cumul = 100 000 accepté"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-PLAF-001',
            'date_convention': '2026-06-05',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        op1 = self.ordre_paiement_model.create({
            'numero_op': 'OP-PLAF-001',
            'convention_id': convention.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })
        self.assertTrue(op1)

        op2 = self.ordre_paiement_model.create({
            'numero_op': 'OP-PLAF-002',
            'convention_id': convention.id,
            'montant_chiffre': 40000.0,
            'type_compte': 'exploitation',
            'state': 'submitted',
        })
        self.assertTrue(op2)

        op3 = self.ordre_paiement_model.create({
            'numero_op': 'OP-PLAF-003',
            'convention_id': convention.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'approved_1',
        })
        self.assertTrue(op3)

    def test_20_rejet_depassement_plafond(self):
        """TEST 6: Cumul 100 000 DH atteint, nouvel OP 1 000 DH -> ValidationError"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-PLAF-002',
            'date_convention': '2026-06-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        self.ordre_paiement_model.create({
            'numero_op': 'OP-FULL-001',
            'convention_id': convention.id,
            'montant_chiffre': 60000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        self.ordre_paiement_model.create({
            'numero_op': 'OP-FULL-002',
            'convention_id': convention.id,
            'montant_chiffre': 40000.0,
            'type_compte': 'exploitation',
            'state': 'submitted',
        })

        # Tentative dépassement de 1 000 DH
        with self.assertRaises(ValidationError) as ctx:
            self.ordre_paiement_model.create({
                'numero_op': 'OP-EXCEED-001',
                'convention_id': convention.id,
                'montant_chiffre': 1000.0,
                'type_compte': 'exploitation',
                'state': 'draft',
            })
        self.assertIn("dépasse le plafond de la convention", str(ctx.exception))

    def test_21_deux_op_draft_pris_en_compte_dans_plafond(self):
        """TEST 7: Deux OP draft sont bien pris en compte dans le contrôle du plafond (Option B)"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-DRAFT-001',
            'date_convention': '2026-06-15',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 50000.0,
        })

        # 1er OP draft 30 000 DH
        self.ordre_paiement_model.create({
            'numero_op': 'OP-DRAFT-01',
            'convention_id': convention.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        # 2e OP draft 30 000 DH -> dépasse 50 000 DH
        with self.assertRaises(ValidationError):
            self.ordre_paiement_model.create({
                'numero_op': 'OP-DRAFT-02',
                'convention_id': convention.id,
                'montant_chiffre': 30000.0,
                'type_compte': 'exploitation',
                'state': 'draft',
            })

    def test_22_op_submitted_pris_en_compte_dans_plafond(self):
        """TEST 8: OP submitted est bien pris en compte dans le contrôle du plafond"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-SUB-001',
            'date_convention': '2026-06-20',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 40000.0,
        })

        self.ordre_paiement_model.create({
            'numero_op': 'OP-SUBMIT-01',
            'convention_id': convention.id,
            'montant_chiffre': 25000.0,
            'type_compte': 'exploitation',
            'state': 'submitted',
        })

        with self.assertRaises(ValidationError):
            self.ordre_paiement_model.create({
                'numero_op': 'OP-SUBMIT-02',
                'convention_id': convention.id,
                'montant_chiffre': 20000.0,
                'type_compte': 'exploitation',
                'state': 'draft',
            })

    def test_23_op_cancel_exclu_du_plafond_et_libere_montant(self):
        """TEST 9: OP cancel est exclu du plafond et libère le montant disponible"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-CANC-001',
            'date_convention': '2026-06-25',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 50000.0,
        })

        op1 = self.ordre_paiement_model.create({
            'numero_op': 'OP-TO-CANCEL-01',
            'convention_id': convention.id,
            'montant_chiffre': 40000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        # Tentative 20 000 DH -> dépasse 50k
        with self.assertRaises(ValidationError):
            self.ordre_paiement_model.create({
                'numero_op': 'OP-BLOCKED-01',
                'convention_id': convention.id,
                'montant_chiffre': 20000.0,
                'type_compte': 'exploitation',
                'state': 'draft',
            })

        # Annulation du 1er OP
        op1.write({'state': 'cancel'})

        # Maintenant, l'OP de 20 000 DH doit passer avec succès
        op2 = self.ordre_paiement_model.create({
            'numero_op': 'OP-BLOCKED-01',
            'convention_id': convention.id,
            'montant_chiffre': 20000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })
        self.assertTrue(op2)

    def test_24_modification_montant_op_controle_plafond(self):
        """TEST 10: Modification du montant d'un OP existant -> contrôle du plafond actif"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-MODIF-001',
            'date_convention': '2026-07-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 60000.0,
        })

        op1 = self.ordre_paiement_model.create({
            'numero_op': 'OP-MODIF-01',
            'convention_id': convention.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        op2 = self.ordre_paiement_model.create({
            'numero_op': 'OP-MODIF-02',
            'convention_id': convention.id,
            'montant_chiffre': 20000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        # Augmentation de op1 de 30k à 50k (total 50k + 20k = 70k > 60k) -> doit échouer
        with self.assertRaises(ValidationError):
            op1.write({'montant_chiffre': 50000.0})

        # Augmentation modérée de op1 à 35k (total 35k + 20k = 55k <= 60k) -> doit réussir
        op1.write({'montant_chiffre': 35000.0})
        self.assertEqual(op1.montant_chiffre, 35000.0)

    def test_25_changement_convention_op(self):
        """TEST 11: Changement de convention -> vérifie le disponible sur la nouvelle convention"""
        cnv1 = self.convention_model.create({
            'numero_convention': 'CNV-SWAP-001',
            'date_convention': '2026-07-05',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 50000.0,
        })

        cnv2 = self.convention_model.create({
            'numero_convention': 'CNV-SWAP-002',
            'date_convention': '2026-07-05',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 20000.0,
        })

        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-SWAP-01',
            'convention_id': cnv1.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        # Tentative déplacement vers cnv2 (plafond 20k < 30k) -> doit échouer
        with self.assertRaises(ValidationError):
            op.write({'convention_id': cnv2.id})

    def test_26_protection_donnees_structurantes_beneficiaire_et_rubrique(self):
        """TEST Protection: Rejet si l'utilisateur force un bénéficiaire ou une rubrique différente de la convention"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-PROT-001',
            'date_convention': '2026-07-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 50000.0,
        })

        # Tentative bénéficiaire différent
        with self.assertRaises(ValidationError) as ctx:
            self.ordre_paiement_model.create({
                'numero_op': 'OP-PROT-01',
                'convention_id': convention.id,
                'beneficiaire_id': self.beneficiaire_2.id,
                'type_compte': 'exploitation',
                'montant_chiffre': 10000.0,
                'state': 'draft',
            })
        self.assertIn("Le bénéficiaire de l'Ordre de Paiement doit correspondre", str(ctx.exception))

        # Tentative rubrique différente
        with self.assertRaises(ValidationError) as ctx:
            self.ordre_paiement_model.create({
                'numero_op': 'OP-PROT-02',
                'convention_id': convention.id,
                'budget_rubrique_id': self.budget_rubrique_2.id,
                'type_compte': 'exploitation',
                'montant_chiffre': 10000.0,
                'state': 'draft',
            })
        self.assertIn("La rubrique budgétaire de l'Ordre de Paiement doit correspondre", str(ctx.exception))

    def test_27_coexistence_independante_suivi_us_cnv_002_et_plafond_us_cnv_003(self):
        """TEST 13: US-CNV-002 calcule approved_1 + approved_2 + paid indépendamment du plafond de US-CNV-003"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-COEX-001',
            'date_convention': '2026-07-15',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        # OP draft 20k (inclus dans cumul plafond US-CNV-003, mais exclu de consommé US-CNV-002)
        self.ordre_paiement_model.create({
            'numero_op': 'OP-COEX-01',
            'convention_id': convention.id,
            'montant_chiffre': 20000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        # OP submitted 25k (inclus dans cumul plafond US-CNV-003, mais exclu de consommé US-CNV-002)
        self.ordre_paiement_model.create({
            'numero_op': 'OP-COEX-02',
            'convention_id': convention.id,
            'montant_chiffre': 25000.0,
            'type_compte': 'exploitation',
            'state': 'submitted',
        })

        # OP approved_1 35k (inclus dans cumul plafond US-CNV-003 ET dans consommé US-CNV-002)
        self.ordre_paiement_model.create({
            'numero_op': 'OP-COEX-03',
            'convention_id': convention.id,
            'montant_chiffre': 35000.0,
            'type_compte': 'exploitation',
            'state': 'approved_1',
        })

        convention.invalidate_recordset(['montant_consomme', 'solde_restant'])
        # Consommé constaté US-CNV-002 = 35 000 DH (uniquement approved_1)
        self.assertEqual(convention.montant_consomme, 35000.0)
        self.assertEqual(convention.solde_restant, 65000.0)

        # Mais le cumul engagé total pour le plafond est 20k + 25k + 35k = 80k.
        # Un nouvel OP de 25k porterait le total à 105k > 100k et doit donc être rejeté :
        with self.assertRaises(ValidationError):
            self.ordre_paiement_model.create({
                'numero_op': 'OP-COEX-04',
                'convention_id': convention.id,
                'montant_chiffre': 25000.0,
                'type_compte': 'exploitation',
                'state': 'draft',
            })
