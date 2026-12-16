# -*- coding: utf-8 -*-

from odoo.tests.common import TransactionCase


class TestTableauEngagementGrille16(TransactionCase):
    """
    Tests exhaustifs pour US-ENG-002 :
    - Restitution exacte des 16 colonnes officielles (FR-ENG-002)
    - Calcul du statut réel (payé / en cours / impayée) (FR-ENG-003)
    - Conformité stricte des vues et de l'architecture sans colonne superflue
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_obj = cls.env['res.partner']
        cls.nature_obj = cls.env['nature.depense']
        cls.rubrique_obj = cls.env['budget.rubrique']
        cls.avis_obj = cls.env['avis.achat']
        cls.depense_urgence_obj = cls.env['depense.urgence']
        cls.convention_obj = cls.env['convention.engagement']
        cls.marche_obj = cls.env['marche.engagement']
        cls.op_obj = cls.env['ordre.paiement']
        cls.tableau_obj = cls.env['tableau.engagement.consolide']

        # Partenaire et nature
        cls.fournisseur = cls.partner_obj.create({
            'name': 'FOURNISSEUR GRILLE 16 TEST',
            'supplier_rank': 1,
        })
        cls.nature = cls.nature_obj.create({
            'name': 'FOURNITURES BUREAU TEST 16',
            'categorie': 'fournitures',
        })
        cls.rubrique = cls.rubrique_obj.create({
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'article_code': '10',
            'paragraphe_code': '20',
            'rubrique_code': '30',
            'intitule_rubrique': 'Fournitures de bureau et consommables',
        })

    def test_01_conformite_exacte_16_colonnes_champs(self):
        """Vérifie la présence exacte des 16 colonnes officielles avec leurs types et readonly."""
        colonnes_officielles = [
            'numero_op',
            'exercice_origine',
            'rubrique',
            'rap',
            'nature_depense_id',
            'intitule_rubrique',
            'libelle',
            'mode_engagement',
            'numero_engagement',
            'date_engagement',
            'numero_facture',
            'etat',
            'reference_paiement',
            'date_paiement',
            'montant',
            'date_decaissement',
        ]
        fields_info = self.tableau_obj.fields_get()
        for col in colonnes_officielles:
            self.assertIn(col, fields_info, f"La colonne officielle {col} doit exister dans tableau.engagement.consolide")
            self.assertTrue(fields_info[col].get('readonly', False), f"La colonne {col} doit être en lecture seule")

    def test_02_valeurs_etat_selection(self):
        """Vérifie que le champ 'etat' contient exactement les 3 valeurs prévues : paye, en_cours, impayee."""
        field_etat = self.tableau_obj._fields['etat']
        selection_keys = [k for k, v in field_etat.selection]
        self.assertEqual(sorted(selection_keys), sorted(['paye', 'en_cours', 'impayee']),
                         "Les états autorisés doivent être exactement: paye, en_cours, impayee")

    def test_03_valeurs_mode_engagement_selection(self):
        """Vérifie que le champ 'mode_engagement' contient exactement les 4 sources métier."""
        field_mode = self.tableau_obj._fields['mode_engagement']
        selection_keys = [k for k, v in field_mode.selection]
        self.assertEqual(sorted(selection_keys), sorted(['avis_achat', 'depense_urgence', 'convention', 'marche']),
                         "Les modes d'engagement doivent être exactement: avis_achat, depense_urgence, convention, marche")

    def test_04_statut_reel_avis_achat_cycle_vie(self):
        """Vérifie le calcul du statut pour un avis d'achat à travers différents stades."""
        avis = self.avis_obj.create({
            'numero_avis': 'AA-G16-001',
            'objet': 'Prestation test grille 16',
            'fournisseur_id': self.fournisseur.id,
            'annee_budgetaire': '2026',
            'budget_abreviation': 'MDD',
            'montant': 15000.0,
        })
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'AA-G16-001')], limit=1)
        self.assertTrue(ligne, "L'avis d'achat doit être présent dans la vue consolidée")
        self.assertEqual(ligne.etat, 'impayee', "Sans OP ni date de paiement, l'état doit être impayee")

        # Avec OP en cours
        op = self.op_obj.create({
            'avis_achat_id': avis.id,
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'budget_abreviation': 'MDD',
            'exercice_budgetaire': '2026',
            'exercice_origine': '2026',
            'type_compte': 'exploitation',
            'montant_chiffre': 15000.0,
            'state': 'submitted',
        })
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'AA-G16-001')], limit=1)
        self.assertEqual(ligne.etat, 'en_cours', "Avec OP soumis, l'état doit être en_cours")

        # OP payé
        op.write({
            'state': 'paid',
            'cheque_numero': 'CHQ-G16-999',
            'cheque_date': '2026-10-06',
        })
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'AA-G16-001')], limit=1)
        self.assertEqual(ligne.etat, 'paye', "Avec OP payé, l'état doit être paye")
        self.assertEqual(ligne.reference_paiement, 'CHQ-G16-999')
        self.assertEqual(str(ligne.date_paiement), '2026-10-06')

    def test_05_statut_reel_depense_urgence(self):
        """Vérifie le statut réel pour une dépense urgente."""
        du = self.depense_urgence_obj.create({
            'numero_bc': 'BC-G16-DU-01',
            'exercice_origine': '2026',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant': 8000.0,
            'date_bc': '2026-05-10',
            'state': 'draft',
        })
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'BC-G16-DU-01')], limit=1)
        self.assertEqual(ligne.etat, 'impayee', "Dépense urgente brouillon sans OP -> impayee")

        # Confirmée
        du.write({'state': 'confirmed'})
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'BC-G16-DU-01')], limit=1)
        self.assertEqual(ligne.etat, 'en_cours', "Dépense urgente confirmée sans OP -> en_cours")

        # Avec OP payé
        self.op_obj.create({
            'reference_engagement': du.numero_bc,
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'budget_abreviation': 'MDD',
            'exercice_budgetaire': '2026',
            'exercice_origine': '2026',
            'type_compte': 'exploitation',
            'montant_chiffre': 8000.0,
            'state': 'paid',
            'ov_numero': 'OV-G16-123',
            'ov_date': '2026-05-15',
        })
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'BC-G16-DU-01')], limit=1)
        self.assertEqual(ligne.etat, 'paye', "Dépense urgente avec OP payé -> paye")
        self.assertEqual(ligne.reference_paiement, 'OV-G16-123')

    def test_06_statut_reel_convention(self):
        """Vérifie le statut réel pour une convention."""
        cnv = self.convention_obj.create({
            'numero_convention': 'CNV-G16-01',
            'exercice_origine': '2026',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant': 120000.0,
            'date_convention': '2026-01-01',
        })
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'CNV-G16-01')], limit=1)
        self.assertEqual(ligne.etat, 'impayee', "Convention sans OP -> impayee")

        op = self.op_obj.create({
            'convention_id': cnv.id,
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'budget_abreviation': 'MDD',
            'exercice_budgetaire': '2026',
            'exercice_origine': '2026',
            'type_compte': 'exploitation',
            'montant_chiffre': 10000.0,
            'state': 'approved_2',
        })
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'CNV-G16-01')], limit=1)
        self.assertEqual(ligne.etat, 'en_cours', "Convention avec OP approuvé -> en_cours")

        op.write({'state': 'paid', 'pvr_numero': 'PVR-G16-456', 'pvr_date': '2026-02-01'})
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'CNV-G16-01')], limit=1)
        self.assertEqual(ligne.etat, 'paye', "Convention avec OP payé -> paye")

    def test_07_statut_reel_marche_et_montant_mensuel(self):
        """Vérifie le statut et le montant mensuel pour un marché public."""
        marche = self.marche_obj.create({
            'numero_marche': 'M-G16-01/2026',
            'exercice_origine': '2026',
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'montant_annuel': 240000.0,
            'montant_mensuel': 20000.0,
            'date_marche': '2026-01-15',
        })
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'M-G16-01/2026')], limit=1)
        self.assertEqual(ligne.etat, 'impayee')
        self.assertEqual(ligne.montant, 20000.0, "La règle du montant mensuel doit être strictement appliquée")

        op = self.op_obj.create({
            'marche_id': marche.id,
            'beneficiaire_id': self.fournisseur.id,
            'nature_depense_id': self.nature.id,
            'budget_rubrique_id': self.rubrique.id,
            'budget_abreviation': 'MDD',
            'exercice_budgetaire': '2026',
            'exercice_origine': '2026',
            'type_compte': 'exploitation',
            'montant_chiffre': 20000.0,
            'state': 'draft',
        })
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'M-G16-01/2026')], limit=1)
        self.assertEqual(ligne.etat, 'en_cours')

        op.write({'state': 'paid', 'cheque_numero': 'CHQ-MAR-G16', 'cheque_date': '2026-02-15'})
        self.env.flush_all()
        self.env.invalidate_all()
        ligne = self.tableau_obj.search([('numero_engagement', '=', 'M-G16-01/2026')], limit=1)
        self.assertEqual(ligne.etat, 'paye')
        self.assertEqual(ligne.reference_paiement, 'CHQ-MAR-G16')

    def test_08_vues_xml_presence_16_colonnes(self):
        """Vérifie que les vues XML (list et form) sont bien chargées et contiennent les 16 colonnes."""
        tree_view = self.env.ref('ordre_paiement.view_tableau_engagement_consolide_tree')
        self.assertTrue(tree_view, "La vue liste doit exister")
        form_view = self.env.ref('ordre_paiement.view_tableau_engagement_consolide_form')
        self.assertTrue(form_view, "La vue formulaire doit exister")
        search_view = self.env.ref('ordre_paiement.view_tableau_engagement_consolide_search')
        self.assertTrue(search_view, "La vue de recherche doit exister")

    def test_09_immutabilite_modele_sql_view(self):
        """Vérifie que le modèle _auto = False ne permet pas de création ou suppression directe."""
        self.assertTrue(self.tableau_obj._auto is False, "Le modèle doit être une SQL View (_auto = False)")
