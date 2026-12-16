from odoo import fields, models


class MasterSpecialite(models.Model):
    _name = "master.specialite"
    _description = "Specialite de master"
    _rec_name = "specialite"

    specialite = fields.Char(string="Specialite")
