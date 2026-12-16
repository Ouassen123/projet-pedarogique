from odoo import fields, models


class MasterRecruitmentMethod(models.Model):
    _name = "master.recruitment.method"
    _description = "Méthode de recrutement"
    _rec_name = "name"

    name = fields.Char(string="Méthode", required=True)
    code = fields.Char(string="Code")
    active = fields.Boolean(string="Actif", default=True)
