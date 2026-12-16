# -*- coding: utf-8 -*-

import calendar
from datetime import date
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SituationTresorerie(models.Model):
    _name = 'situation.tresorerie'
    _description = "Situation de Trésorerie (Subventions & Fonds Propres)"
    _order = 'date_arrete desc, id desc'

    def _get_year_selection(self):
        return [(str(year), str(year)) for year in range(2024, 2091)]

    name = fields.Char(
        string="Intitulé de la Situation",
        required=True,
        default=lambda self: _("Situation de Trésorerie au %s") % fields.Date.today().strftime('%d/%m/%Y')
    )
    
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('confirmed', 'Arrêté validé'),
    ], string="État", default='draft', required=True, readonly=True)

    type_arrete = fields.Selection([
        ('mensuel', 'Arrêté Mensuel'),
        ('annuel', 'Arrêté Annuel (31/12)'),
        ('personnalise', 'Date Personnalisée'),
    ], string="Type d'arrêté", default='mensuel', required=True)

    exercice = fields.Selection(
        selection=_get_year_selection,
        string="Exercice",
        required=True,
        default=lambda self: str(fields.Date.today().year)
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
    ], string="Mois d'arrêté", default=lambda self: fields.Date.today().strftime('%m'))

    date_arrete = fields.Date(
        string="Date d'arrêté",
        required=True,
        default=fields.Date.context_today
    )
    
    currency_id = fields.Many2one(
        'res.currency',
        string="Devise",
        default=lambda self: self.env.company.currency_id or self.env.ref('base.MAD', raise_if_not_found=False)
    )

    # -------------------------------------------------------------------------
    # 1. BLOC COMPTE SUBVENTIONS D'EXPLOITATION
    # -------------------------------------------------------------------------
    subvention_disponible_initial = fields.Monetary(
        string="Disponible Initial Subventions",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Solde de départ N-1 du compte Subventions d'exploitation"
    )
    subvention_total_recettes = fields.Monetary(
        string="Total Recettes Subventions",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Cumul des recettes réalisées sur le compte Subventions jusqu'à la date d'arrêté"
    )
    subvention_total_depenses = fields.Monetary(
        string="Total Dépenses Subventions",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Cumul des dépenses/paiements effectués sur le compte Subventions jusqu'à la date d'arrêté"
    )
    subvention_solde_final = fields.Monetary(
        string="Solde Final Subventions",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Disponible final au compte Subventions à la date d'arrêté"
    )

    # -------------------------------------------------------------------------
    # 2. BLOC COMPTE FONDS PROPRES
    # -------------------------------------------------------------------------
    fonds_propres_disponible_initial = fields.Monetary(
        string="Disponible Initial Fonds Propres",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Solde de départ N-1 du compte Fonds Propres"
    )
    fonds_propres_total_recettes = fields.Monetary(
        string="Total Recettes Fonds Propres",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Cumul des recettes réalisées sur le compte Fonds Propres jusqu'à la date d'arrêté"
    )
    fonds_propres_total_depenses = fields.Monetary(
        string="Total Dépenses Fonds Propres",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Cumul des dépenses d'exploitation sur Fonds Propres jusqu'à la date d'arrêté"
    )
    fonds_propres_solde_final = fields.Monetary(
        string="Solde Final Fonds Propres",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Disponible final au compte Fonds Propres à la date d'arrêté"
    )

    # -------------------------------------------------------------------------
    # 3. BLOC SYNTHÈSE GLOBALE CONSOLIDÉE
    # -------------------------------------------------------------------------
    total_disponible_initial_global = fields.Monetary(
        string="Total Disponible Initial Global",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Somme des soldes initiaux (Subventions + Fonds Propres)"
    )
    total_recettes_globales = fields.Monetary(
        string="Total Recettes Globales",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Somme des recettes réalisées (Subventions + Fonds Propres)"
    )
    total_depenses_globales = fields.Monetary(
        string="Total Dépenses Globales",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Somme des dépenses/paiements (Subventions + Fonds Propres)"
    )
    solde_global = fields.Monetary(
        string="Solde Global Consolidé",
        currency_field='currency_id',
        compute='_compute_tresorerie_values',
        store=True,
        readonly=False,
        help="Solde de trésorerie consolidé (Solde Subventions + Solde Fonds Propres)"
    )

    notes = fields.Text(string="Observations / Notes d'arrêté")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            type_arr = vals.get('type_arrete', 'mensuel')
            ex = vals.get('exercice', str(fields.Date.today().year))
            mois = vals.get('mois', fields.Date.today().strftime('%m'))
            ex_year = int(ex)

            if type_arr == 'mensuel' and not vals.get('date_arrete'):
                m = int(mois)
                last_day = calendar.monthrange(ex_year, m)[1]
                vals['date_arrete'] = date(ex_year, m, last_day)
            elif type_arr == 'annuel' and not vals.get('date_arrete'):
                vals['date_arrete'] = date(ex_year, 12, 31)
            elif not vals.get('date_arrete'):
                vals['date_arrete'] = fields.Date.today()

            if not vals.get('name'):
                if type_arr == 'mensuel':
                    mois_dict = {'01':'Janvier', '02':'Février', '03':'Mars', '04':'Avril', '05':'Mai', '06':'Juin',
                                 '07':'Juillet', '08':'Août', '09':'Septembre', '10':'Octobre', '11':'Novembre', '12':'Décembre'}
                    m_label = mois_dict.get(mois, mois)
                    d_val = vals['date_arrete']
                    d_str = d_val.strftime('%d/%m/%Y') if isinstance(d_val, date) else str(d_val)
                    vals['name'] = f"Situation de Trésorerie - {m_label} {ex_year} (au {d_str})"
                elif type_arr == 'annuel':
                    vals['name'] = f"Situation de Trésorerie Annuelle {ex_year} (au 31/12/{ex_year})"
                else:
                    d_val = vals['date_arrete']
                    d_str = d_val.strftime('%d/%m/%Y') if isinstance(d_val, date) else str(d_val)
                    vals['name'] = f"Situation de Trésorerie au {d_str} (Exercice {ex_year})"

        records = super().create(vals_list)
        records._compute_tresorerie_values()
        return records

    def write(self, vals):
        """Empêche la modification accidentelle de la période d'un arrêté confirmé et met à jour dates/nom."""
        for record in self:
            if record.state == 'confirmed' and any(k in vals for k in ['exercice', 'type_arrete', 'mois', 'date_arrete']) and vals.get('state') != 'draft':
                raise ValidationError(_("Impossible de modifier la période d'un arrêté validé. Veuillez le remettre en brouillon pour toute modification."))
            
            type_arr = vals.get('type_arrete', record.type_arrete)
            ex = vals.get('exercice', record.exercice)
            mois = vals.get('mois', record.mois)
            ex_year = int(ex or fields.Date.today().year)

            if 'type_arrete' in vals or 'mois' in vals or 'exercice' in vals:
                if type_arr == 'mensuel' and 'date_arrete' not in vals:
                    m = int(mois or '01')
                    last_day = calendar.monthrange(ex_year, m)[1]
                    vals['date_arrete'] = date(ex_year, m, last_day)
                elif type_arr == 'annuel' and 'date_arrete' not in vals:
                    vals['date_arrete'] = date(ex_year, 12, 31)

            if ('type_arrete' in vals or 'mois' in vals or 'exercice' in vals or 'date_arrete' in vals) and 'name' not in vals:
                d_arr = vals.get('date_arrete', record.date_arrete)
                if type_arr == 'mensuel':
                    mois_dict = {'01':'Janvier', '02':'Février', '03':'Mars', '04':'Avril', '05':'Mai', '06':'Juin',
                                 '07':'Juillet', '08':'Août', '09':'Septembre', '10':'Octobre', '11':'Novembre', '12':'Décembre'}
                    m_label = mois_dict.get(mois, mois)
                    d_str = d_arr.strftime('%d/%m/%Y') if isinstance(d_arr, date) else str(d_arr)
                    vals['name'] = f"Situation de Trésorerie - {m_label} {ex_year} (au {d_str})"
                elif type_arr == 'annuel':
                    vals['name'] = f"Situation de Trésorerie Annuelle {ex_year} (au 31/12/{ex_year})"
                elif type_arr == 'personnalise':
                    d_str = d_arr.strftime('%d/%m/%Y') if isinstance(d_arr, date) else str(d_arr)
                    vals['name'] = f"Situation de Trésorerie au {d_str} (Exercice {ex_year})"

        res = super().write(vals)
        if any(k in vals for k in ['date_arrete', 'exercice', 'type_arrete', 'mois']):
            self._compute_tresorerie_values()
        return res

    @api.onchange('type_arrete', 'mois', 'exercice', 'date_arrete')
    def _onchange_periode_params(self):
        """Mise à jour interactive immédiate dans l'UI."""
        ex_year = int(self.exercice or fields.Date.today().year)
        if self.type_arrete == 'mensuel':
            m = int(self.mois or '01')
            last_day = calendar.monthrange(ex_year, m)[1]
            self.date_arrete = date(ex_year, m, last_day)
            mois_labels = dict(self._fields['mois'].selection)
            m_label = mois_labels.get(self.mois, self.mois)
            d_str = self.date_arrete.strftime('%d/%m/%Y')
            self.name = f"Situation de Trésorerie - {m_label} {ex_year} (au {d_str})"
        elif self.type_arrete == 'annuel':
            self.date_arrete = date(ex_year, 12, 31)
            self.name = f"Situation de Trésorerie Annuelle {ex_year} (au 31/12/{ex_year})"
        elif self.type_arrete == 'personnalise':
            if self.date_arrete:
                d_str = self.date_arrete.strftime('%d/%m/%Y')
                self.name = f"Situation de Trésorerie au {d_str} (Exercice {ex_year})"

    @api.depends('exercice', 'date_arrete', 'type_arrete', 'mois')
    def _compute_tresorerie_values(self):
        """
        Calcule les valeurs de situation de trésorerie sur les 2 comptes et la synthèse
        en interrogeant exclusivement le modèle journal.financier.ligne.
        """
        journal_obj = self.env['journal.financier.ligne']

        for record in self:
            target_date = record.date_arrete
            if not target_date:
                record.subvention_disponible_initial = 0.0
                record.subvention_total_recettes = 0.0
                record.subvention_total_depenses = 0.0
                record.subvention_solde_final = 0.0
                record.fonds_propres_disponible_initial = 0.0
                record.fonds_propres_total_recettes = 0.0
                record.fonds_propres_total_depenses = 0.0
                record.fonds_propres_solde_final = 0.0
                record.total_disponible_initial_global = 0.0
                record.total_recettes_globales = 0.0
                record.total_depenses_globales = 0.0
                record.solde_global = 0.0
                continue

            ex_year = record.exercice or str(target_date.year)
            date_deb_ex = f"{ex_year}-01-01"
            date_fin_arrete = target_date

            # -----------------------------------------------------------------
            # 1. COMPTE SUBVENTIONS D'EXPLOITATION
            # -----------------------------------------------------------------
            # Disponible initial N-1
            ouv_subv = journal_obj.search([
                ('active', '=', True),
                ('compte_financier', '=', 'subvention_exploitation'),
                ('type_ecriture', '=', 'ouverture'),
                ('date_operation', '>=', date_deb_ex),
                ('date_operation', '<=', f"{ex_year}-12-31"),
            ])
            subv_init = sum(ouv_subv.mapped('montant_recette')) if ouv_subv else 0.0

            # Recettes de l'exercice jusqu'à la date d'arrêté (hors ouverture)
            rec_subv_lines = journal_obj.search([
                ('active', '=', True),
                ('compte_financier', '=', 'subvention_exploitation'),
                ('type_ecriture', '!=', 'ouverture'),
                ('date_operation', '>=', date_deb_ex),
                ('date_operation', '<=', date_fin_arrete),
                ('montant_recette', '>', 0),
            ])
            subv_recettes = sum(rec_subv_lines.mapped('montant_recette'))

            # Dépenses de l'exercice jusqu'à la date d'arrêté
            dep_subv_lines = journal_obj.search([
                ('active', '=', True),
                ('compte_financier', '=', 'subvention_exploitation'),
                ('date_operation', '>=', date_deb_ex),
                ('date_operation', '<=', date_fin_arrete),
                ('montant_depense', '>', 0),
            ])
            subv_depenses = sum(dep_subv_lines.mapped('montant_depense'))

            # Solde final à la date d'arrêté (dernier solde_cumule à date)
            last_subv = journal_obj.search([
                ('active', '=', True),
                ('compte_financier', '=', 'subvention_exploitation'),
                ('date_operation', '<=', date_fin_arrete),
            ], order='date_operation desc, sequence desc, id desc', limit=1)
            subv_solde = last_subv.solde_cumule if last_subv else (subv_init + subv_recettes - subv_depenses)

            # -----------------------------------------------------------------
            # 2. COMPTE FONDS PROPRES
            # -----------------------------------------------------------------
            # Disponible initial N-1
            ouv_fp = journal_obj.search([
                ('active', '=', True),
                ('compte_financier', '=', 'fonds_propres'),
                ('type_ecriture', '=', 'ouverture'),
                ('date_operation', '>=', date_deb_ex),
                ('date_operation', '<=', f"{ex_year}-12-31"),
            ])
            fp_init = sum(ouv_fp.mapped('montant_recette')) if ouv_fp else 0.0

            # Recettes de l'exercice jusqu'à la date d'arrêté (hors ouverture)
            rec_fp_lines = journal_obj.search([
                ('active', '=', True),
                ('compte_financier', '=', 'fonds_propres'),
                ('type_ecriture', '!=', 'ouverture'),
                ('date_operation', '>=', date_deb_ex),
                ('date_operation', '<=', date_fin_arrete),
                ('montant_recette', '>', 0),
            ])
            fp_recettes = sum(rec_fp_lines.mapped('montant_recette'))

            # Dépenses de l'exercice jusqu'à la date d'arrêté
            dep_fp_lines = journal_obj.search([
                ('active', '=', True),
                ('compte_financier', '=', 'fonds_propres'),
                ('date_operation', '>=', date_deb_ex),
                ('date_operation', '<=', date_fin_arrete),
                ('montant_depense', '>', 0),
            ])
            fp_depenses = sum(dep_fp_lines.mapped('montant_depense'))

            # Solde final à la date d'arrêté
            last_fp = journal_obj.search([
                ('active', '=', True),
                ('compte_financier', '=', 'fonds_propres'),
                ('date_operation', '<=', date_fin_arrete),
            ], order='date_operation desc, sequence desc, id desc', limit=1)
            fp_solde = last_fp.solde_cumule if last_fp else (fp_init + fp_recettes - fp_depenses)

            # -----------------------------------------------------------------
            # 3. SYNTHÈSE GLOBALE CONSOLIDÉE & NEUTRALISATION VIREMENTS (US-TRE-003)
            # -----------------------------------------------------------------
            # Recettes globales externes réelles (hors ouverture et hors virements internes)
            rec_globales_lines = journal_obj.search([
                ('active', '=', True),
                ('type_ecriture', 'not in', ['ouverture', 'virement_interne']),
                ('date_operation', '>=', date_deb_ex),
                ('date_operation', '<=', date_fin_arrete),
                ('montant_recette', '>', 0),
            ])
            total_recettes_externes = sum(rec_globales_lines.mapped('montant_recette'))

            # Dépenses globales externes réelles (hors virements internes)
            dep_globales_lines = journal_obj.search([
                ('active', '=', True),
                ('type_ecriture', '!=', 'virement_interne'),
                ('date_operation', '>=', date_deb_ex),
                ('date_operation', '<=', date_fin_arrete),
                ('montant_depense', '>', 0),
            ])
            total_depenses_externes = sum(dep_globales_lines.mapped('montant_depense'))

            # Affectation des valeurs
            record.subvention_disponible_initial = subv_init
            record.subvention_total_recettes = subv_recettes
            record.subvention_total_depenses = subv_depenses
            record.subvention_solde_final = subv_solde

            record.fonds_propres_disponible_initial = fp_init
            record.fonds_propres_total_recettes = fp_recettes
            record.fonds_propres_total_depenses = fp_depenses
            record.fonds_propres_solde_final = fp_solde

            # Synthèse consolidée (Virements internes neutralisés dans les totaux globaux)
            record.total_disponible_initial_global = subv_init + fp_init
            record.total_recettes_globales = total_recettes_externes
            record.total_depenses_globales = total_depenses_externes
            record.solde_global = subv_solde + fp_solde

    def action_recompute(self):
        """Recalcule manuellement les soldes et flux depuis le journal financier."""
        self._compute_tresorerie_values()
        return True

    def action_confirm(self):
        """Valide et fige l'arrêté de trésorerie."""
        for record in self:
            record._compute_tresorerie_values()
            record.state = 'confirmed'
        return True

    def action_draft(self):
        """Remet l'arrêté en brouillon pour réajustement."""
        for record in self:
            record.state = 'draft'
        return True

    def action_print_report(self):
        """Déclenche l'impression du rapport officiel PDF de situation de trésorerie."""
        return self.env.ref('ordre_paiement.action_report_situation_tresorerie').report_action(self)

