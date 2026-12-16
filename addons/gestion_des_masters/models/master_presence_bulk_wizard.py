from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MasterPresenceBulkWizard(models.TransientModel):
    _name = "master.presence.bulk.wizard"
    _description = "Assistant de mise à jour groupée des présences"

    emploi_temps_id = fields.Many2one("master.emploi.temps", string="Séance", required=True)
    presence_ids = fields.Many2many(
        "master.presence",
        string="Lignes de présence",
        domain="[(\'emploi_temps_id\', '=', emploi_temps_id)]",
    )
    state = fields.Selection(
        [
            ("present", "Présent"),
            ("absent", "Absent"),
            ("excuse", "Excusé"),
        ],
        string="Statut à appliquer",
        default="present",
        required=True,
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        active_id = self.env.context.get("active_id")
        if active_id:
            session = self.env["master.emploi.temps"].browse(active_id)
            if session.exists():
                res.setdefault("emploi_temps_id", session.id)
                res.setdefault("presence_ids", [(6, 0, session.presence_ids.ids)])
        return res

    def action_apply(self):
        self.ensure_one()
        if self.emploi_temps_id.presences_cloturees:
            raise ValidationError("Impossible de modifier les présences : la séance est clôturée.")
        if self.presence_ids:
            self.presence_ids.write({"state": self.state})
        return {"type": "ir.actions.act_window_close"}
