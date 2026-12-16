from odoo import fields, models


class MasterElementModule(models.Model):
    _name = "master.element.module"
    _description = "Element de module"
    _rec_name = "nom"

    nom = fields.Char(string="Nom")
    module_ids = fields.Many2many(
        "master.module",
        "master_element_module_master_module_rel",
        "master_element_module_id",
        "master_module_id",
        string="Modules",
    )
