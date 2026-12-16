# -*- coding: utf-8 -*-

from odoo import models, fields, tools


class TableauEngagementConsolide(models.Model):
    _name = 'tableau.engagement.consolide'
    _description = "Tableau d'Engagement Consolidé"
    _auto = False
    _order = 'date_engagement desc, id desc'

    # =========================
    # 16 Colonnes Officielles (FR-ENG-002)
    # =========================

    numero_op = fields.Char(string="N° OP", readonly=True)
    exercice_origine = fields.Char(string="Exercice d'origine", readonly=True)
    rubrique = fields.Char(string="Rubrique", readonly=True)
    rap = fields.Monetary(string="RAP", currency_field='currency_id', readonly=True)
    nature_depense_id = fields.Many2one('nature.depense', string="Nature Dépense", readonly=True)
    intitule_rubrique = fields.Char(string="Intitulé Rubrique", readonly=True)
    libelle = fields.Char(string="Libellé", readonly=True)
    mode_engagement = fields.Selection([
        ('avis_achat', "Avis d'achat"),
        ('depense_urgence', "Dépense urgente"),
        ('convention', "Convention"),
        ('marche', "Marché public"),
    ], string="Mode d'engagement", readonly=True)
    numero_engagement = fields.Char(string="N° BC/Convention/Marché", readonly=True)
    date_engagement = fields.Date(string="Date engagement", readonly=True)
    numero_facture = fields.Char(string="N° Facture", readonly=True)
    etat = fields.Selection([
        ('paye', "Payé"),
        ('en_cours', "En cours"),
        ('impayee', "Impayée"),
    ], string="État", readonly=True)
    reference_paiement = fields.Char(string="Référence de paiement", readonly=True)
    date_paiement = fields.Date(string="Date de paiement", readonly=True)
    montant = fields.Monetary(string="Montant", currency_field='currency_id', readonly=True)
    date_decaissement = fields.Date(string="Date décaissement", readonly=True)
    situation_financiere = fields.Selection([
        ('solde', "Soldé"),
        ('partiellement_paye', "Partiellement payé"),
        ('non_paye', "Non payé"),
        ('depassement', "Dépassement"),
    ], string="Situation financière", readonly=True)

    # =========================
    # Champs Relationnels & Techniques
    # =========================

    op_id = fields.Many2one('ordre.paiement', string="Ordre de Paiement", readonly=True)
    op_count = fields.Integer(string="Nombre d'OP", readonly=True)
    beneficiaire_id = fields.Many2one('res.partner', string="Bénéficiaire / Titulaire", readonly=True)
    currency_id = fields.Many2one('res.currency', string="Devise", readonly=True)
    source_id = fields.Integer(string="ID Source", readonly=True)

    def action_open_export_wizard(self):
        """Ouvre l'assistant d'exportation pour la sélection courante ou l'ensemble des données."""
        return {
            'name': "Exporter le Tableau d'Engagement",
            'type': 'ir.actions.act_window',
            'res_model': 'tableau.engagement.export.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'active_ids': self.ids,
                'active_model': self._name,
            }
        }

    def action_print_pdf(self):
        """Déclenche l'impression directe du rapport PDF pour les enregistrements sélectionnés."""
        records = self if self else self.search([])
        return self.env.ref('ordre_paiement.action_report_tableau_engagement_consolide').report_action(records)

    def action_view_ordres_paiement(self):
        """Ouvre les Ordres de Paiement rattachés à cet engagement consolidé."""
        self.ensure_one()
        domain = []
        if self.mode_engagement == 'avis_achat':
            domain = [('avis_achat_id', '=', self.source_id)]
        elif self.mode_engagement == 'depense_urgence':
            domain = [('reference_engagement', '=', self.numero_engagement)]
        elif self.mode_engagement == 'convention':
            domain = [('convention_id', '=', self.source_id)]
        elif self.mode_engagement == 'marche':
            domain = ['|', ('marche_id', '=', self.source_id), ('marche_echeance_id.marche_id', '=', self.source_id)]

        return {
            'name': f"Ordres de Paiement - {self.numero_engagement or ''}",
            'type': 'ir.actions.act_window',
            'res_model': 'ordre.paiement',
            'view_mode': 'list,form',
            'domain': domain,
            'context': {'default_exercice_origine': self.exercice_origine},
        }

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(f"""
            CREATE OR REPLACE VIEW {self._table} AS (
                -- 1. AVIS D'ACHAT (1 ligne par avis d'achat)
                SELECT
                    10000000 + a.id AS id,
                    COALESCE(op_agg.numero_op, a.op_numero) AS numero_op,
                    COALESCE(op_agg.exercice_origine, a.annee_budgetaire, '2026') AS exercice_origine,
                    COALESCE(br.rubrique_code, a.rubrique_code) AS rubrique,
                    CASE
                        WHEN COALESCE(op_agg.op_count, 0) > 0 THEN
                            COALESCE(a.montant, op_agg.montant_chiffre, 0.0) - COALESCE(op_agg.montant_paye, 0.0)
                        WHEN a.date_paiement IS NOT NULL THEN
                            0.0
                        ELSE
                            COALESCE(a.montant, 0.0)
                    END AS rap,
                    a.nature_depense_id AS nature_depense_id,
                    COALESCE(br.intitule_rubrique, a.intitule_rubrique) AS intitule_rubrique,
                    COALESCE(a.objet, p.name) AS libelle,
                    'avis_achat'::varchar AS mode_engagement,
                    COALESCE(a.bc_numero, a.numero_avis) AS numero_engagement,
                    COALESCE(a.date_bc, a.date_avis) AS date_engagement,
                    COALESCE(op_agg.numero_facture, a.facture_numero) AS numero_facture,
                    CASE 
                        WHEN op_agg.etat IS NOT NULL THEN op_agg.etat
                        WHEN a.date_paiement IS NOT NULL THEN 'paye'
                        ELSE 'impayee'
                    END::varchar AS etat,
                    CASE
                        WHEN COALESCE(op_agg.montant_paye, 0.0) > COALESCE(a.montant, op_agg.montant_chiffre, 0.0) AND COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'depassement'
                        WHEN (CASE WHEN COALESCE(op_agg.op_count, 0) > 0 THEN COALESCE(a.montant, op_agg.montant_chiffre, 0.0) - COALESCE(op_agg.montant_paye, 0.0) WHEN a.date_paiement IS NOT NULL THEN 0.0 ELSE COALESCE(a.montant, 0.0) END) = 0.0 AND (COALESCE(op_agg.montant_paye, 0.0) > 0.0 OR a.date_paiement IS NOT NULL) THEN 'solde'
                        WHEN COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'partiellement_paye'
                        ELSE 'non_paye'
                    END::varchar AS situation_financiere,
                    COALESCE(op_agg.reference_paiement, a.lv_numero) AS reference_paiement,
                    COALESCE(op_agg.date_paiement, a.date_paiement) AS date_paiement,
                    COALESCE(a.montant, op_agg.montant_chiffre, 0.0) AS montant,
                    a.date_decaissement AS date_decaissement,
                    a.fournisseur_id AS beneficiaire_id,
                    a.currency_id AS currency_id,
                    a.id AS source_id,
                    op_agg.op_id AS op_id,
                    COALESCE(op_agg.op_count, 0) AS op_count
                FROM avis_achat a
                LEFT JOIN res_partner p ON p.id = a.fournisseur_id
                LEFT JOIN budget_rubrique br ON (
                    br.annee_budgetaire = a.annee_budgetaire 
                    AND br.budget_abreviation = a.budget_abreviation 
                    AND br.article_code = a.article_code 
                    AND br.paragraphe_code = a.paragraphe_code 
                    AND br.rubrique_code = a.rubrique_code
                )
                LEFT JOIN (
                    SELECT 
                        op.avis_achat_id,
                        STRING_AGG(DISTINCT op.numero_op, ', ' ORDER BY op.numero_op) AS numero_op,
                        MAX(op.exercice_origine) AS exercice_origine,
                        MAX(op.montant_chiffre) AS montant_chiffre,
                        SUM(CASE WHEN op.state = 'paid' THEN op.montant_chiffre ELSE 0.0 END) AS montant_paye,
                        STRING_AGG(DISTINCT op.facture_numero, ', ') AS numero_facture,
                        STRING_AGG(DISTINCT COALESCE(op.cheque_numero, op.ov_numero, op.pvr_numero), ', ') AS reference_paiement,
                        MAX(COALESCE(op.cheque_date, op.ov_date, op.pvr_date)) AS date_paiement,
                        CASE 
                            WHEN BOOL_AND(op.state = 'paid') AND COUNT(op.id) > 0 THEN 'paye'
                            WHEN BOOL_OR(op.state IN ('paid', 'draft', 'submitted', 'approved_1', 'approved_2')) THEN 'en_cours'
                            ELSE 'impayee'
                        END AS etat,
                        CASE WHEN COUNT(op.id) = 1 THEN MAX(op.id) ELSE NULL END AS op_id,
                        COUNT(op.id) AS op_count
                    FROM ordre_paiement op
                    WHERE op.state != 'cancel' AND op.avis_achat_id IS NOT NULL
                    GROUP BY op.avis_achat_id
                ) op_agg ON op_agg.avis_achat_id = a.id

                UNION ALL

                -- 2. DÉPENSES URGENTES (1 ligne par dépense urgente active)
                SELECT
                    20000000 + du.id AS id,
                    op_agg.numero_op AS numero_op,
                    du.exercice_origine AS exercice_origine,
                    br.rubrique_code AS rubrique,
                    (COALESCE(du.montant, 0.0) - COALESCE(op_agg.montant_paye, 0.0)) AS rap,
                    du.nature_depense_id AS nature_depense_id,
                    br.intitule_rubrique AS intitule_rubrique,
                    p.name AS libelle,
                    'depense_urgence'::varchar AS mode_engagement,
                    du.numero_bc AS numero_engagement,
                    du.date_bc AS date_engagement,
                    op_agg.numero_facture AS numero_facture,
                    CASE 
                        WHEN op_agg.etat IS NOT NULL THEN op_agg.etat
                        WHEN du.state = 'confirmed' THEN 'en_cours'
                        ELSE 'impayee'
                    END::varchar AS etat,
                    CASE
                        WHEN COALESCE(op_agg.montant_paye, 0.0) > COALESCE(du.montant, 0.0) AND COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'depassement'
                        WHEN (COALESCE(du.montant, 0.0) - COALESCE(op_agg.montant_paye, 0.0)) = 0.0 AND COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'solde'
                        WHEN COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'partiellement_paye'
                        ELSE 'non_paye'
                    END::varchar AS situation_financiere,
                    op_agg.reference_paiement AS reference_paiement,
                    op_agg.date_paiement AS date_paiement,
                    du.montant AS montant,
                    CAST(NULL AS date) AS date_decaissement,
                    du.beneficiaire_id AS beneficiaire_id,
                    du.currency_id AS currency_id,
                    du.id AS source_id,
                    op_agg.op_id AS op_id,
                    COALESCE(op_agg.op_count, 0) AS op_count
                FROM depense_urgence du
                LEFT JOIN res_partner p ON p.id = du.beneficiaire_id
                LEFT JOIN budget_rubrique br ON br.id = du.budget_rubrique_id
                LEFT JOIN (
                    SELECT 
                        op.reference_engagement,
                        STRING_AGG(DISTINCT op.numero_op, ', ' ORDER BY op.numero_op) AS numero_op,
                        MAX(op.exercice_origine) AS exercice_origine,
                        SUM(CASE WHEN op.state = 'paid' THEN op.montant_chiffre ELSE 0.0 END) AS montant_paye,
                        STRING_AGG(DISTINCT op.facture_numero, ', ') AS numero_facture,
                        STRING_AGG(DISTINCT COALESCE(op.cheque_numero, op.ov_numero, op.pvr_numero), ', ') AS reference_paiement,
                        MAX(COALESCE(op.cheque_date, op.ov_date, op.pvr_date)) AS date_paiement,
                        CASE 
                            WHEN BOOL_AND(op.state = 'paid') AND COUNT(op.id) > 0 THEN 'paye'
                            WHEN BOOL_OR(op.state IN ('paid', 'draft', 'submitted', 'approved_1', 'approved_2')) THEN 'en_cours'
                            ELSE 'impayee'
                        END AS etat,
                        CASE WHEN COUNT(op.id) = 1 THEN MAX(op.id) ELSE NULL END AS op_id,
                        COUNT(op.id) AS op_count
                    FROM ordre_paiement op
                    WHERE op.state != 'cancel' AND op.reference_engagement IS NOT NULL
                    GROUP BY op.reference_engagement
                ) op_agg ON op_agg.reference_engagement = du.numero_bc
                WHERE du.active = true

                UNION ALL

                -- 3. CONVENTIONS D'ENGAGEMENT (1 ligne par convention active)
                SELECT
                    30000000 + c.id AS id,
                    op_agg.numero_op AS numero_op,
                    COALESCE(op_agg.exercice_origine, c.exercice_origine) AS exercice_origine,
                    br.rubrique_code AS rubrique,
                    (COALESCE(c.montant, 0.0) - COALESCE(op_agg.montant_paye, 0.0)) AS rap,
                    c.nature_depense_id AS nature_depense_id,
                    br.intitule_rubrique AS intitule_rubrique,
                    p.name AS libelle,
                    'convention'::varchar AS mode_engagement,
                    c.numero_convention AS numero_engagement,
                    c.date_convention AS date_engagement,
                    op_agg.numero_facture AS numero_facture,
                    COALESCE(op_agg.etat, 'impayee')::varchar AS etat,
                    CASE
                        WHEN COALESCE(op_agg.montant_paye, 0.0) > COALESCE(c.montant, 0.0) AND COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'depassement'
                        WHEN (COALESCE(c.montant, 0.0) - COALESCE(op_agg.montant_paye, 0.0)) = 0.0 AND COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'solde'
                        WHEN COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'partiellement_paye'
                        ELSE 'non_paye'
                    END::varchar AS situation_financiere,
                    op_agg.reference_paiement AS reference_paiement,
                    op_agg.date_paiement AS date_paiement,
                    c.montant AS montant,
                    CAST(NULL AS date) AS date_decaissement,
                    c.beneficiaire_id AS beneficiaire_id,
                    c.currency_id AS currency_id,
                    c.id AS source_id,
                    op_agg.op_id AS op_id,
                    COALESCE(op_agg.op_count, 0) AS op_count
                FROM convention_engagement c
                LEFT JOIN res_partner p ON p.id = c.beneficiaire_id
                LEFT JOIN budget_rubrique br ON br.id = c.budget_rubrique_id
                LEFT JOIN (
                    SELECT 
                        op.convention_id,
                        STRING_AGG(DISTINCT op.numero_op, ', ' ORDER BY op.numero_op) AS numero_op,
                        MAX(op.exercice_origine) AS exercice_origine,
                        SUM(CASE WHEN op.state = 'paid' THEN op.montant_chiffre ELSE 0.0 END) AS montant_paye,
                        STRING_AGG(DISTINCT op.facture_numero, ', ') AS numero_facture,
                        STRING_AGG(DISTINCT COALESCE(op.cheque_numero, op.ov_numero, op.pvr_numero), ', ') AS reference_paiement,
                        MAX(COALESCE(op.cheque_date, op.ov_date, op.pvr_date)) AS date_paiement,
                        CASE 
                            WHEN BOOL_AND(op.state = 'paid') AND COUNT(op.id) > 0 THEN 'paye'
                            WHEN BOOL_OR(op.state IN ('paid', 'draft', 'submitted', 'approved_1', 'approved_2')) THEN 'en_cours'
                            ELSE 'impayee'
                        END AS etat,
                        CASE WHEN COUNT(op.id) = 1 THEN MAX(op.id) ELSE NULL END AS op_id,
                        COUNT(op.id) AS op_count
                    FROM ordre_paiement op
                    WHERE op.state != 'cancel' AND op.convention_id IS NOT NULL
                    GROUP BY op.convention_id
                ) op_agg ON op_agg.convention_id = c.id
                WHERE c.active = true

                UNION ALL

                -- 4. MARCHÉS PUBLICS (1 ligne par marché actif, montant annuel pour le RAP selon décision 2)
                SELECT
                    40000000 + m.id AS id,
                    op_agg.numero_op AS numero_op,
                    COALESCE(op_agg.exercice_origine, m.exercice_origine) AS exercice_origine,
                    br.rubrique_code AS rubrique,
                    (COALESCE(m.montant_annuel, 0.0) - COALESCE(op_agg.montant_paye, 0.0)) AS rap,
                    m.nature_depense_id AS nature_depense_id,
                    br.intitule_rubrique AS intitule_rubrique,
                    p.name AS libelle,
                    'marche'::varchar AS mode_engagement,
                    m.numero_marche AS numero_engagement,
                    m.date_marche AS date_engagement,
                    op_agg.numero_facture AS numero_facture,
                    COALESCE(op_agg.etat, 'impayee')::varchar AS etat,
                    CASE
                        WHEN COALESCE(op_agg.montant_paye, 0.0) > COALESCE(m.montant_annuel, 0.0) AND COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'depassement'
                        WHEN (COALESCE(m.montant_annuel, 0.0) - COALESCE(op_agg.montant_paye, 0.0)) = 0.0 AND COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'solde'
                        WHEN COALESCE(op_agg.montant_paye, 0.0) > 0.0 THEN 'partiellement_paye'
                        ELSE 'non_paye'
                    END::varchar AS situation_financiere,
                    op_agg.reference_paiement AS reference_paiement,
                    op_agg.date_paiement AS date_paiement,
                    m.montant_mensuel AS montant,
                    CAST(NULL AS date) AS date_decaissement,
                    m.beneficiaire_id AS beneficiaire_id,
                    m.currency_id AS currency_id,
                    m.id AS source_id,
                    op_agg.op_id AS op_id,
                    COALESCE(op_agg.op_count, 0) AS op_count
                FROM marche_engagement m
                LEFT JOIN res_partner p ON p.id = m.beneficiaire_id
                LEFT JOIN budget_rubrique br ON br.id = m.budget_rubrique_id
                LEFT JOIN (
                    SELECT 
                        COALESCE(op.marche_id, me.marche_id) AS marche_id,
                        STRING_AGG(DISTINCT op.numero_op, ', ' ORDER BY op.numero_op) AS numero_op,
                        MAX(op.exercice_origine) AS exercice_origine,
                        SUM(CASE WHEN op.state = 'paid' THEN op.montant_chiffre ELSE 0.0 END) AS montant_paye,
                        STRING_AGG(DISTINCT op.facture_numero, ', ') AS numero_facture,
                        STRING_AGG(DISTINCT COALESCE(op.cheque_numero, op.ov_numero, op.pvr_numero), ', ') AS reference_paiement,
                        MAX(COALESCE(op.cheque_date, op.ov_date, op.pvr_date)) AS date_paiement,
                        CASE 
                            WHEN BOOL_AND(op.state = 'paid') AND COUNT(op.id) > 0 THEN 'paye'
                            WHEN BOOL_OR(op.state IN ('paid', 'draft', 'submitted', 'approved_1', 'approved_2')) THEN 'en_cours'
                            ELSE 'impayee'
                        END AS etat,
                        CASE WHEN COUNT(op.id) = 1 THEN MAX(op.id) ELSE NULL END AS op_id,
                        COUNT(op.id) AS op_count
                    FROM ordre_paiement op
                    LEFT JOIN marche_echeance me ON me.id = op.marche_echeance_id
                    WHERE op.state != 'cancel' AND (op.marche_id IS NOT NULL OR op.marche_echeance_id IS NOT NULL)
                    GROUP BY COALESCE(op.marche_id, me.marche_id)
                ) op_agg ON op_agg.marche_id = m.id
                WHERE m.active = true
            )
        """)
