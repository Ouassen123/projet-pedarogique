# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class MarcheEcheance(models.Model):
    _name = 'marche.echeance'
    _description = "Échéance Mensuelle de Marché"
    _order = 'marche_id, sequence asc, date_echeance asc, id asc'

    marche_id = fields.Many2one(
        'marche.engagement',
        string="Marché",
        required=True,
        ondelete='cascade',
        index=True
    )

    sequence = fields.Integer(
        string="N°",
        default=1
    )

    date_echeance = fields.Date(
        string="Date d'échéance",
        required=True
    )

    exercice = fields.Char(
        string="Exercice",
        compute="_compute_periode",
        store=True,
        readonly=True
    )

    mois = fields.Selection([
        ('01', 'Janvier'),
        ('02', 'Février'),
        ('03', 'Mars'),
        ('04', 'Avril'),
        ('05', 'Mai'),
        ('06', 'Juin'),
        ('07', 'Juillet'),
        ('08', 'Août'),
        ('09', 'Septembre'),
        ('10', 'Octobre'),
        ('11', 'Novembre'),
        ('12', 'Décembre'),
    ], string="Mois", compute="_compute_periode", store=True, readonly=True)

    currency_id = fields.Many2one(
        'res.currency',
        string="Devise",
        related='marche_id.currency_id',
        store=True,
        readonly=True
    )

    montant_prevu = fields.Monetary(
        string="Montant prévu",
        required=True,
        currency_field='currency_id'
    )

    op_ids = fields.One2many(
        'ordre.paiement',
        'marche_echeance_id',
        string="Ordres de Paiement"
    )

    montant_paye = fields.Monetary(
        string="Montant payé",
        compute="_compute_montant_paye",
        store=True,
        currency_field='currency_id'
    )

    solde = fields.Monetary(
        string="Solde",
        compute="_compute_solde",
        store=True,
        currency_field='currency_id'
    )

    state = fields.Selection([
        ('pending', 'En attente'),
        ('partial', 'Partiellement payé'),
        ('paid', 'Payé'),
    ], string="État", compute="_compute_state", store=True, default='pending')

    @api.depends('date_echeance')
    def _compute_periode(self):
        for record in self:
            if record.date_echeance:
                record.exercice = str(record.date_echeance.year)
                record.mois = f"{record.date_echeance.month:02d}"
            else:
                record.exercice = False
                record.mois = False

    @api.depends('op_ids.montant_chiffre', 'op_ids.state')
    def _compute_montant_paye(self):
        for record in self:
            ops_valides = record.op_ids.filtered(lambda op: op.state in ('approved_1', 'approved_2', 'paid'))
            record.montant_paye = sum(ops_valides.mapped('montant_chiffre'))

    @api.depends('montant_prevu', 'montant_paye')
    def _compute_solde(self):
        for record in self:
            prevu = record.montant_prevu or 0.0
            paye = record.montant_paye or 0.0
            record.solde = prevu - paye

    @api.depends('montant_prevu', 'montant_paye')
    def _compute_state(self):
        for record in self:
            prevu = record.montant_prevu or 0.0
            paye = record.montant_paye or 0.0
            if paye <= 0.0:
                record.state = 'pending'
            elif 0.0 < paye < prevu:
                record.state = 'partial'
            else:
                record.state = 'paid'

    @api.constrains('montant_prevu')
    def _check_montant_prevu(self):
        for record in self:
            if record.montant_prevu <= 0:
                raise ValidationError("Le montant prévu de l'échéance doit être strictement supérieur à zéro.")
