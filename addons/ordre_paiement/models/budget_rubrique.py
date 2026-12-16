from odoo import models, fields, api
from odoo.exceptions import ValidationError


class BudgetRubrique(models.Model):
    _name = 'budget.rubrique'
    _description = 'Table Budget Rubrique'
    _rec_name = 'display_name_budget'
    _order = 'annee_budgetaire desc, article_code, paragraphe_code, rubrique_code'

    annee_budgetaire = fields.Selection(
        selection=lambda self: [(str(year), str(year)) for year in range(2024, 2091)],
        string="Année budgétaire",
        required=True
    )

    article_code = fields.Char(string="Code Article", required=True)
    paragraphe_code = fields.Char(string="Code Paragraphe", required=True)
    rubrique_code = fields.Char(string="Code Rubrique", required=True)

    chapitre_numero = fields.Char(string="Chapitre N°")
    budget_abreviation = fields.Char(string="Abréviation budget")
    article_intitule = fields.Char(string="Article")
    paragraphe_intitule = fields.Char(string="Paragraphe")
    intitule_rubrique = fields.Char(string="Intitulé rubrique")
    code_cgnc = fields.Char(string="Code CGNC")

    active = fields.Boolean(string="Actif", default=True)

    display_name_budget = fields.Char(
        string="Libellé",
        compute="_compute_display_name_budget",
        store=True
    )

    @api.depends('annee_budgetaire', 'article_code', 'paragraphe_code', 'rubrique_code', 'intitule_rubrique')
    def _compute_display_name_budget(self):
        for record in self:
            record.display_name_budget = (
                f"{record.annee_budgetaire or ''} | "
                f"{record.article_code or ''}/"
                f"{record.paragraphe_code or ''}/"
                f"{record.rubrique_code or ''} - "
                f"{record.intitule_rubrique or ''}"
            )

    @api.constrains(
        'annee_budgetaire',
        'budget_abreviation',
        'article_code',
        'paragraphe_code',
        'rubrique_code'
    )
    def _check_unique_budget_line(self):
        for record in self:
            existing = self.search([
                ('id', '!=', record.id),
                ('annee_budgetaire', '=', record.annee_budgetaire),
                ('budget_abreviation', '=', record.budget_abreviation),
                ('article_code', '=', record.article_code),
                ('paragraphe_code', '=', record.paragraphe_code),
                ('rubrique_code', '=', record.rubrique_code),
            ], limit=1)

            if existing:
                raise ValidationError(
                    "Cette rubrique existe déjà pour le même budget et la même année."
                )