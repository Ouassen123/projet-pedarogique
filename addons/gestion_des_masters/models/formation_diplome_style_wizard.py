from odoo import api, fields, models


class FormationDiplomeStyleWizard(models.TransientModel):
    _name = "formation.diplome.style.wizard"
    _description = "Style Diplôme"

    diplome_id = fields.Many2one("formation.diplome", string="Diplôme", required=True, ondelete="cascade")

    style_theme = fields.Selection(
        [
            ("classic", "Classique"),
            ("premium_blue", "Premium Bleu et Or"),
            ("royal", "Royal"),
        ],
        string="Thème",
        required=True,
        default="premium_blue",
    )

    style_background = fields.Binary(string="Fond (optionnel)", attachment=True)
    style_background_filename = fields.Char(string="Nom du fond")

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        diplome_id = res.get("diplome_id") or self.env.context.get("default_diplome_id")
        if diplome_id:
            diplome = self.env["formation.diplome"].browse(diplome_id)
            if "style_theme" in fields_list and not res.get("style_theme"):
                theme = diplome.style_theme or "premium_blue"
                if theme == "bleu_or":
                    theme = "premium_blue"
                elif theme == "simple":
                    theme = "classic"
                res["style_theme"] = theme
            if "style_background" in fields_list and not res.get("style_background"):
                res["style_background"] = diplome.style_background
            if "style_background_filename" in fields_list and not res.get("style_background_filename"):
                res["style_background_filename"] = diplome.style_background_filename
        return res

    def action_apply(self):
        self.ensure_one()
        self.diplome_id.write(
            {
                "style_theme": self.style_theme,
                "style_background": self.style_background or False,
                "style_background_filename": self.style_background_filename or False,
            }
        )
        return {"type": "ir.actions.act_window_close"}
