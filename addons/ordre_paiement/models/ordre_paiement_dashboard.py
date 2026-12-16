# -*- coding: utf-8 -*-

from datetime import datetime, date, timedelta
from odoo import models, fields, api
from odoo.exceptions import UserError


class OrdrePaiementDashboard(models.TransientModel):
    _name = 'ordre.paiement.dashboard'
    _description = 'Tableau de Bord KPIs des Ordres de Paiement'

    def _get_year_selection(self):
        return [(str(year), str(year)) for year in range(2024, 2091)]

    name = fields.Char(string="Titre", default="Tableau de Bord KPIs")
    company_id = fields.Many2one('res.company', string="Établissement", default=lambda self: self.env.company)
    currency_id = fields.Many2one('res.currency', string="Devise", related='company_id.currency_id')

    # Filtres de Période & Critères
    periode_type = fields.Selection([
        ('all', 'Toutes les dates'),
        ('today', "Aujourd'hui"),
        ('this_week', 'Cette semaine'),
        ('this_month', 'Ce mois'),
        ('this_year', 'Cette année'),
        ('exercice', 'Par exercice budgétaire'),
        ('custom', 'Période personnalisée'),
    ], string="Période", default='all', required=True)

    exercice_budgetaire = fields.Selection(
        selection=_get_year_selection,
        string="Exercice budgétaire",
        default=lambda self: str(fields.Date.today().year)
    )

    date_debut = fields.Date(string="Date début")
    date_fin = fields.Date(string="Date fin")

    type_compte = fields.Selection([
        ('all', 'Tous les comptes'),
        ('exploitation', "Compte d'exploitation"),
        ('fond_propre', "Fond propre"),
    ], string="Type de compte", default='all', required=True)

    beneficiaire_id = fields.Many2one('res.partner', string="Bénéficiaire")

    # KPIs : Compteurs par État
    kpi_total_count = fields.Integer(string="Total OP", compute="_compute_kpis")
    kpi_draft_count = fields.Integer(string="Brouillons", compute="_compute_kpis")
    kpi_submitted_count = fields.Integer(string="Soumis", compute="_compute_kpis")
    kpi_approved_1_count = fields.Integer(string="Validés Sous-Ordonnateur", compute="_compute_kpis")
    kpi_approved_2_count = fields.Integer(string="Validés Fondé de Pouvoir", compute="_compute_kpis")
    kpi_paid_count = fields.Integer(string="Payés", compute="_compute_kpis")
    kpi_cancel_count = fields.Integer(string="Annulés", compute="_compute_kpis")

    # KPIs : Montants Cumulés
    kpi_total_brut = fields.Monetary(string="Montant Brut Total", compute="_compute_kpis", currency_field='currency_id')
    kpi_total_ras = fields.Monetary(string="Retenue Source (75%) Total", compute="_compute_kpis", currency_field='currency_id')
    kpi_total_net = fields.Monetary(string="Net à Payer Total", compute="_compute_kpis", currency_field='currency_id')

    # Utilisation budgétaire par rubrique
    rubrique_kpi_ids = fields.One2many(
        'ordre.paiement.dashboard.rubrique',
        'dashboard_id',
        string="Utilisation par Rubrique",
        compute="_compute_rubrique_kpis"
    )
    kpi_rubriques_count = fields.Integer(string="Rubriques Sollicitées", compute="_compute_rubrique_kpis")

    # Indicateurs non définis / bloqués
    kpi_delai_validation_status = fields.Char(
        string="Délai moyen de validation",
        default="NON DÉFINI DANS LES SOURCES — À NE PAS INVENTER (Horodatages des validations intermédiaires non modélisés)",
        readonly=True
    )
    kpi_taux_rejet_status = fields.Char(
        string="Taux de rejet",
        default="NON DÉFINI DANS LES SOURCES — À NE PAS INVENTER (Workflow de rejet formel US-WF-002 non implémenté)",
        readonly=True
    )

    def _get_base_domain(self):
        """Construit le domaine de recherche OP selon les filtres du dashboard."""
        domain = []
        today = fields.Date.today()

        if self.periode_type == 'today':
            domain.append(('date_op', '=', today))
        elif self.periode_type == 'this_week':
            start_week = today - timedelta(days=today.weekday())
            domain.extend([('date_op', '>=', start_week), ('date_op', '<=', today)])
        elif self.periode_type == 'this_month':
            start_month = today.replace(day=1)
            domain.extend([('date_op', '>=', start_month), ('date_op', '<=', today)])
        elif self.periode_type == 'this_year':
            start_year = today.replace(month=1, day=1)
            domain.extend([('date_op', '>=', start_year), ('date_op', '<=', today)])
        elif self.periode_type == 'exercice' and self.exercice_budgetaire:
            domain.append(('exercice_budgetaire', '=', self.exercice_budgetaire))
        elif self.periode_type == 'custom':
            if self.date_debut:
                domain.append(('date_op', '>=', self.date_debut))
            if self.date_fin:
                domain.append(('date_op', '<=', self.date_fin))

        if self.type_compte and self.type_compte != 'all':
            domain.append(('type_compte', '=', self.type_compte))
        if self.beneficiaire_id:
            domain.append(('beneficiaire_id', '=', self.beneficiaire_id.id))

        return domain

    @api.depends('periode_type', 'exercice_budgetaire', 'date_debut', 'date_fin', 'type_compte', 'beneficiaire_id')
    def _compute_kpis(self):
        op_obj = self.env['ordre.paiement']
        for record in self:
            domain = record._get_base_domain()
            ops = op_obj.search(domain)

            record.kpi_total_count = len(ops)
            record.kpi_draft_count = len(ops.filtered(lambda r: r.state == 'draft'))
            record.kpi_submitted_count = len(ops.filtered(lambda r: r.state == 'submitted'))
            record.kpi_approved_1_count = len(ops.filtered(lambda r: r.state == 'approved_1'))
            record.kpi_approved_2_count = len(ops.filtered(lambda r: r.state == 'approved_2'))
            record.kpi_paid_count = len(ops.filtered(lambda r: r.state == 'paid'))
            record.kpi_cancel_count = len(ops.filtered(lambda r: r.state == 'cancel'))

            record.kpi_total_brut = sum(ops.mapped('montant_chiffre') or [0.0])
            record.kpi_total_ras = sum(ops.mapped('ras_75') or [0.0])
            record.kpi_total_net = sum(ops.mapped('montant_a_payer') or [0.0])

    @api.depends('periode_type', 'exercice_budgetaire', 'date_debut', 'date_fin', 'type_compte', 'beneficiaire_id')
    def _compute_rubrique_kpis(self):
        op_obj = self.env['ordre.paiement']
        for record in self:
            domain = record._get_base_domain()
            ops = op_obj.search(domain)

            rubrique_map = {}
            for op in ops:
                rub_id = op.budget_rubrique_id.id if op.budget_rubrique_id else 0
                if rub_id not in rubrique_map:
                    rubrique_map[rub_id] = {
                        'dashboard_id': record.id,
                        'rubrique_id': rub_id if rub_id else False,
                        'rubrique_code': op.budget_rubrique_id.rubrique_code if op.budget_rubrique_id else (op.rubrique_code or 'Non assignée'),
                        'intitule_rubrique': op.budget_rubrique_id.intitule_rubrique if op.budget_rubrique_id else (op.intitule_rubrique or '-'),
                        'budget_abreviation': op.budget_abreviation or (op.budget_rubrique_id.budget_abreviation if op.budget_rubrique_id else '-'),
                        'nombre_op': 0,
                        'montant_brut': 0.0,
                        'montant_ras': 0.0,
                        'montant_net': 0.0,
                    }
                rubrique_map[rub_id]['nombre_op'] += 1
                rubrique_map[rub_id]['montant_brut'] += op.montant_chiffre or 0.0
                rubrique_map[rub_id]['montant_ras'] += op.ras_75 or 0.0
                rubrique_map[rub_id]['montant_net'] += op.montant_a_payer or 0.0

            lines_commands = [(5, 0, 0)]
            for r_data in rubrique_map.values():
                lines_commands.append((0, 0, r_data))

            record.rubrique_kpi_ids = lines_commands
            record.kpi_rubriques_count = len(rubrique_map)

    def _action_open_op_list(self, extra_domain=None, name="Ordres de Paiement"):
        self.ensure_one()
        domain = self._get_base_domain()
        if extra_domain:
            domain.extend(extra_domain)

        return {
            'name': name,
            'type': 'ir.actions.act_window',
            'res_model': 'ordre.paiement',
            'view_mode': 'list,form',
            'views': [
                (self.env.ref('ordre_paiement.view_ordre_paiement_list').id, 'list'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_form').id, 'form')
            ],
            'domain': domain,
            'context': self.env.context,
        }

    def action_view_all_op(self):
        return self._action_open_op_list(name="Tous les Ordres de Paiement (Période sélectionnée)")

    def action_view_draft_op(self):
        return self._action_open_op_list([('state', '=', 'draft')], name="Ordres de Paiement - Brouillons")

    def action_view_submitted_op(self):
        return self._action_open_op_list([('state', '=', 'submitted')], name="Ordres de Paiement - Soumis")

    def action_view_approved_1_op(self):
        return self._action_open_op_list([('state', '=', 'approved_1')], name="Ordres de Paiement - Validés Sous-ordonnateur")

    def action_view_approved_2_op(self):
        return self._action_open_op_list([('state', '=', 'approved_2')], name="Ordres de Paiement - Validés Fondé de Pouvoir")

    def action_view_paid_op(self):
        return self._action_open_op_list([('state', '=', 'paid')], name="Ordres de Paiement - Payés")

    def action_view_cancel_op(self):
        return self._action_open_op_list([('state', '=', 'cancel')], name="Ordres de Paiement - Annulés")

    # ========================================================
    # ACTIONS GRAPHIQUES & ANALYSES VISUELLES (US-DASH-002)
    # ========================================================
    def action_view_graph_state(self):
        """Ouvre le graphique en camembert des OP par état avec le filtre actif."""
        self.ensure_one()
        return {
            'name': "Graphique - Répartition des OP par État",
            'type': 'ir.actions.act_window',
            'res_model': 'ordre.paiement',
            'view_mode': 'graph,list,form',
            'views': [
                (self.env.ref('ordre_paiement.view_ordre_paiement_graph_state').id, 'graph'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_list').id, 'list'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_form').id, 'form'),
            ],
            'domain': self._get_base_domain(),
            'context': self.env.context,
        }

    def action_view_graph_period(self):
        """Ouvre le graphique d'évolution chronologique des montants."""
        self.ensure_one()
        return {
            'name': "Graphique - Évolution des Montants par Période",
            'type': 'ir.actions.act_window',
            'res_model': 'ordre.paiement',
            'view_mode': 'graph,list,form',
            'views': [
                (self.env.ref('ordre_paiement.view_ordre_paiement_graph_period').id, 'graph'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_list').id, 'list'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_form').id, 'form'),
            ],
            'domain': self._get_base_domain(),
            'context': self.env.context,
        }

    def action_view_graph_budget(self):
        """Ouvre le graphique en barres de l'utilisation budgétaire par rubrique."""
        self.ensure_one()
        return {
            'name': "Graphique - Utilisation Budgétaire par Rubrique",
            'type': 'ir.actions.act_window',
            'res_model': 'ordre.paiement',
            'view_mode': 'graph,list,form',
            'views': [
                (self.env.ref('ordre_paiement.view_ordre_paiement_graph_budget').id, 'graph'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_list').id, 'list'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_form').id, 'form'),
            ],
            'domain': self._get_base_domain(),
            'context': self.env.context,
        }

    def action_view_pivot(self):
        """Ouvre la vue pivot d'analyse multidimensionnelle des OP."""
        self.ensure_one()
        return {
            'name': "Analyse Multidimensionnelle des Ordres de Paiement (Pivot)",
            'type': 'ir.actions.act_window',
            'res_model': 'ordre.paiement',
            'view_mode': 'pivot,graph,list,form',
            'views': [
                (self.env.ref('ordre_paiement.view_ordre_paiement_pivot').id, 'pivot'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_graph').id, 'graph'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_list').id, 'list'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_form').id, 'form'),
            ],
            'domain': self._get_base_domain(),
            'context': self.env.context,
        }

    def action_refresh(self):
        """Recalcule et réactualise le dashboard."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'current',
        }


class OrdrePaiementDashboardRubrique(models.TransientModel):
    _name = 'ordre.paiement.dashboard.rubrique'
    _description = 'Ligne KPI Rubrique Dashboard'
    _order = 'montant_brut desc'

    dashboard_id = fields.Many2one('ordre.paiement.dashboard', string="Dashboard", ondelete='cascade')
    rubrique_id = fields.Many2one('budget.rubrique', string="Rubrique Budgétaire")
    rubrique_code = fields.Char(string="Code Rubrique")
    intitule_rubrique = fields.Char(string="Intitulé Rubrique")
    budget_abreviation = fields.Char(string="Budget")
    nombre_op = fields.Integer(string="Nombre d'OP")
    montant_brut = fields.Monetary(string="Montant Brut", currency_field='currency_id')
    montant_ras = fields.Monetary(string="Retenue 75%", currency_field='currency_id')
    montant_net = fields.Monetary(string="Net à Payer", currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', string="Devise", default=lambda self: self.env.company.currency_id)

    def action_view_rubrique_ops(self):
        self.ensure_one()
        base_domain = self.dashboard_id._get_base_domain() if self.dashboard_id else []
        if self.rubrique_id:
            domain = base_domain + [('budget_rubrique_id', '=', self.rubrique_id.id)]
        else:
            domain = base_domain + [('budget_rubrique_id', '=', False)]

        return {
            'name': f"Ordres de Paiement - Rubrique {self.rubrique_code or ''}",
            'type': 'ir.actions.act_window',
            'res_model': 'ordre.paiement',
            'view_mode': 'list,form',
            'views': [
                (self.env.ref('ordre_paiement.view_ordre_paiement_list').id, 'list'),
                (self.env.ref('ordre_paiement.view_ordre_paiement_form').id, 'form')
            ],
            'domain': domain,
            'context': self.env.context,
        }
