from odoo import fields, models


class MasterGrade(models.Model):
    _name = "master.grade"
    _description = "Grade de master"
    _rec_name = "grade"

    grade = fields.Char(string="Grade")
    taux_horaire = fields.Float(string="Taux horaire", default=0.0)
