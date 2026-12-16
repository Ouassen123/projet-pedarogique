from odoo import fields, models


class MasterNature(models.Model):
    _name = "master.nature"
    _description = "Nature de master"
    _rec_name = "nature"

    nature = fields.Char(string="Nature")
