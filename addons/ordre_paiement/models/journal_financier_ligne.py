# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class JournalFinancierLigne(models.Model):
    _name = 'journal.financier.ligne'
    _description = "Ligne du Journal Financier"
    _order = 'date_operation asc, sequence asc, id asc'

    # =========================================================================
    # 19 COLONNES OFFICIELLES DU JOURNAL (A à S) — FR-JRN-001
    # =========================================================================

    # Col A : N° OP ou référence d'ordre
    numero_op = fields.Char(string="N° OP / Réf. Opération", index=True)

    # Col B : N° Compte / Rubrique
    compte_numero = fields.Char(string="N° Compte / Rubrique")

    # Col C : Nature / Intitulé Rubrique
    nature_rubrique = fields.Char(string="Nature / Intitulé Rubrique")

    # Col D : Année d'origine
    annee_origine = fields.Char(string="Année d'origine")

    # Col E : Colonne libre 1
    colonne_libre = fields.Char(string="Colonne 1")

    # Col F : Libellé / Bénéficiaire ou désignation de l'opération
    libelle = fields.Char(string="Bénéficiaire / Désignation", required=True)

    # Col G : N° Avis d'achat
    avis_achat_numero = fields.Char(string="N° Avis d'achat")

    # Col H : Date Avis d'achat
    avis_achat_date = fields.Date(string="Date Avis d'achat")

    # Col I : Date PV Nomination
    date_pv_nomination = fields.Date(string="Date PV Nomination")

    # Col J : Date PV Ouverture / Réception
    date_pv_ouverture = fields.Date(string="Date PV Ouverture")

    # Col K : Date BC / Engagement
    date_bc = fields.Date(string="Date BC / Engagement")

    # Col L : N° BC / Marché / Convention
    numero_bc = fields.Char(string="N° BC / Marché / Convention")

    # Col M : N° Facture
    numero_facture = fields.Char(string="N° Facture")

    # Col N : Référence de paiement
    reference_paiement = fields.Char(string="Référence Paiement")

    # Col O : Date de l'opération
    date_operation = fields.Date(
        string="Date Opération",
        required=True,
        default=fields.Date.context_today,
        index=True
    )

    # Col P : Montant Recette
    montant_recette = fields.Monetary(
        string="Recettes (DH)",
        currency_field='currency_id',
        default=0.0
    )

    # Col Q : Montant Dépense
    montant_depense = fields.Monetary(
        string="Dépenses (DH)",
        currency_field='currency_id',
        default=0.0
    )

    # Col R : Solde Cumulé Continu (Calculé par compte financier)
    solde_cumule = fields.Monetary(
        string="Solde Cumulé (DH)",
        currency_field='currency_id',
        compute="_compute_solde_cumule",
        store=True
    )

    # Col S : Date de décaissement effectif
    date_decaissement = fields.Date(string="Date Décaissement")

    # =========================================================================
    # CHAMPS DE GESTION & TECHNIQUES
    # =========================================================================

    sequence = fields.Integer(string="Séquence", default=10, index=True)

    compte_financier = fields.Selection([
        ('subvention_exploitation', "Subventions d'exploitation"),
        ('fonds_propres', "Fonds propres"),
    ], string="Compte Financier", required=True, default='subvention_exploitation', index=True)

    type_ecriture = fields.Selection([
        ('ouverture', "Solde d'ouverture N-1"),
        ('depense_op', "Dépense OP"),
        ('recette', "Recette"),
        ('virement_interne', "Virement interne"),
        ('divers', "Opération diverse"),
    ], string="Type d'écriture", default='divers', required=True)

    op_id = fields.Many2one('ordre.paiement', string="Ordre de Paiement", ondelete='set null')

    currency_id = fields.Many2one(
        'res.currency',
        string="Devise",
        default=lambda self: self.env.company.currency_id
    )

    active = fields.Boolean(string="Actif", default=True)

    # =========================================================================
    # RÈGLES D'OUVERTURE DE TRÉSORERIE (US-JRN-002 / FR-JRN-002)
    # =========================================================================

    @api.onchange('type_ecriture', 'date_operation')
    def _onchange_type_ecriture_ouverture(self):
        """Initialise la ligne d'ouverture avec sequence=0, montant_depense=0 et libellé officiel."""
        if self.type_ecriture == 'ouverture':
            self.sequence = 0
            self.montant_depense = 0.0
            if self.date_operation and (not self.libelle or self.libelle.startswith("Disponible au 31/12/")):
                self.libelle = f"Disponible au 31/12/{self.date_operation.year - 1}"

    @api.constrains('type_ecriture', 'compte_financier', 'date_operation', 'active')
    def _check_unique_ouverture_par_exercice(self):
        """Garantit l'unicité stricte de la ligne d'ouverture par compte financier et par exercice."""
        for record in self:
            if record.type_ecriture == 'ouverture' and record.date_operation and record.active:
                exercice_year = record.date_operation.year
                existing = self.search([
                    ('id', '!=', record.id),
                    ('type_ecriture', '=', 'ouverture'),
                    ('compte_financier', '=', record.compte_financier),
                    ('active', '=', True),
                ])
                if any(other.date_operation and other.date_operation.year == exercice_year for other in existing):
                    compte_label = dict(self._fields['compte_financier'].selection).get(
                        record.compte_financier, record.compte_financier
                    )
                    raise ValidationError(
                        f"Une ligne d'ouverture existe déjà pour le compte '{compte_label}' "
                        f"et l'exercice {exercice_year}."
                    )

    # =========================================================================
    # RÈGLES DE SAISIE MANUELLE & COHÉRENCE (US-JRN-004)
    # =========================================================================

    @api.onchange('type_ecriture')
    def _onchange_type_ecriture_montants(self):
        """Ajuste les montants selon le type d'écriture sélectionné."""
        if self.type_ecriture in ('recette', 'ouverture'):
            self.montant_depense = 0.0
        elif self.type_ecriture in ('depense_op', 'divers'):
            self.montant_recette = 0.0

    @api.onchange('montant_recette')
    def _onchange_montant_recette(self):
        """Réinitialise la dépense si une recette est saisie."""
        if self.montant_recette and self.montant_recette > 0:
            self.montant_depense = 0.0

    @api.onchange('montant_depense')
    def _onchange_montant_depense(self):
        """Réinitialise la recette si une dépense est saisie."""
        if self.montant_depense and self.montant_depense > 0:
            self.montant_recette = 0.0

    @api.constrains('montant_recette', 'montant_depense', 'type_ecriture')
    def _check_montants_coherence(self):
        """Valide la cohérence des montants : stricte positivité et exclusivité Recette vs Dépense."""
        for record in self:
            if record.montant_recette < 0 or record.montant_depense < 0:
                raise ValidationError("Les montants de recette et de dépense doivent être strictement positifs ou nuls.")
            if record.montant_recette > 0 and record.montant_depense > 0:
                raise ValidationError(
                    "Une écriture ne peut pas comporter simultanément un montant en Recette et en Dépense. "
                    "Veuillez renseigner uniquement la colonne appropriée."
                )
            if record.type_ecriture in ('recette', 'ouverture') and record.montant_depense > 0:
                raise ValidationError("Une écriture de type Recette ou Ouverture ne peut pas comporter de montant en Dépense.")
            if record.type_ecriture == 'depense_op' and record.montant_recette > 0:
                raise ValidationError("Une écriture de type Dépense OP ne peut pas comporter de montant en Recette.")

    # =========================================================================
    # CALCUL DU SOLDE CONTINU PAR COMPTE FINANCIER
    # =========================================================================

    @api.depends('date_operation', 'sequence', 'compte_financier', 'montant_recette', 'montant_depense')
    def _compute_solde_cumule(self):
        """
        Calcule le solde cumulé de façon continue et déterministe pour chaque compte financier.
        Formule : Solde_i = Solde_{i-1} + Recette_i - Dépense_i
        """
        comptes_concernes = set(self.mapped('compte_financier')) or {'subvention_exploitation', 'fonds_propres'}
        for compte in comptes_concernes:
            if not compte:
                continue
            all_lignes = self.search([
                ('compte_financier', '=', compte),
                ('active', '=', True)
            ], order='date_operation asc, sequence asc, id asc')
            running_balance = 0.0
            for ligne in all_lignes:
                running_balance += (ligne.montant_recette or 0.0) - (ligne.montant_depense or 0.0)
                ligne.solde_cumule = running_balance

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('type_ecriture') == 'ouverture':
                if 'sequence' not in vals or vals.get('sequence') == 10:
                    vals['sequence'] = 0
                vals['montant_depense'] = 0.0
        records = super().create(vals_list)
        records._recompute_comptes_soldes()
        return records

    def write(self, vals):
        if vals.get('type_ecriture') == 'ouverture':
            if 'sequence' not in vals:
                vals['sequence'] = 0
            vals['montant_depense'] = 0.0
        res = super().write(vals)
        if any(f in vals for f in ('date_operation', 'sequence', 'compte_financier', 'montant_recette', 'montant_depense', 'active')):
            self._recompute_comptes_soldes()
        return res

    def unlink(self):
        comptes = set(self.mapped('compte_financier'))
        res = super().unlink()
        for compte in comptes:
            if compte:
                all_lignes = self.search([
                    ('compte_financier', '=', compte),
                    ('active', '=', True)
                ], order='date_operation asc, sequence asc, id asc')
                running_balance = 0.0
                for ligne in all_lignes:
                    running_balance += (ligne.montant_recette or 0.0) - (ligne.montant_depense or 0.0)
                    ligne.solde_cumule = running_balance
        return res

    def _recompute_comptes_soldes(self):
        """Force le recalcul ordonné du solde cumulé pour les comptes des enregistrements courants."""
        comptes = set(self.mapped('compte_financier')) or {'subvention_exploitation', 'fonds_propres'}
        for compte in comptes:
            if not compte:
                continue
            all_lignes = self.search([
                ('compte_financier', '=', compte),
                ('active', '=', True)
            ], order='date_operation asc, sequence asc, id asc')
            running_balance = 0.0
            for ligne in all_lignes:
                running_balance += (ligne.montant_recette or 0.0) - (ligne.montant_depense or 0.0)
                ligne.solde_cumule = running_balance
