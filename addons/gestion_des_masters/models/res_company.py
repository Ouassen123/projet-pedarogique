from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    report_logo_left = fields.Binary(string="Logo gauche (Rapports)", attachment=True)
    report_logo_right = fields.Binary(string="Logo droite (Rapports)", attachment=True)

    diplome_background_master = fields.Binary(string="Fond Diplôme (Master)", attachment=True)
    diplome_background_dca = fields.Binary(string="Fond Diplôme (DCA)", attachment=True)
    diplome_background_dcess = fields.Binary(string="Fond Diplôme (DCESS)", attachment=True)
