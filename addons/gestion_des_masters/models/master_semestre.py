from odoo import fields, models


class MasterSemestre(models.Model):
    _name = "master.semestre"
    _description = "Semestre de master"
    _rec_name = "code_semestre"

    code_semestre = fields.Char(string="Code semestre")
