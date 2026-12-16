from odoo import fields, models


class MasterDepartement(models.Model):
    _name = "master.departement"
    _description = "Departement de master"
    _rec_name = "nom"

    nom = fields.Char(string="Nom")
    domaine = fields.Selection(
        [("droit", "Droit"), ("economie", "Économie et gestion"), ("autre", "Autre / transversal")],
        string="Domaine",
        default="autre",
        required=True,
        help="Sépare les formations de droit de celles d'économie et gestion.",
    )
