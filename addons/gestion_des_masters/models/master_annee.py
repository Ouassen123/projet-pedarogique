from odoo import fields, models, api


class MasterAnnee(models.Model):
    _name = "master.annee"
    _description = "Annee de master"
    _rec_name = "annee"

    annee = fields.Date(string="Annee")

    @api.depends("annee")
    def _compute_display_name(self):
        for record in self:
            if record.annee:
                year = record.annee.year
                record.display_name = f"{year}/{year + 1}"
            else:
                record.display_name = ""
