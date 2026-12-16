from odoo import fields, models


class MasterPartenaire(models.Model):
    _name = "master.partenaire"
    _description = "Partenaire de master"
    _rec_name = "partenaire"

    partenaire = fields.Char(string="Partenaire")
    logo = fields.Binary(string="Logo")
