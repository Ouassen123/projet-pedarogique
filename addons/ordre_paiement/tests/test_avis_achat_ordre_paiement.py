# -*- coding: utf-8 -*-

from datetime import date
from odoo.tests.common import TransactionCase


class TestAvisAchatOrdrePaiement(TransactionCase):
    """
    Tests unitaires pour US-OP-003 :
    Amélioration et renforcement du pré-remplissage de l'Ordre de Paiement depuis l'Avis d'Achat.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_obj = cls.env['res.partner']
        cls.nature_obj = cls.env['nature.depense']
        cls.rubrique_obj = cls.env['budget.rubrique']
        cls.avis_obj = cls.env['avis.achat']
        cls.op_obj = cls.env['ordre.paiement']
        cls.convention_obj = cls.env['convention.engagement']
        cls.marche_obj = cls.env['marche.engagement']

        # Fournisseur
        cls.fournisseur = cls.partner_obj.create({
            'name': 'FOURNISSEUR BUREAUTIQUE DU NORD',
            'supplier_rank': 1,
        })

        # Nature de dépense
        cls.nature_fournitures = cls.nature_obj.create({
            'name': 'Fournitures de bureau et consommables info',
            'categorie': 'fournitures',
        })

        # Rubrique budgétaire
        cls.rubrique_achat = cls.rubrique_obj.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'chapitre_numero': '900',
            'article_intitule': 'Matériel et Fournitures',
            'paragraphe_intitule': 'Fournitures Diverses',
            'intitule_rubrique': 'Consommables & Bureautique',
            'code_cgnc': '61220000',
        })

        # Avis d'achat complet
        cls.avis_complet = cls.avis_obj.create({
            'numero_avis': 'AA-2026-TEST-001',
            'date_avis': date(2026, 2, 10),
            'objet': 'Fourniture de rames de papier et toners',
            'categorie_depense': 'fournitures',
            'nature_depense_id': cls.nature_fournitures.id,
            'type_compte': 'exploitation',
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'fournisseur_id': cls.fournisseur.id,
            'montant': 15000.0,
            'bc_numero': 'BC-2026-0099',
            'date_bc': date(2026, 2, 15),
            'facture_numero': 'FACT-2026-0123',
            'date_facture': date(2026, 2, 20),
            'attestation_type': 'attestation_service_fait',
            'date_ouverture': date(2026, 2, 11),
            'date_pv': date(2026, 2, 12),
            'date_lettre_confirmation': date(2026, 2, 14),
        })

    def test_01_preremplissage_complet_onchange(self):
        """Vérifie le préremplissage de tous les champs lors du onchange de avis_achat_id."""
        op = self.op_obj.new({
            'avis_achat_id': self.avis_complet.id,
        })
        op._onchange_avis_achat()

        self.assertEqual(op.objet_prestation, 'Fourniture de rames de papier et toners')
        self.assertEqual(op.categorie_depense, 'fournitures')
        self.assertEqual(op.nature_depense_id, self.nature_fournitures)
        self.assertEqual(op.type_compte, 'exploitation')
        self.assertEqual(op.beneficiaire_id, self.fournisseur)
        self.assertEqual(op.montant_chiffre, 15000.0)
        self.assertEqual(op.exercice_budgetaire, '2026')
        self.assertEqual(op.exercice_origine, '2026')
        self.assertEqual(op.budget_abreviation, 'MDD')
        self.assertEqual(op.article_code, '10')
        self.assertEqual(op.paragraphe_code, '20')
        self.assertEqual(op.rubrique_code, '30')
        self.assertEqual(op.budget_rubrique_id, self.rubrique_achat)
        self.assertEqual(op.chapitre, '900')
        self.assertEqual(op.intitule_rubrique, 'Consommables & Bureautique')
        self.assertEqual(op.code_cgnc_principal, '61220000')
        self.assertEqual(op.bc_numero, 'BC-2026-0099')
        self.assertEqual(op.reference_engagement, 'BC-2026-0099')
        self.assertEqual(op.facture_numero, 'FACT-2026-0123')
        self.assertEqual(op.attestation_type, 'service_fait')
        self.assertEqual(op.avis_achat_numero, 'AA-2026-TEST-001')
        self.assertTrue(op.piece_decision_nomination)
        self.assertTrue(op.piece_pv_ouverture)
        self.assertTrue(op.piece_lettre_confirmation)

    def test_02_preremplissage_et_persistance_create(self):
        """Vérifie que la création d'un OP avec avis_achat_id persiste tous les champs pré-remplis."""
        op = self.op_obj.create({
            'avis_achat_id': self.avis_complet.id,
            'numero_op': 'OP-TEST-AA-PERSIST',
            'date_op': date(2026, 3, 1),
        })

        self.assertEqual(op.objet_prestation, self.avis_complet.objet)
        self.assertEqual(op.beneficiaire_id, self.fournisseur)
        self.assertEqual(op.montant_chiffre, 15000.0)
        self.assertEqual(op.exercice_budgetaire, '2026')
        self.assertEqual(op.exercice_origine, '2026')
        self.assertEqual(op.budget_rubrique_id, self.rubrique_achat)
        self.assertEqual(op.bc_numero, 'BC-2026-0099')
        self.assertEqual(op.avis_achat_numero, 'AA-2026-TEST-001')
        self.assertEqual(op.attestation_type, 'service_fait')
        self.assertTrue(op.piece_decision_nomination)
        self.assertTrue(op.piece_pv_ouverture)
        self.assertTrue(op.piece_lettre_confirmation)

    def test_03_resolution_rubrique_budgetaire(self):
        """Vérifie la résolution automatique de la rubrique budgétaire et des codes."""
        values = self.op_obj._get_avis_achat_values(self.avis_complet.id)
        self.assertEqual(values.get('budget_rubrique_id'), self.rubrique_achat.id)
        self.assertEqual(values.get('chapitre'), '900')
        self.assertEqual(values.get('intitule_rubrique'), 'Consommables & Bureautique')
        self.assertEqual(values.get('code_cgnc_principal'), '61220000')

    def test_04_pieces_justificatives_selon_dates(self):
        """Vérifie que les pièces justificatives sont activées uniquement si les dates sont présentes."""
        # Avis partiel sans date_pv ni date_lettre_confirmation
        avis_dates_partielles = self.avis_obj.create({
            'numero_avis': 'AA-2026-TEST-DATES',
            'objet': 'Prestation ponctuelle',
            'date_ouverture': date(2026, 3, 10),
            # pas de date_pv ni date_lettre_confirmation
        })

        values = self.op_obj._get_avis_achat_values(avis_dates_partielles.id)
        self.assertTrue(values.get('piece_decision_nomination'))
        self.assertNotIn('piece_pv_ouverture', values)
        self.assertNotIn('piece_lettre_confirmation', values)

    def test_05_conservation_modifications_manuelles_apres_sauvegarde(self):
        """Vérifie que les modifications manuelles de l'utilisateur ne sont pas écrasées lors du create."""
        # L'utilisateur change le montant et l'objet manuellement
        op = self.op_obj.create({
            'avis_achat_id': self.avis_complet.id,
            'numero_op': 'OP-TEST-MODIF-MANUELLE',
            'date_op': date(2026, 3, 15),
            'montant_chiffre': 9876.54,
            'objet_prestation': 'Objet personnalisé par le comptable',
        })

        self.assertEqual(op.montant_chiffre, 9876.54)
        self.assertEqual(op.objet_prestation, 'Objet personnalisé par le comptable')
        # Les autres champs non modifiés proviennent toujours de l'avis
        self.assertEqual(op.beneficiaire_id, self.fournisseur)
        self.assertEqual(op.bc_numero, 'BC-2026-0099')

    def test_06_effacement_avis_sans_perte_donnees(self):
        """Vérifie que vider avis_achat_id conserve les valeurs déjà pré-remplies (rétrocompatibilité)."""
        op = self.op_obj.new({
            'avis_achat_id': self.avis_complet.id,
        })
        op._onchange_avis_achat()

        self.assertEqual(op.montant_chiffre, 15000.0)
        self.assertEqual(op.beneficiaire_id, self.fournisseur)

        # L'utilisateur efface avis_achat_id
        op.avis_achat_id = False
        op._onchange_avis_achat()

        # Les valeurs préremplies sont conservées
        self.assertEqual(op.montant_chiffre, 15000.0)
        self.assertEqual(op.beneficiaire_id, self.fournisseur)
        self.assertEqual(op.objet_prestation, 'Fourniture de rames de papier et toners')

    def test_07_donnees_sources_manquantes(self):
        """Vérifie qu'un avis d'achat incomplet ne bloque pas la création de l'OP."""
        avis_incomplet = self.avis_obj.create({
            'numero_avis': 'AA-2026-INCOMPLET',
        })

        # Création d'un OP lié à cet avis incomplet
        op = self.op_obj.create({
            'avis_achat_id': avis_incomplet.id,
            'numero_op': 'OP-TEST-INCOMPLET',
            'date_op': date(2026, 4, 1),
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'type_compte': 'exploitation',
            'budget_abreviation': 'MDD',
            'beneficiaire_id': self.fournisseur.id,
            'montant_chiffre': 3000.0,
        })

        self.assertEqual(op.avis_achat_numero, 'AA-2026-INCOMPLET')
        self.assertEqual(op.montant_chiffre, 3000.0)

    def test_08_mise_a_jour_inverse_avis(self):
        """Vérifie que la création de l'OP met à jour op_numero et date_op sur l'Avis."""
        op = self.op_obj.create({
            'avis_achat_id': self.avis_complet.id,
            'numero_op': 'OP-AA-INVERSE-01',
            'date_op': date(2026, 4, 10),
        })

        self.assertEqual(self.avis_complet.op_numero, 'OP-AA-INVERSE-01')
        self.assertEqual(self.avis_complet.date_op, date(2026, 4, 10))

    def test_09_isolation_mutuelle_conventions_marches(self):
        """Vérifie l'exclusion mutuelle entre avis d'achat, convention et marché."""
        conv = self.convention_obj.create({
            'numero_convention': 'CNV-TEST-ISO-01',
            'date_convention': date(2026, 1, 15),
            'exercice_origine': '2026',
            'beneficiaire_id': self.fournisseur.id,
            'budget_rubrique_id': self.rubrique_achat.id,
            'nature_depense_id': self.nature_fournitures.id,
            'montant': 20000.0,
        })
        marche = self.marche_obj.create({
            'numero_marche': 'MAR-TEST-ISO-01',
            'date_marche': date(2026, 1, 20),
            'exercice_origine': '2026',
            'beneficiaire_id': self.fournisseur.id,
            'budget_rubrique_id': self.rubrique_achat.id,
            'nature_depense_id': self.nature_fournitures.id,
            'montant_annuel': 60000.0,
            'montant_mensuel': 5000.0,
        })

        op = self.op_obj.new({
            'avis_achat_id': self.avis_complet.id,
        })
        op._onchange_avis_achat()
        self.assertEqual(op.avis_achat_id, self.avis_complet)

        # Basculer vers convention
        op.convention_id = conv
        op._onchange_convention_id()
        self.assertFalse(op.avis_achat_id)
        self.assertEqual(op.convention_id, conv)

        # Basculer vers marché
        op.marche_id = marche
        op._onchange_marche_id()
        self.assertFalse(op.avis_achat_id)
        self.assertFalse(op.convention_id)
        self.assertEqual(op.marche_id, marche)

        # Rebasculer vers avis d'achat
        op.avis_achat_id = self.avis_complet
        op._onchange_avis_achat()
        self.assertEqual(op.avis_achat_id, self.avis_complet)
        self.assertFalse(op.convention_id)
        self.assertFalse(op.marche_id)
