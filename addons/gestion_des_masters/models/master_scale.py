from odoo import fields, models


class MasterScale(models.Model):
    _name = "master.scale"
    _description = "Échelle"
    _rec_name = "name"

    name = fields.Char(string="Échelle", required=True)
    code = fields.Char(string="Code")
    active = fields.Boolean(string="Actif", default=True)
