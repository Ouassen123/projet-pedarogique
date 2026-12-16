from odoo import models, fields


class NatureDepense(models.Model):
    _name = 'nature.depense'
    _description = 'Nature de dépense'
    _rec_name = 'name'

    name = fields.Char(string="Nature de dépense", required=True)

    categorie = fields.Selection([
        ('fournitures', 'Fournitures'),
        ('services', 'Services'),
        ('travaux', 'Travaux'),
        ('services_conventions', 'Services conventions'),
    ], string="Catégorie", required=True)

    retenue_source = fields.Boolean(
        string="Retenue à la source",
        default=False
    )

    active = fields.Boolean(string="Active", default=True)