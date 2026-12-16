from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MasterCandidalisteRefusWizard(models.TransientModel):
    _name = "master.candidaliste.refus.wizard"
    _description = "Refus candidaliste"

    motif = fields.Text(string="Motif", required=True)
    refus_type = fields.Selection(
        [
            ("dossier", "Dossier incomplet"),
            ("ecrit", "Concours écrit"),
            ("oral", "Concours oral"),
            ("admin", "Décision administrative"),
        ],
        string="Motif de refus",
        required=True,
        default="admin",
    )

    @api.constrains("motif")
    def _check_motif(self):
        for wizard in self:
            if not (wizard.motif or "").strip():
                raise ValidationError("Le motif est obligatoire.")

    def action_apply(self):
        ctx = self.env.context or {}
        active_domain = ctx.get("active_domain")
        active_ids = ctx.get("active_ids") or []

        if active_ids:
            candidats = self.env["master.candidaliste"].browse(active_ids).exists()
        elif active_domain:
            candidats = self.env["master.candidaliste"].search(active_domain)
        else:
            candidats = self.env["master.candidaliste"]

        if not candidats:
            return {"type": "ir.actions.act_window_close"}

        motif_text = (self.motif or "").strip()
        for candidat in candidats:
            old_state = candidat.state
            candidat.write(
                {
                    "state": "refusé",
                    "motif": motif_text,
                    "refus_type": self.refus_type,
                }
            )
            if old_state != "refusé":
                candidat.message_post(
                    body=_("Candidat refusé.<br/>Motif : %s") % motif_text,
                )
        return {"type": "ir.actions.act_window_close"}
