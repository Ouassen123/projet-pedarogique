from odoo import api, fields, models
from odoo.exceptions import UserError


class FormationDiplomeDeleteWizard(models.TransientModel):
    _name = "formation.diplome.delete.wizard"
    _description = "Assistant de suppression de diplômes"

    diplome_ids = fields.Many2many(
        "formation.diplome",
        string="Diplômes à supprimer",
        readonly=True,
    )
    diplome_count = fields.Integer(
        string="Nombre de diplômes",
        compute="_compute_diplome_count",
        readonly=True,
    )
    confirm = fields.Boolean(
        string="Je confirme la suppression",
        default=False,
    )

    @api.depends("diplome_ids")
    def _compute_diplome_count(self):
        for wizard in self:
            wizard.diplome_count = len(wizard.diplome_ids)

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        active_ids = self.env.context.get("active_ids", [])
        if active_ids and self.env.context.get("active_model") == "formation.diplome":
            defaults["diplome_ids"] = [(6, 0, active_ids)]
        return defaults

    def action_confirm_delete(self):
        self.ensure_one()
        if not self.confirm:
            raise UserError("Vous devez cocher la case de confirmation pour supprimer les diplômes.")
        if not self.diplome_ids:
            raise UserError("Aucun diplôme à supprimer.")
        diplomes = self.diplome_ids
        count = len(diplomes)
        diplomes.unlink()
        return {
            "type": "ir.actions.act_window_close",
            "infos": {"deleted_count": count},
        }
