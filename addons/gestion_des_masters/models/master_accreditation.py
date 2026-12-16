from odoo import fields, models, api
from odoo.exceptions import ValidationError


class MasterAccreditation(models.Model):
    _name = "master.accreditation"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Accreditation de master"
    _rec_name = "nom"

    nom = fields.Char(string="Nom")
    descriptive = fields.Text(string="Descriptive")
    descriptive_html = fields.Html(string="Description stylisée", compute="_compute_descriptive_html")
    annee_id = fields.Many2one("master.annee", string="Annee")
    filiere_id = fields.Many2one("master.filiere", string="Filiere")
    departement_id = fields.Many2one("master.departement", related="filiere_id.departement_id", string="Departement", store=True)
    responsable_id = fields.Many2one("master.enseignant", related="filiere_id.responsable_id", string="Responsable", store=True)
    partenaire_ids = fields.Many2many("master.partenaire", string="Partenaires")
    module_ids = fields.One2many("master.module", "accreditation_id", string="Modules")
    document_ids = fields.One2many("master.document.accreditation", "accreditation_id", string="Documents")

    # Statistiques calculées
    module_count = fields.Integer(string="Nb modules", compute="_compute_module_count")
    document_count = fields.Integer(string="Nb documents", compute="_compute_document_count")
    total_credits = fields.Integer(string="Total crédits", compute="_compute_total_credits")
    total_vh_global = fields.Integer(string="Total VH global", compute="_compute_total_vh_global")

    @api.depends('module_ids')
    def _compute_module_count(self):
        for rec in self:
            rec.module_count = len(rec.module_ids)

    @api.depends('document_ids')
    def _compute_document_count(self):
        for rec in self:
            rec.document_count = len(rec.document_ids)

    @api.depends('module_ids.credits')
    def _compute_total_credits(self):
        for rec in self:
            rec.total_credits = sum(m.credits or 0 for m in rec.module_ids)

    @api.depends('module_ids.vh_global')
    def _compute_total_vh_global(self):
        for rec in self:
            rec.total_vh_global = sum(m.vh_global or 0 for m in rec.module_ids)

    @api.depends('descriptive')
    def _compute_descriptive_html(self):
        for record in self:
            if record.descriptive:
                # Convertir les sauts de ligne en HTML
                html_content = record.descriptive.replace('\n', '<br/>')
                # Mettre les titres en gras
                for titre in ['OBJECTIFS:', 'CONNAISSANCES:', 'COMPÉTENCES:', 'COMPETENCES:', 'DÉBOUCHÉS:', 'DEBOUCHES:', 'COORDONNATEUR:']:
                    html_content = html_content.replace(titre, f'<strong style="color: #714B67; font-size: 16px;">{titre}</strong>')
                # Encadrer dans une div stylée
                record.descriptive_html = f'<div style="font-family: Arial, sans-serif; line-height: 1.6; padding: 10px;">{html_content}</div>'
            else:
                record.descriptive_html = ''
    state = fields.Selection(
        [
            ("brouillon", "Brouillon"),
            ("validee", "Validée"),
            ("accreditee", "Accréditée"),
        ],
        string="Etat",
        default="brouillon",
    )

    def action_valider(self):
        for rec in self:
            if not rec.module_ids:
                raise ValidationError("Impossible de valider une accréditation sans modules.")
        self.write({"state": "validee"})

    def action_accrediter(self):
        for rec in self:
            if not rec.module_ids:
                raise ValidationError("Impossible d'accréditer sans modules.")
        self.write({"state": "accreditee"})
        self.mapped("filiere_id").action_accrediter()

    def action_remettre_brouillon(self):
        self.write({"state": "brouillon"})
