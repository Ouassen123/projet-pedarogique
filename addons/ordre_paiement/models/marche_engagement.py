# -*- coding: utf-8 -*-

from dateutil.relativedelta import relativedelta
from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class MarcheEngagement(models.Model):
    _name = 'marche.engagement'
    _description = "Marché Public d'Engagement"
    _rec_name = 'numero_marche'
    _order = 'date_marche desc, id desc'

    def _get_year_selection(self):
        return [(str(year), str(year)) for year in range(2024, 2091)]

    # =========================
    # 10 Champs Métier Spécifiés (CDC V0.1 / US-MAR-001)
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

    numero_marche = fields.Char(
        string="N° Marché",
        required=True,
        index=True
    )

    montant_annuel = fields.Monetary(
        string="Montant annuel",
        required=True,
        currency_field='currency_id'
    )

    montant_mensuel = fields.Monetary(
        string="Montant mensuel",
        required=True,
        currency_field='currency_id'
    )

    date_marche = fields.Date(
        string="Date Marché",
        required=True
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
    # Suivi Pluriannuel & Échéancier (US-MAR-002)
    # =========================

    date_debut = fields.Date(
        string="Date de début d'exécution",
        required=False
    )

    duree_mois = fields.Integer(
        string="Durée (en mois)",
        required=False
    )

    date_fin = fields.Date(
        string="Date de fin d'exécution",
        compute="_compute_date_fin",
        store=True,
        readonly=True
    )

    echeance_ids = fields.One2many(
        'marche.echeance',
        'marche_id',
        string="Échéancier"
    )

    op_ids = fields.One2many(
        'ordre.paiement',
        'marche_id',
        string="Ordres de Paiement rattachés"
    )

    nombre_echeances = fields.Integer(
        string="Nombre d'échéances",
        compute="_compute_totaux_echeances",
        store=True
    )

    total_prevu = fields.Monetary(
        string="Total prévisionnel",
        compute="_compute_totaux_echeances",
        store=True,
        currency_field='currency_id'
    )

    total_paye = fields.Monetary(
        string="Total payé",
        compute="_compute_totaux_echeances",
        store=True,
        currency_field='currency_id'
    )

    total_solde = fields.Monetary(
        string="Total solde",
        compute="_compute_totaux_echeances",
        store=True,
        currency_field='currency_id'
    )

    # =========================
    # Calculs & Déductions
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

    @api.depends('date_debut', 'duree_mois')
    def _compute_date_fin(self):
        for record in self:
            if record.date_debut and record.duree_mois and record.duree_mois > 0:
                record.date_fin = record.date_debut + relativedelta(months=record.duree_mois, days=-1)
            else:
                record.date_fin = False

    @api.depends('echeance_ids', 'echeance_ids.montant_prevu', 'echeance_ids.montant_paye', 'echeance_ids.solde', 'op_ids.montant_chiffre', 'op_ids.state')
    def _compute_totaux_echeances(self):
        for record in self:
            echeances = record.echeance_ids
            record.nombre_echeances = len(echeances)
            if echeances:
                record.total_prevu = sum(echeances.mapped('montant_prevu'))
                record.total_paye = sum(echeances.mapped('montant_paye'))
                record.total_solde = sum(echeances.mapped('solde'))
            else:
                record.total_prevu = 0.0
                ops_valides = record.op_ids.filtered(lambda op: op.state in ('approved_1', 'approved_2', 'paid'))
                record.total_paye = sum(ops_valides.mapped('montant_chiffre'))
                record.total_solde = 0.0

    # =========================
    # Actions Métier
    # =========================

    def action_generer_echeancier(self):
        self.ensure_one()
        if not self.date_debut:
            raise UserError("Veuillez renseigner la Date de début d'exécution avant de générer l'échéancier.")
        if not self.duree_mois or self.duree_mois <= 0:
            raise UserError("Veuillez renseigner une Durée (en mois) strictement positive avant de générer l'échéancier.")
        if self.echeance_ids:
            raise UserError("Un échéancier existe déjà pour ce marché. Veuillez supprimer les échéances existantes avant d'en générer de nouvelles.")

        echeances_vals = []
        for i in range(self.duree_mois):
            date_ech = self.date_debut + relativedelta(months=i)
            echeances_vals.append({
                'marche_id': self.id,
                'sequence': i + 1,
                'date_echeance': date_ech,
                'montant_prevu': self.montant_mensuel,
                'montant_paye': 0.0,
            })
        self.env['marche.echeance'].create(echeances_vals)
        return True

    # =========================
    # Normalisation & Validations
    # =========================

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('numero_marche'):
                vals['numero_marche'] = str(vals['numero_marche']).strip()
            if 'duree_mois' in vals and vals['duree_mois'] is not None and vals['duree_mois'] is not False:
                if vals['duree_mois'] <= 0:
                    raise ValidationError("La durée en mois doit être strictement supérieure à zéro.")
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('numero_marche'):
            vals['numero_marche'] = str(vals['numero_marche']).strip()
        if 'duree_mois' in vals and vals['duree_mois'] is not None and vals['duree_mois'] is not False:
            if vals['duree_mois'] <= 0:
                raise ValidationError("La durée en mois doit être strictement supérieure à zéro.")
        return super().write(vals)

    @api.constrains('numero_marche', 'date_marche')
    def _check_unique_numero_marche_date(self):
        for record in self:
            if record.numero_marche and record.date_marche:
                duplicate = self.search([
                    ('numero_marche', '=', record.numero_marche.strip()),
                    ('date_marche', '=', record.date_marche),
                    ('id', '!=', record.id)
                ], limit=1)
                if duplicate:
                    raise ValidationError("Un marché existe déjà pour ce N° Marché et cette Date Marché.")

    @api.constrains('montant_annuel', 'montant_mensuel')
    def _check_montants(self):
        for record in self:
            if record.montant_annuel <= 0:
                raise ValidationError("Le montant annuel du marché doit être strictement supérieur à zéro.")
            if record.montant_mensuel <= 0:
                raise ValidationError("Le montant mensuel du marché doit être strictement supérieur à zéro.")

    @api.constrains('duree_mois')
    def _check_duree_mois(self):
        for record in self:
            if record.duree_mois and record.duree_mois <= 0:
                raise ValidationError("La durée en mois doit être strictement supérieure à zéro.")
