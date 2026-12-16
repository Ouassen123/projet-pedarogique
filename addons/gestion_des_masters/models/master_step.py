from odoo import fields, models


class MasterStep(models.Model):
    _name = "master.step"
    _description = "Échelon"
    _rec_name = "name"

    name = fields.Char(string="Échelon", required=True)
    code = fields.Char(string="Code")
    active = fields.Boolean(string="Actif", default=True)
