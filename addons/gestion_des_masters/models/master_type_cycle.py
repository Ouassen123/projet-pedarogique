from odoo import fields, models


class MasterTypeCycle(models.Model):
    _name = "master.type.cycle"
    _description = "Type de cycle de master"
    _rec_name = "nom"

    nom = fields.Char(string="Nom")
    filiere_id = fields.Many2one("master.filiere", string="Filiere")
