from odoo import fields, models


class MasterGuideSection(models.Model):
    _name = "master.guide.section"
    _description = "Guide d'utilisation - section"
    _order = "sequence, id"

    name = fields.Char(string="Titre", required=True, translate=True)
    sequence = fields.Integer(string="Ordre", default=10)
    icon = fields.Char(string="Icône", default="fa-book", help="Classe Font Awesome, ex. fa-users")
    summary = fields.Char(string="Résumé", translate=True)
    menu_path = fields.Char(string="Où le trouver", translate=True)
    content = fields.Html(string="Contenu", translate=True, sanitize=False)
