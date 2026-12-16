# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class DepenseUrgence(models.Model):
    _name = 'depense.urgence'
    _description = 'Dépense Urgente'
    _rec_name = 'numero_bc'
    _order = 'date_bc desc, id desc'

    def _get_year_selection(self):
        return [(str(year), str(year)) for year in range(2024, 2091)]

    # =========================
    # 10 Champs Spécifiés (CDC V0.1 / US-URG-001 / US-URG-002)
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

    mode_engagement = fields.Char(
        string="Mode d'engagement",
        required=True,
        default="Certificat administratif"
    )

    numero_bc = fields.Char(
        string="N° BC",
        required=True,
        index=True
    )

    date_bc = fields.Date(
        string="Date BC",
        required=True
    )

    montant = fields.Monetary(
        string="Montant",
        required=True,
        currency_field='currency_id'
    )

    # =========================
    # Champs d'accompagnement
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

    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('confirmed', 'Confirmé'),
        ('cancel', 'Annulé'),
    ], string="État", default='draft', required=True)

    active = fields.Boolean(
        string="Actif",
        default=True
    )

    # =========================
    # Méthodes de calcul & Onchange
    # =========================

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
    # Validations & Normalisation
    # =========================

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('numero_bc'):
                vals['numero_bc'] = str(vals['numero_bc']).strip().upper()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('numero_bc'):
            vals['numero_bc'] = str(vals['numero_bc']).strip().upper()
        return super().write(vals)

    @api.constrains('numero_bc', 'date_bc')
    def _check_unique_numero_bc_date(self):
        for record in self:
            if record.numero_bc and record.date_bc:
                duplicate = self.search([
                    ('numero_bc', '=', record.numero_bc.strip().upper()),
                    ('date_bc', '=', record.date_bc),
                    ('id', '!=', record.id)
                ], limit=1)
                if duplicate:
                    raise ValidationError("Une dépense urgente existe déjà pour ce N° BC et cette Date BC.")

    @api.constrains('montant')
    def _check_montant(self):
        for record in self:
            if record.montant <= 0:
                raise ValidationError("Le montant doit être strictement supérieur à zéro.")

    # =========================
    # Actions Workflow
    # =========================

    def action_confirm(self):
        for record in self:
            record.state = 'confirmed'

    def action_cancel(self):
        for record in self:
            record.state = 'cancel'

    def action_draft(self):
        for record in self:
            record.state = 'draft'
