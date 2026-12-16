# -*- coding: utf-8 -*-

from odoo.tests import common, tagged
from odoo.exceptions import ValidationError


@tagged('post_install', '-at_install')
class TestMarcheOrdrePaiement(common.TransactionCase):
    """Tests unitaires pour le rattachement Marché <-> Ordres de Paiement (EPIC-15 / US-MAR-003)"""

    def setUp(self):
        super(TestMarcheOrdrePaiement, self).setUp()
        self.marche_model = self.env['marche.engagement']
        self.echeance_model = self.env['marche.echeance']
        self.ordre_paiement_model = self.env['ordre.paiement']
        self.budget_rubrique_model = self.env['budget.rubrique']
        self.nature_depense_model = self.env['nature.depense']
        self.partner_model = self.env['res.partner']
        self.convention_model = self.env['convention.engagement']
        self.avis_achat_model = self.env['avis.achat']
        self.depense_urgence_model = self.env['depense.urgence']

        # Données de référence
        self.budget_rubrique = self.budget_rubrique_model.create({
            'annee_budgetaire': '2026',
            'article_code': '60',
            'paragraphe_code': '20',
            'rubrique_code': '03',
            'budget_abreviation': 'MDD',
            'chapitre_numero': 'CHP-GAR',
            'intitule_rubrique': 'Prestations de Gardiennage et Sécurité',
            'code_cgnc': '613130',
        })

        self.budget_rubrique_2 = self.budget_rubrique_model.create({
            'annee_budgetaire': '2026',
            'article_code': '60',
            'paragraphe_code': '20',
            'rubrique_code': '04',
            'budget_abreviation': 'MDD',
            'chapitre_numero': 'CHP-DIV',
            'intitule_rubrique': 'Services Divers',
            'code_cgnc': '613140',
        })

        self.nature_depense = self.nature_depense_model.create({
            'name': 'Gardiennage des Locaux Universitaires',
            'categorie': 'services_conventions',
            'retenue_source': False,
        })

        self.beneficiaire = self.partner_model.create({
            'name': 'Société Marocaine de Gardiennage et Sécurité SARL',
            'is_company': True,
        })

        self.beneficiaire_2 = self.partner_model.create({
            'name': 'Autre Prestataire Sécurité SARL',
            'is_company': True,
        })

        # Création d'un marché avec échéancier de 12 mois
        self.marche = self.marche_model.create({
            'numero_marche': '08/2026/FSJEST',
            'date_marche': '2026-01-05',
            'exercice_origine': '2026',
            'date_debut': '2026-01-01',
            'duree_mois': 12,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'rap': 80000.0,
            'montant_annuel': 360000.0,
            'montant_mensuel': 30000.0,
        })
        self.marche.action_generer_echeancier()
        self.echeance_1 = self.marche.echeance_ids.filtered(lambda e: e.sequence == 1)
        self.echeance_2 = self.marche.echeance_ids.filtered(lambda e: e.sequence == 2)

    def test_01_creation_op_avec_marche(self):
        """TEST 1: Création d'un OP rattaché à un marché sans échéance"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-MAR-001',
            'marche_id': self.marche.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
        })
        self.assertEqual(op.marche_id.id, self.marche.id)
        self.assertEqual(op.beneficiaire_id.id, self.beneficiaire.id)
        self.assertEqual(op.reference_engagement, '08/2026/FSJEST')

    def test_02_creation_op_avec_marche_et_echeance(self):
        """TEST 2: Création d'un OP rattaché à une échéance spécifique"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-MAR-002',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
        })
        self.assertEqual(op.marche_id.id, self.marche.id, "Le marché parent doit être automatiquement positionné")
        self.assertEqual(op.marche_echeance_id.id, self.echeance_1.id)

    def test_03_coherence_marche_echeance(self):
        """TEST 3: Blocage si l'échéance sélectionnée n'appartient pas au marché sélectionné"""
        autre_marche = self.marche_model.create({
            'numero_marche': '09/2026/FSJEST',
            'date_marche': '2026-02-01',
            'exercice_origine': '2026',
            'date_debut': '2026-02-01',
            'duree_mois': 3,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 90000.0,
            'montant_mensuel': 30000.0,
        })
        autre_marche.action_generer_echeancier()
        autre_echeance = autre_marche.echeance_ids[0]

        with self.assertRaises(ValidationError) as ctx:
            self.ordre_paiement_model.create({
                'numero_op': 'OP-MAR-INCOHERENT',
                'marche_id': self.marche.id,
                'marche_echeance_id': autre_echeance.id,
                'type_compte': 'exploitation',
                'montant_chiffre': 30000.0,
            })
        self.assertIn("doit obligatoirement appartenir au marché", str(ctx.exception))

    def test_04_heritage_beneficiaire(self):
        """TEST 4: Héritage du bénéficiaire depuis le marché"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-MAR-BENEF',
            'marche_id': self.marche.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
        })
        self.assertEqual(op.beneficiaire_id.id, self.beneficiaire.id)

    def test_05_heritage_budget(self):
        """TEST 5: Héritage des données budgétaires complètes"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-MAR-BUDGET',
            'marche_id': self.marche.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
        })
        self.assertEqual(op.budget_rubrique_id.id, self.budget_rubrique.id)
        self.assertEqual(op.article_code, '60')
        self.assertEqual(op.paragraphe_code, '20')
        self.assertEqual(op.rubrique_code, '03')
        self.assertEqual(op.budget_abreviation, 'MDD')
        self.assertEqual(op.chapitre, 'CHP-GAR')
        self.assertEqual(op.intitule_rubrique, 'Prestations de Gardiennage et Sécurité')
        self.assertEqual(op.code_cgnc_principal, '613130')

    def test_06_heritage_nature(self):
        """TEST 6: Héritage de la nature de dépense et de sa catégorie"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-MAR-NATURE',
            'marche_id': self.marche.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
        })
        self.assertEqual(op.nature_depense_id.id, self.nature_depense.id)
        self.assertEqual(op.categorie_depense, 'services_conventions')

    def test_07_heritage_reference_marche(self):
        """TEST 7: Héritage de la référence d'engagement (N° Marché)"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-MAR-REF',
            'marche_id': self.marche.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
        })
        self.assertEqual(op.reference_engagement, '08/2026/FSJEST')

    def test_08_heritage_exercice_depuis_echeance(self):
        """TEST 8: Héritage de l'exercice budgétaire depuis l'échéance"""
        marche_cross = self.marche_model.create({
            'numero_marche': '10/2026/FSJEST',
            'date_marche': '2026-10-01',
            'exercice_origine': '2026',
            'date_debut': '2026-10-01',
            'duree_mois': 6,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 180000.0,
            'montant_mensuel': 30000.0,
        })
        marche_cross.action_generer_echeancier()
        # Échéance 4 -> Janvier 2027
        ech_2027 = marche_cross.echeance_ids.filtered(lambda e: e.sequence == 4)
        self.assertEqual(ech_2027.exercice, '2027')

        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-CROSS-2027',
            'marche_echeance_id': ech_2027.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
        })
        self.assertEqual(op.exercice_origine, '2027')
        self.assertEqual(op.exercice_budgetaire, '2027')

    def test_09_montant_op_modifiable(self):
        """TEST 9: Le montant de l'OP reste modifiable par l'utilisateur"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-MODIF-MONTANT',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 28500.0,
        })
        self.assertEqual(op.montant_chiffre, 28500.0)

    def test_10_draft_non_comptabilise_comme_paye(self):
        """TEST 10: OP draft ne doit pas augmenter montant_paye sur l'échéance"""
        self.ordre_paiement_model.create({
            'numero_op': 'OP-DRAFT-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
            'state': 'draft',
        })
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 0.0)
        self.assertEqual(self.echeance_1.solde, 30000.0)
        self.assertEqual(self.echeance_1.state, 'pending')

    def test_11_submitted_non_comptabilise_comme_paye(self):
        """TEST 11: OP submitted ne doit pas augmenter montant_paye sur l'échéance"""
        self.ordre_paiement_model.create({
            'numero_op': 'OP-SUB-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
            'state': 'submitted',
        })
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 0.0)
        self.assertEqual(self.echeance_1.solde, 30000.0)
        self.assertEqual(self.echeance_1.state, 'pending')

    def test_12_approved_1_comptabilise(self):
        """TEST 12: OP approved_1 augmente montant_paye sur l'échéance"""
        self.ordre_paiement_model.create({
            'numero_op': 'OP-APP1-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
            'state': 'approved_1',
        })
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 30000.0)
        self.assertEqual(self.echeance_1.solde, 0.0)
        self.assertEqual(self.echeance_1.state, 'paid')

    def test_13_approved_2_comptabilise(self):
        """TEST 13: OP approved_2 est comptabilisé dans montant_paye"""
        self.ordre_paiement_model.create({
            'numero_op': 'OP-APP2-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
            'state': 'approved_2',
        })
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 30000.0)
        self.assertEqual(self.echeance_1.solde, 0.0)
        self.assertEqual(self.echeance_1.state, 'paid')

    def test_14_paid_comptabilise(self):
        """TEST 14: OP paid est comptabilisé dans montant_paye"""
        self.ordre_paiement_model.create({
            'numero_op': 'OP-PAID-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
            'state': 'paid',
        })
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 30000.0)
        self.assertEqual(self.echeance_1.solde, 0.0)
        self.assertEqual(self.echeance_1.state, 'paid')

    def test_15_cancel_exclu(self):
        """TEST 15: OP cancel est exclu du montant_paye"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-CANC-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
            'state': 'approved_1',
        })
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 30000.0)

        op.write({'state': 'cancel'})
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 0.0)
        self.assertEqual(self.echeance_1.solde, 30000.0)
        self.assertEqual(self.echeance_1.state, 'pending')

    def test_16_recalcul_montant_paye(self):
        """TEST 16: Recalcul dynamique de montant_paye lors de la modification du montant de l'OP"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-RECALC-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
            'state': 'approved_1',
        })
        self.echeance_1.invalidate_recordset(['montant_paye'])
        self.assertEqual(self.echeance_1.montant_paye, 15000.0)

        op.write({'montant_chiffre': 22000.0})
        self.echeance_1.invalidate_recordset(['montant_paye'])
        self.assertEqual(self.echeance_1.montant_paye, 22000.0)

    def test_17_recalcul_solde(self):
        """TEST 17: Recalcul automatique du solde de l'échéance"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-SOLDE-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 18000.0,
            'state': 'approved_1',
        })
        self.echeance_1.invalidate_recordset(['solde'])
        self.assertEqual(self.echeance_1.solde, 12000.0)

    def test_18_recalcul_etat_echeance(self):
        """TEST 18: Recalcul automatique de l'état de l'échéance (pending -> partial -> paid)"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-ETAT-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
            'state': 'draft',
        })
        self.echeance_1.invalidate_recordset(['state'])
        self.assertEqual(self.echeance_1.state, 'pending')

        op.write({'state': 'approved_1'})
        self.echeance_1.invalidate_recordset(['state'])
        self.assertEqual(self.echeance_1.state, 'partial')

        op.write({'montant_chiffre': 30000.0})
        self.echeance_1.invalidate_recordset(['state'])
        self.assertEqual(self.echeance_1.state, 'paid')

    def test_19_plusieurs_op_sur_une_meme_echeance(self):
        """TEST 19: Deux OP sur une même échéance (ex: 2 x 15 000 DH = 30 000 DH)"""
        self.ordre_paiement_model.create({
            'numero_op': 'OP-MULTI-01',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
            'state': 'approved_1',
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-MULTI-02',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
            'state': 'paid',
        })
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 30000.0)
        self.assertEqual(self.echeance_1.solde, 0.0)
        self.assertEqual(self.echeance_1.state, 'paid')

    def test_20_changement_echeance(self):
        """TEST 20: Déplacement d'un OP vers une autre échéance -> mise à jour des montants payés"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-SWAP-ECH',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
            'state': 'approved_1',
        })
        self.echeance_1.invalidate_recordset(['montant_paye'])
        self.echeance_2.invalidate_recordset(['montant_paye'])
        self.assertEqual(self.echeance_1.montant_paye, 30000.0)
        self.assertEqual(self.echeance_2.montant_paye, 0.0)

        op.write({'marche_echeance_id': self.echeance_2.id})
        self.echeance_1.invalidate_recordset(['montant_paye'])
        self.echeance_2.invalidate_recordset(['montant_paye'])
        self.assertEqual(self.echeance_1.montant_paye, 0.0)
        self.assertEqual(self.echeance_2.montant_paye, 30000.0)

    def test_21_changement_marche(self):
        """TEST 21: Changement de marché sur un OP"""
        autre_marche = self.marche_model.create({
            'numero_marche': '11/2026/FSJEST',
            'date_marche': '2026-03-01',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_annuel': 120000.0,
            'montant_mensuel': 10000.0,
        })
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-SWAP-MAR',
            'marche_id': self.marche.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 10000.0,
            'state': 'draft',
        })
        self.assertEqual(op.marche_id.id, self.marche.id)
        op.write({'marche_id': autre_marche.id})
        self.assertEqual(op.marche_id.id, autre_marche.id)
        self.assertEqual(op.reference_engagement, '11/2026/FSJEST')

    def test_22_annulation_op(self):
        """TEST 22: Annulation d'un OP validé -> libération du montant_paye et solde rétabli"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-CANCEL-TEST',
            'marche_echeance_id': self.echeance_1.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 30000.0,
            'state': 'approved_2',
        })
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 30000.0)
        self.assertEqual(self.echeance_1.state, 'paid')

        op.action_cancel()
        self.echeance_1.invalidate_recordset(['montant_paye', 'solde', 'state'])
        self.assertEqual(self.echeance_1.montant_paye, 0.0)
        self.assertEqual(self.echeance_1.solde, 30000.0)
        self.assertEqual(self.echeance_1.state, 'pending')

    def test_23_exclusivite_marche_convention_avis(self):
        """TEST 23: Rejet si un OP tente de cumuler plusieurs sources d'engagement"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-TEST-EXCL',
            'date_convention': '2026-01-10',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })

        with self.assertRaises(ValidationError) as ctx:
            self.ordre_paiement_model.create({
                'numero_op': 'OP-CUMUL-BAD',
                'marche_id': self.marche.id,
                'convention_id': convention.id,
                'type_compte': 'exploitation',
                'montant_chiffre': 10000.0,
            })
        self.assertIn("qu'à une seule source d'engagement", str(ctx.exception))

    def test_24_op_sans_marche_toujours_fonctionnel(self):
        """TEST 24: Un OP autonome sans source d'engagement continue de fonctionner normalement"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-AUTONOME-01',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'budget_abreviation': 'MDD',
            'budget_rubrique_id': self.budget_rubrique.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant_chiffre': 5000.0,
        })
        self.assertTrue(op.id > 0)
        self.assertFalse(op.marche_id)
        self.assertFalse(op.marche_echeance_id)
        self.assertFalse(op.convention_id)
        self.assertFalse(op.avis_achat_id)

    def test_25_non_regression_op_existants(self):
        """TEST 25: Protection des données structurantes (rejet si bénéficiaire ou rubrique incohérent)"""
        with self.assertRaises(ValidationError) as ctx:
            self.ordre_paiement_model.create({
                'numero_op': 'OP-BAD-BENEF',
                'marche_id': self.marche.id,
                'beneficiaire_id': self.beneficiaire_2.id,
                'type_compte': 'exploitation',
                'montant_chiffre': 10000.0,
            })
        self.assertIn("Le bénéficiaire de l'Ordre de Paiement doit correspondre", str(ctx.exception))

        with self.assertRaises(ValidationError) as ctx:
            self.ordre_paiement_model.create({
                'numero_op': 'OP-BAD-RUBRIQUE',
                'marche_id': self.marche.id,
                'budget_rubrique_id': self.budget_rubrique_2.id,
                'type_compte': 'exploitation',
                'montant_chiffre': 10000.0,
            })
        self.assertIn("La rubrique budgétaire de l'Ordre de Paiement doit correspondre", str(ctx.exception))

    def test_26_non_regression_convention(self):
        """TEST 26: Vérification de non-régression du suivi financier des Conventions"""
        convention = self.convention_model.create({
            'numero_convention': 'CNV-NONREG-01',
            'date_convention': '2026-01-20',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 100000.0,
        })
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-CNV-NONREG',
            'convention_id': convention.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 45000.0,
            'state': 'approved_1',
        })
        convention.invalidate_recordset(['montant_consomme', 'solde_restant'])
        self.assertEqual(convention.montant_consomme, 45000.0)
        self.assertEqual(convention.solde_restant, 55000.0)

    def test_27_non_regression_avis_achat(self):
        """TEST 27: Vérification de non-régression des Avis d'Achat"""
        avis = self.avis_achat_model.create({
            'numero_avis': 'AVIS-NONREG-01',
            'objet': 'Achat Fournitures Non-Régression',
            'fournisseur_id': self.beneficiaire.id,
            'budget_abreviation': 'MDD',
            'article_code': '60',
            'paragraphe_code': '20',
            'rubrique_code': '03',
            'montant': 15000.0,
        })
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-AVIS-NONREG',
            'avis_achat_id': avis.id,
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
        })
        self.assertEqual(op.avis_achat_id.id, avis.id)
        self.assertEqual(op.reference_engagement, avis.bc_numero)

    def test_28_non_regression_depense_urgence(self):
        """TEST 28: Vérification de non-régression des Dépenses Urgentes"""
        dep = self.depense_urgence_model.create({
            'numero_bc': 'BC-URG-NONREG',
            'date_bc': '2026-02-15',
            'exercice_origine': '2026',
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'beneficiaire_id': self.beneficiaire.id,
            'montant': 8000.0,
        })
        self.assertEqual(dep.numero_bc, 'BC-URG-NONREG')
        self.assertEqual(dep.intitule_rubrique, 'Prestations de Gardiennage et Sécurité')
