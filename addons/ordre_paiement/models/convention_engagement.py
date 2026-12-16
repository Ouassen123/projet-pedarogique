# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ConventionEngagement(models.Model):
    _name = 'convention.engagement'
    _description = "Convention d'Engagement"
    _rec_name = 'numero_convention'
    _order = 'date_convention desc, id desc'

    def _get_year_selection(self):
        return [(str(year), str(year)) for year in range(2024, 2091)]

    # =========================
    # 9 Champs Métier Spécifiés (CDC V0.1 / US-CNV-001)
    # =========================

    exercice_origine = fields.Selection(
        selection=_get_year_selection,
        string="Exercice d'origine",
        required=True
    )

    budget_rubrique_id = fields.Many2one(
        'budget.rubrique',
        string="Rubrique budgétaire",
        required=True,
        ondelete='restrict'
    )

    rap = fields.Monetary(
        string="RAP",
        currency_field='currency_id'
    )

    nature_depense_id = fields.Many2one(
        'nature.depense',
        string="Nature de dépense",
        required=True,
        ondelete='restrict'
    )

    intitule_rubrique = fields.Char(
        string="Intitulé rubrique",
        compute="_compute_rubrique_details",
        store=True,
        readonly=True
    )

    beneficiaire_id = fields.Many2one(
        'res.partner',
        string="Bénéficiaire",
        required=True,
        ondelete='restrict'
    )

    numero_convention = fields.Char(
        string="N° Convention",
        required=True,
        index=True
    )

    date_convention = fields.Date(
        string="Date Convention",
        required=True
    )

    montant = fields.Monetary(
        string="Montant",
        required=True,
        currency_field='currency_id'
    )

    # =========================
    # Champs Techniques Autorisés
    # =========================

    currency_id = fields.Many2one(
        'res.currency',
        string="Devise",
        default=lambda self: self.env.company.currency_id
    )

    code_cgnc = fields.Char(
        string="Code CGNC",
        compute="_compute_rubrique_details",
        store=True,
        readonly=True
    )

    chapitre = fields.Char(
        string="Chapitre",
        compute="_compute_rubrique_details",
        store=True,
        readonly=True
    )

    active = fields.Boolean(
        string="Actif",
        default=True
    )

    # =========================
    # Suivi d'Exécution Financière (US-CNV-002)
    # =========================

    op_ids = fields.One2many(
        'ordre.paiement',
        'convention_id',
        string="Ordres de Paiement rattachés"
    )

    montant_consomme = fields.Monetary(
        string="Montant consommé",
        compute="_compute_suivi_financier",
        store=True,
        currency_field='currency_id'
    )

    solde_restant = fields.Monetary(
        string="Solde restant",
        compute="_compute_suivi_financier",
        store=True,
        currency_field='currency_id'
    )

    # =========================
    # Méthodes de calcul & Onchange
    # =========================

    @api.depends('montant', 'op_ids.montant_chiffre', 'op_ids.state')
    def _compute_suivi_financier(self):
        VALIDATED_STATES = {'approved_1', 'approved_2', 'paid'}
        for record in self:
            ops_valides = record.op_ids.filtered(lambda op: op.state in VALIDATED_STATES)
            record.montant_consomme = sum(ops_valides.mapped('montant_chiffre'))
            record.solde_restant = (record.montant or 0.0) - record.montant_consomme


    @api.depends('budget_rubrique_id')
    def _compute_rubrique_details(self):
        for record in self:
            if record.budget_rubrique_id:
                record.intitule_rubrique = record.budget_rubrique_id.intitule_rubrique
                record.code_cgnc = record.budget_rubrique_id.code_cgnc
                record.chapitre = record.budget_rubrique_id.chapitre_numero
            else:
                record.intitule_rubrique = False
                record.code_cgnc = False
                record.chapitre = False

    @api.onchange('budget_rubrique_id')
    def _onchange_budget_rubrique_id(self):
        if self.budget_rubrique_id:
            self.intitule_rubrique = self.budget_rubrique_id.intitule_rubrique
            self.code_cgnc = self.budget_rubrique_id.code_cgnc
            self.chapitre = self.budget_rubrique_id.chapitre_numero
        else:
            self.intitule_rubrique = False
            self.code_cgnc = False
            self.chapitre = False

    # =========================
    # Normalisation & Validations
    # =========================

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('numero_convention'):
                vals['numero_convention'] = str(vals['numero_convention']).strip()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('numero_convention'):
            vals['numero_convention'] = str(vals['numero_convention']).strip()
        return super().write(vals)

    @api.constrains('numero_convention', 'date_convention')
    def _check_unique_numero_convention_date(self):
        for record in self:
            if record.numero_convention and record.date_convention:
                duplicate = self.search([
                    ('numero_convention', '=', record.numero_convention.strip()),
                    ('date_convention', '=', record.date_convention),
                    ('id', '!=', record.id)
                ], limit=1)
                if duplicate:
                    raise ValidationError("Une convention existe déjà pour ce N° Convention et cette Date Convention.")

    @api.constrains('montant')
    def _check_montant(self):
        for record in self:
            if record.montant <= 0:
                raise ValidationError("Le montant doit être strictement supérieur à zéro.")
