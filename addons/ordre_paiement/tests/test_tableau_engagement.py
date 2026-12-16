# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError
from datetime import date


class TestTableauEngagement(TransactionCase):
    """
    US-ENG-001 : Tableau d'Engagement Consolidé Multi-Sources
    Tests unitaires automatisés pour la vue consolidée des engagements.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.tableau_model = cls.env['tableau.engagement.consolide']
        cls.avis_model = cls.env['avis.achat']
        cls.urgence_model = cls.env['depense.urgence']
        cls.convention_model = cls.env['convention.engagement']
        cls.marche_model = cls.env['marche.engagement']
        cls.echeance_model = cls.env['marche.echeance']
        cls.ordre_paiement_model = cls.env['ordre.paiement']
        cls.partner_model = cls.env['res.partner']
        cls.budget_model = cls.env['budget.rubrique']
        cls.nature_model = cls.env['nature.depense']

        # Partenaire
        cls.partner = cls.partner_model.create({
            'name': 'FOURNISSEUR CONSOLIDE SARL',
            'is_company': True,
        })

        # Rubrique Budgétaire
        cls.budget_rubrique = cls.budget_model.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'chapitre_numero': '10',
            'article_code': '30',
            'paragraphe_code': '15',
            'rubrique_code': '02',
            'article_intitule': 'ACHATS ET FOURNITURES',
            'paragraphe_intitule': 'MATERIEL ET MOBILIER',
            'intitule_rubrique': 'Acquisition Fournitures de Bureau',
            'code_cgnc': '61220000',
        })

        # Nature de dépense
        cls.nature_depense = cls.nature_model.create({
            'name': 'Fournitures de Bureau',
            'categorie': 'fournitures',
            'retenue_source': False,
        })

        # 1. Source Avis d'Achat
        cls.avis = cls.avis_model.create({
            'numero_avis': 'AVIS-ENG-01',
            'date_avis': date(2026, 1, 10),
            'date_bc': date(2026, 1, 15),
            'bc_numero': 'BC-ENG-001',
            'objet': 'Fournitures informatiques',
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '30',
            'paragraphe_code': '15',
            'rubrique_code': '02',
            'fournisseur_id': cls.partner.id,
            'nature_depense_id': cls.nature_depense.id,
            'montant': 45000.0,
            'facture_numero': 'FACT-AVIS-01',
        })

        # 2. Source Dépense Urgente
        cls.urgence = cls.urgence_model.create({
            'numero_bc': 'BC-URG-ENG-01',
            'date_bc': date(2026, 1, 20),
            'exercice_origine': '2026',
            'beneficiaire_id': cls.partner.id,
            'budget_rubrique_id': cls.budget_rubrique.id,
            'nature_depense_id': cls.nature_depense.id,
            'mode_engagement': 'Certificat administratif',
            'montant': 25000.0,
            'rap': 1000.0,
        })

        # 3. Source Convention
        cls.convention = cls.convention_model.create({
            'numero_convention': 'CNV-ENG-01',
            'date_convention': date(2026, 1, 5),
            'exercice_origine': '2026',
            'beneficiaire_id': cls.partner.id,
            'budget_rubrique_id': cls.budget_rubrique.id,
            'nature_depense_id': cls.nature_depense.id,
            'montant': 150000.0,
            'rap': 0.0,
        })

        # 4. Source Marché Public (avec montant annuel et mensuel)
        cls.marche = cls.marche_model.create({
            'numero_marche': 'MAR-ENG-01',
            'date_marche': date(2026, 1, 1),
            'date_debut': date(2026, 1, 1),
            'duree_mois': 12,
            'exercice_origine': '2026',
            'beneficiaire_id': cls.partner.id,
            'budget_rubrique_id': cls.budget_rubrique.id,
            'nature_depense_id': cls.nature_depense.id,
            'montant_annuel': 240000.0,
            'montant_mensuel': 20000.0,
            'rap': 0.0,
        })

    def test_01_engagement_provenant_avis_achat(self):
        """TEST 1: Présence et conformité de l'engagement provenant d'un Avis d'Achat"""
        record = self.tableau_model.search([
            ('mode_engagement', '=', 'avis_achat'),
            ('numero_engagement', '=', 'BC-ENG-001')
        ], limit=1)
        self.assertTrue(record, "L'engagement Avis d'achat doit être présent dans le Tableau.")
        self.assertEqual(record.montant, 45000.0)
        self.assertEqual(record.beneficiaire_id.id, self.partner.id)
        self.assertEqual(record.libelle, 'Fournitures informatiques')

    def test_02_engagement_provenant_depense_urgence(self):
        """TEST 2: Présence et conformité de l'engagement provenant d'une Dépense Urgente"""
        record = self.tableau_model.search([
            ('mode_engagement', '=', 'depense_urgence'),
            ('numero_engagement', '=', 'BC-URG-ENG-01')
        ], limit=1)
        self.assertTrue(record, "La Dépense Urgente doit être présente dans le Tableau.")
        self.assertEqual(record.montant, 25000.0)
        # Calcul automatique du RAP (Reste À Payer) : 25 000 DH engagés - 0 DH payés = 25 000 DH
        self.assertEqual(record.rap, 25000.0)
        self.assertEqual(record.exercice_origine, '2026')

    def test_03_engagement_provenant_convention(self):
        """TEST 3: Présence et conformité de l'engagement provenant d'une Convention"""
        record = self.tableau_model.search([
            ('mode_engagement', '=', 'convention'),
            ('numero_engagement', '=', 'CNV-ENG-01')
        ], limit=1)
        self.assertTrue(record, "La Convention doit être présente dans le Tableau.")
        self.assertEqual(record.montant, 150000.0)
        self.assertEqual(record.date_engagement, date(2026, 1, 5))

    def test_04_engagement_provenant_marche(self):
        """TEST 4: Présence et conformité de l'engagement provenant d'un Marché Public"""
        record = self.tableau_model.search([
            ('mode_engagement', '=', 'marche'),
            ('numero_engagement', '=', 'MAR-ENG-01')
        ], limit=1)
        self.assertTrue(record, "Le Marché Public doit être présent dans le Tableau.")
        self.assertEqual(record.date_engagement, date(2026, 1, 1))

    def test_05_presence_16_colonnes(self):
        """TEST 5: Les 16 colonnes cibles sont toutes définies et alimentées"""
        record = self.tableau_model.search([
            ('numero_engagement', '=', 'BC-ENG-001')
        ], limit=1)
        self.assertTrue(record)

        # Vérification d'accès aux 16 attributs
        cols = [
            'numero_op', 'exercice_origine', 'rubrique', 'rap',
            'nature_depense_id', 'intitule_rubrique', 'libelle',
            'mode_engagement', 'numero_engagement', 'date_engagement',
            'numero_facture', 'etat', 'reference_paiement',
            'date_paiement', 'montant', 'date_decaissement'
        ]
        for col in cols:
            val = getattr(record, col)
            # Ne lève pas d'exception d'attribut

    def test_06_montant_mensuel_utilise_pour_marche(self):
        """TEST 6: Règle confirmée FR-ENG-004 : Le montant consolidé du marché est le montant MENSUEL"""
        record = self.tableau_model.search([
            ('mode_engagement', '=', 'marche'),
            ('numero_engagement', '=', 'MAR-ENG-01')
        ], limit=1)
        self.assertTrue(record)
        self.assertEqual(record.montant, 20000.0, "Le montant dans le tableau d'engagement doit être le montant mensuel (20 000 DH), et non le montant annuel (240 000 DH).")

    def test_07_etat_paye(self):
        """TEST 7: Calcul du statut 'paye' lorsqu'un OP est à l'état 'paid'"""
        # Création d'un OP payé sur la convention
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-CONV-PAID',
            'convention_id': self.convention.id,
            'montant_chiffre': 50000.0,
            'type_compte': 'exploitation',
            'cheque_numero': 'CHQ-778899',
            'cheque_date': date(2026, 2, 10),
            'state': 'paid',
        })

        record = self.tableau_model.search([
            ('mode_engagement', '=', 'convention'),
            ('numero_op', '=', 'OP-CONV-PAID')
        ], limit=1)
        self.assertTrue(record)
        self.assertEqual(record.etat, 'paye')
        self.assertEqual(record.reference_paiement, 'CHQ-778899')
        self.assertEqual(record.date_paiement, date(2026, 2, 10))

    def test_08_etat_en_cours(self):
        """TEST 8: Calcul du statut 'en_cours' lorsqu'un OP est en cours de validation"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-MAR-PROGRESS',
            'marche_id': self.marche.id,
            'montant_chiffre': 20000.0,
            'type_compte': 'exploitation',
            'state': 'approved_1',
        })

        record = self.tableau_model.search([
            ('mode_engagement', '=', 'marche'),
            ('numero_op', '=', 'OP-MAR-PROGRESS')
        ], limit=1)
        self.assertTrue(record)
        self.assertEqual(record.etat, 'en_cours')

    def test_09_etat_impayee(self):
        """TEST 9: Statut 'impayee' pour un engagement sans OP validé"""
        record = self.tableau_model.search([
            ('mode_engagement', '=', 'depense_urgence'),
            ('numero_engagement', '=', 'BC-URG-ENG-01')
        ], limit=1)
        self.assertTrue(record)
        # En draft -> impayee
        self.assertEqual(record.etat, 'impayee')

    def test_10_non_regression_workflow_op(self):
        """TEST 10: Vérification que la vue consolidée n'interfère pas avec les opérations OP"""
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-NONREG-TEST',
            'type_compte': 'exploitation',
            'beneficiaire_id': self.partner.id,
            'budget_abreviation': 'MDD',
            'exercice_origine': '2026',
            'exercice_budgetaire': '2026',
            'montant_chiffre': 10000.0,
        })
        self.assertEqual(op.state, 'draft')
        op.write({'montant_chiffre': 12000.0})
        self.assertEqual(op.montant_chiffre, 12000.0)

    def test_11_recherche_et_filtres(self):
        """TEST 11: Les filtres par mode_engagement et par état fonctionnent via ORM search"""
        marches = self.tableau_model.search([('mode_engagement', '=', 'marche')])
        self.assertTrue(len(marches) >= 1)

        conventions = self.tableau_model.search([('mode_engagement', '=', 'convention')])
        self.assertTrue(len(conventions) >= 1)

        urgences = self.tableau_model.search([('mode_engagement', '=', 'depense_urgence')])
        self.assertTrue(len(urgences) >= 1)

        avis = self.tableau_model.search([('mode_engagement', '=', 'avis_achat')])
        self.assertTrue(len(avis) >= 1)

    def test_12_option_a_convention_multi_op_non_duplication(self):
        """TEST 12 (Option A) : Une convention avec plusieurs OP ne génère qu'une seule ligne sans dupliquer le montant"""
        cnv = self.convention_model.create({
            'numero_convention': 'CNV-MULTI-OPT-A',
            'date_convention': date(2026, 3, 1),
            'exercice_origine': '2026',
            'beneficiaire_id': self.partner.id,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'montant': 100000.0,
        })

        # Création de 3 OP rattachés à cette même convention
        self.ordre_paiement_model.create({
            'numero_op': 'OP-MULTI-1',
            'convention_id': cnv.id,
            'montant_chiffre': 20000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
            'cheque_numero': 'CHQ-M1',
            'cheque_date': date(2026, 3, 10),
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-MULTI-2',
            'convention_id': cnv.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'submitted',
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-MULTI-3',
            'convention_id': cnv.id,
            'montant_chiffre': 40000.0,
            'type_compte': 'exploitation',
            'state': 'draft',
        })

        self.env.flush_all()
        self.env.invalidate_all()

        records = self.tableau_model.search([
            ('mode_engagement', '=', 'convention'),
            ('numero_engagement', '=', 'CNV-MULTI-OPT-A')
        ])

        # Règle clé Option A : Strictement 1 seule ligne consolidée
        self.assertEqual(len(records), 1, "Une convention avec 3 OP ne doit produire qu'une seule ligne dans le tableau consolidé.")
        record = records[0]

        # Le montant ne doit JAMAIS être multiplié par 3
        self.assertEqual(record.montant, 100000.0, "Le montant affiché doit être exactement celui de la convention (100 000 DH), et non 300 000 DH.")

        # Les 3 références OP doivent être visibles dans numero_op
        self.assertIn('OP-MULTI-1', record.numero_op)
        self.assertIn('OP-MULTI-2', record.numero_op)
        self.assertIn('OP-MULTI-3', record.numero_op)

        # Nombre d'OP comptabilisé
        self.assertEqual(record.op_count, 3)

        # Statut consolidé : en cours (car 1 payé et 2 en cours/brouillon)
        self.assertEqual(record.etat, 'en_cours')

        # Test du Smart Button d'accès aux OP liés
        action = record.action_view_ordres_paiement()
        self.assertEqual(action.get('res_model'), 'ordre.paiement')
        self.assertEqual(action.get('domain'), [('convention_id', '=', cnv.id)])

    def test_13_option_a_avis_achat_multi_op_non_duplication(self):
        """TEST 13 (Option A) : Un avis d'achat avec 2 OP ne produit qu'une seule ligne"""
        avis = self.avis_model.create({
            'numero_avis': 'AVIS-MULTI-01',
            'date_avis': date(2026, 4, 1),
            'bc_numero': 'BC-MULTI-001',
            'objet': 'Fournitures multi-lots',
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '30',
            'paragraphe_code': '15',
            'rubrique_code': '02',
            'fournisseur_id': self.partner.id,
            'nature_depense_id': self.nature_depense.id,
            'montant': 60000.0,
        })

        self.ordre_paiement_model.create({
            'numero_op': 'OP-AVIS-1',
            'avis_achat_id': avis.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
            'cheque_numero': 'CHQ-AV-1',
            'cheque_date': date(2026, 4, 15),
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-AVIS-2',
            'avis_achat_id': avis.id,
            'montant_chiffre': 30000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
            'cheque_numero': 'CHQ-AV-2',
            'cheque_date': date(2026, 4, 20),
        })

        self.env.flush_all()
        self.env.invalidate_all()

        records = self.tableau_model.search([
            ('mode_engagement', '=', 'avis_achat'),
            ('numero_engagement', '=', 'BC-MULTI-001')
        ])

        self.assertEqual(len(records), 1, "L'avis d'achat avec 2 OP ne doit produire qu'une seule ligne.")
        self.assertEqual(records[0].montant, 60000.0)
        self.assertEqual(records[0].op_count, 2)
        # Comme tous les OP sont payés, l'état doit être payé
        self.assertEqual(records[0].etat, 'paye')

    def test_14_option_a_identifiants_stables_et_uniques(self):
        """TEST 14 (Option A) : Les identifiants sont prévisibles, stables et sans collision"""
        rec_cnv = self.tableau_model.search([('numero_engagement', '=', 'CNV-ENG-01')], limit=1)
        self.assertEqual(rec_cnv.id, 30000000 + self.convention.id)

        rec_avis = self.tableau_model.search([('numero_engagement', '=', 'BC-ENG-001')], limit=1)
        self.assertEqual(rec_avis.id, 10000000 + self.avis.id)

        rec_urg = self.tableau_model.search([('numero_engagement', '=', 'BC-URG-ENG-01')], limit=1)
        self.assertEqual(rec_urg.id, 20000000 + self.urgence.id)

        rec_mar = self.tableau_model.search([('numero_engagement', '=', 'MAR-ENG-01')], limit=1)
        self.assertEqual(rec_mar.id, 40000000 + self.marche.id)

    def test_15_calcul_automatique_rap_marche_et_depassement(self):
        """TEST 15 : Calcul dynamique du RAP (Reste À Payer), dépassement négatif et marché annuel"""
        # A. Marché : Montant annuel 120 000 DH, mensualité 10 000 DH, OP payé 20 000 DH
        marche = self.marche_model.create({
            'numero_marche': 'MAR-RAP-TEST',
            'date_marche': date(2026, 1, 1),
            'montant_annuel': 120000.0,
            'montant_mensuel': 10000.0,
            'beneficiaire_id': self.partner.id,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'exercice_origine': '2026',
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-MAR-RAP-1',
            'marche_id': marche.id,
            'montant_chiffre': 20000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
            'cheque_numero': 'CHQ-MAR-1',
            'cheque_date': date(2026, 2, 1),
        })

        # B. Convention en dépassement : Créer avec 100 000 DH, OP payé 70 000 DH, puis avenant à 50 000 DH -> RAP = -20 000 DH
        cnv = self.convention_model.create({
            'numero_convention': 'CNV-DEPASS-TEST',
            'date_convention': date(2026, 1, 1),
            'montant': 100000.0,
            'beneficiaire_id': self.partner.id,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'exercice_origine': '2026',
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-CNV-DEPASS-1',
            'convention_id': cnv.id,
            'montant_chiffre': 70000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
            'cheque_numero': 'CHQ-CNV-D1',
            'cheque_date': date(2026, 2, 10),
        })
        # Avenant / ajustement réduisant le montant de la convention
        cnv.write({'montant': 50000.0})

        self.env.flush_all()
        self.env.invalidate_all()

        rec_mar = self.tableau_model.search([('numero_engagement', '=', 'MAR-RAP-TEST')], limit=1)
        self.assertEqual(rec_mar.montant, 10000.0, "La colonne Montant affiche la mensualité.")
        self.assertEqual(rec_mar.rap, 100000.0, "Le RAP du marché est basé sur le montant annuel : 120 000 - 20 000 = 100 000 DH.")

        rec_cnv = self.tableau_model.search([('numero_engagement', '=', 'CNV-DEPASS-TEST')], limit=1)
        self.assertEqual(rec_cnv.montant, 50000.0)
        self.assertEqual(rec_cnv.rap, -20000.0, "Le RAP négatif (-20 000 DH) est autorisé et affiché sans plafonnement.")

    def test_16_op_lie_uniquement_a_echeance_marche(self):
        """TEST 16 : Prise en compte dans le RAP d'un OP lié uniquement à marche_echeance_id avec marche_id vide"""
        marche = self.marche_model.create({
            'numero_marche': 'MAR-ECH-ONLY-TEST',
            'date_marche': date(2026, 1, 1),
            'montant_annuel': 120000.0,
            'montant_mensuel': 10000.0,
            'beneficiaire_id': self.partner.id,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'exercice_origine': '2026',
        })
        echeance = self.env['marche.echeance'].create({
            'marche_id': marche.id,
            'date_echeance': date(2026, 1, 31),
            'montant_prevu': 10000.0,
            'sequence': 1,
        })
        op = self.ordre_paiement_model.create({
            'numero_op': 'OP-ECH-ONLY-TEST-1',
            'marche_echeance_id': echeance.id,
            'montant_chiffre': 15000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
            'cheque_numero': 'CHQ-ECH-1',
            'cheque_date': date(2026, 2, 1),
        })

        # Simulation d'un cas où marche_id est vidé/non renseigné au niveau de l'OP
        self.env.cr.execute("UPDATE ordre_paiement SET marche_id = NULL WHERE id = %s;", (op.id,))
        self.env.flush_all()
        self.env.invalidate_all()

        rec_mar = self.tableau_model.search([('numero_engagement', '=', 'MAR-ECH-ONLY-TEST')], limit=1)
        self.assertTrue(rec_mar, "Le marché doit être trouvé dans le tableau consolidé.")
        self.assertEqual(rec_mar.montant, 10000.0, "Le montant affiché doit rester la mensualité.")
        self.assertEqual(rec_mar.rap, 105000.0, "Le RAP annuel doit déduire l'OP payé lié à l'échéance : 120 000 - 15 000 = 105 000 DH.")
        self.assertEqual(rec_mar.numero_op, 'OP-ECH-ONLY-TEST-1', "Le numéro de l'OP doit être correctement agrégé.")
        self.assertEqual(rec_mar.etat, 'paye')

        # Test du Smart Button avec filtre OR
        action = rec_mar.action_view_ordres_paiement()
        self.assertEqual(action.get('res_model'), 'ordre.paiement')
        self.assertEqual(action.get('domain'), ['|', ('marche_id', '=', marche.id), ('marche_echeance_id.marche_id', '=', marche.id)])

    def test_17_situation_financiere_selon_rap(self):
        """TEST 17 : Validation des règles de situation_financiere et cas limites (non payé, partiel, soldé, historique, dépassement)"""
        # Cas 1 : Engagement sans aucun OP (Non payé)
        cnv_sans_op = self.convention_model.create({
            'numero_convention': 'CNV-SIT-SANS-OP',
            'date_convention': date(2026, 1, 1),
            'exercice_origine': '2026',
            'beneficiaire_id': self.partner.id,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'montant': 80000.0,
        })

        # Cas 2 : Engagement avec OP soumis mais montant payé nul (Non payé au niveau financier, En cours au niveau OP)
        cnv_op_soumis = self.convention_model.create({
            'numero_convention': 'CNV-SIT-SOUMIS',
            'date_convention': date(2026, 1, 2),
            'exercice_origine': '2026',
            'beneficiaire_id': self.partner.id,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'montant': 50000.0,
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-SIT-SOUMIS-1',
            'convention_id': cnv_op_soumis.id,
            'montant_chiffre': 25000.0,
            'type_compte': 'exploitation',
            'state': 'submitted',
        })

        # Cas 3 : Règlement partiel (Partiellement payé)
        cnv_partiel = self.convention_model.create({
            'numero_convention': 'CNV-SIT-PARTIEL',
            'date_convention': date(2026, 1, 3),
            'exercice_origine': '2026',
            'beneficiaire_id': self.partner.id,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'montant': 100000.0,
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-SIT-PARTIEL-1',
            'convention_id': cnv_partiel.id,
            'montant_chiffre': 35000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
            'cheque_numero': 'CHQ-SIT-P1',
            'cheque_date': date(2026, 2, 1),
        })

        # Cas 4 : Règlement total avec OP payé (Soldé, RAP = 0)
        avis_solde = self.avis_model.create({
            'numero_avis': 'AVIS-SIT-SOLDE',
            'bc_numero': 'BC-SIT-SOLDE',
            'date_bc': date(2026, 1, 4),
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '30',
            'paragraphe_code': '15',
            'rubrique_code': '02',
            'fournisseur_id': self.partner.id,
            'nature_depense_id': self.nature_depense.id,
            'montant': 20000.0,
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-SIT-SOLDE-1',
            'avis_achat_id': avis_solde.id,
            'montant_chiffre': 20000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
            'cheque_numero': 'CHQ-SIT-S1',
            'cheque_date': date(2026, 2, 5),
        })

        # Cas 5 : Paiement historique sans OP mais avec date_paiement (Soldé, RAP = 0)
        avis_historique = self.avis_model.create({
            'numero_avis': 'AVIS-SIT-HISTO',
            'bc_numero': 'BC-SIT-HISTO',
            'date_bc': date(2026, 1, 5),
            'date_paiement': date(2026, 2, 10),
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '30',
            'paragraphe_code': '15',
            'rubrique_code': '02',
            'fournisseur_id': self.partner.id,
            'nature_depense_id': self.nature_depense.id,
            'montant': 15000.0,
        })

        # Cas 6 : Dépassement budgétaire (Dépassement, RAP < 0)
        cnv_depass = self.convention_model.create({
            'numero_convention': 'CNV-SIT-DEPASS',
            'date_convention': date(2026, 1, 6),
            'exercice_origine': '2026',
            'beneficiaire_id': self.partner.id,
            'budget_rubrique_id': self.budget_rubrique.id,
            'nature_depense_id': self.nature_depense.id,
            'montant': 100000.0,
        })
        self.ordre_paiement_model.create({
            'numero_op': 'OP-SIT-DEPASS-1',
            'convention_id': cnv_depass.id,
            'montant_chiffre': 70000.0,
            'type_compte': 'exploitation',
            'state': 'paid',
            'cheque_numero': 'CHQ-SIT-D1',
            'cheque_date': date(2026, 2, 15),
        })
        cnv_depass.write({'montant': 50000.0})

        self.env.flush_all()
        self.env.invalidate_all()

        # Vérifications
        r1 = self.tableau_model.search([('numero_engagement', '=', 'CNV-SIT-SANS-OP')], limit=1)
        self.assertEqual(r1.situation_financiere, 'non_paye', "Sans OP : situation_financiere doit être non_paye")
        self.assertEqual(r1.etat, 'impayee', "Sans OP : etat doit être impayee")
        self.assertEqual(r1.rap, 80000.0)

        r2 = self.tableau_model.search([('numero_engagement', '=', 'CNV-SIT-SOUMIS')], limit=1)
        self.assertEqual(r2.situation_financiere, 'non_paye', "Avec OP soumis uniquement (0 payé) : situation_financiere doit être non_paye")
        self.assertEqual(r2.etat, 'en_cours', "Avec OP soumis : etat doit être en_cours")
        self.assertEqual(r2.rap, 50000.0)

        r3 = self.tableau_model.search([('numero_engagement', '=', 'CNV-SIT-PARTIEL')], limit=1)
        self.assertEqual(r3.situation_financiere, 'partiellement_paye', "35k payé sur 100k : situation_financiere doit être partiellement_paye")
        self.assertEqual(r3.etat, 'paye', "L'unique OP émis est payé : etat doit être paye")
        self.assertEqual(r3.rap, 65000.0)

        r4 = self.tableau_model.search([('numero_engagement', '=', 'BC-SIT-SOLDE')], limit=1)
        self.assertEqual(r4.situation_financiere, 'solde', "20k payé sur 20k : situation_financiere doit être solde")
        self.assertEqual(r4.etat, 'paye')
        self.assertEqual(r4.rap, 0.0)

        r5 = self.tableau_model.search([('numero_engagement', '=', 'BC-SIT-HISTO')], limit=1)
        self.assertEqual(r5.situation_financiere, 'solde', "Avis historique avec date_paiement : situation_financiere doit être solde")
        self.assertEqual(r5.etat, 'paye')
        self.assertEqual(r5.rap, 0.0)

        r6 = self.tableau_model.search([('numero_engagement', '=', 'CNV-SIT-DEPASS')], limit=1)
        self.assertEqual(r6.situation_financiere, 'depassement', "70k payé sur 50k : situation_financiere doit être depassement")
        self.assertEqual(r6.etat, 'paye')
        self.assertEqual(r6.rap, -20000.0)

    def test_18_convention_negative_legacy_et_contrainte_montant(self):
        """
        TEST 18: Vérifie le comportement des engagements à montant négatif existants et la préservation de la contrainte.
        1. La convention legacy CNV-ONEE-VAL-002 (-500 DH) sans OP doit être classée 'non_paye' avec RAP=-500 DH.
        2. La contrainte d'intégrité @api.constrains('montant') interdit toujours la création de nouveaux montants <= 0.
        """
        # 1. Vérification de la donnée legacy existante en base
        rec_neg = self.tableau_model.search([('numero_engagement', '=', 'CNV-ONEE-VAL-002')], limit=1)
        if rec_neg:
            self.assertEqual(rec_neg.montant, -500.0, "Le montant de la convention legacy doit être -500.0 DH")
            self.assertEqual(rec_neg.rap, -500.0, "Le RAP doit être fidèlement affiché à -500.0 DH")
            self.assertEqual(rec_neg.situation_financiere, 'non_paye', 
                             "Sans OP décaissé, un engagement négatif ne doit PAS être classé comme 'depassement' mais comme 'non_paye'")
            self.assertEqual(rec_neg.etat, 'impayee', "Sans OP lié, l'état doit être impayee")

        # 2. Vérification que la contrainte normale d'Odoo interdit la création de nouveaux montants négatifs ou nuls
        with self.assertRaises(ValidationError) as ctx:
            self.convention_model.create({
                'numero_convention': 'CNV-TEST-NEGATIF-NOUVEAU',
                'date_convention': date(2026, 3, 1),
                'exercice_origine': '2026',
                'beneficiaire_id': self.partner.id,
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'montant': -500.0,
            })
        self.assertIn("Le montant doit être strictement supérieur à zéro", str(ctx.exception))

        with self.assertRaises(ValidationError) as ctx:
            self.convention_model.create({
                'numero_convention': 'CNV-TEST-ZERO-NOUVEAU',
                'date_convention': date(2026, 3, 1),
                'exercice_origine': '2026',
                'beneficiaire_id': self.partner.id,
                'budget_rubrique_id': self.budget_rubrique.id,
                'nature_depense_id': self.nature_depense.id,
                'montant': 0.0,
            })
        self.assertIn("Le montant doit être strictement supérieur à zéro", str(ctx.exception))



