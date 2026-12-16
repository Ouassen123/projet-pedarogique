from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MasterCandidalisteDossierWizard(models.TransientModel):
    _name = "master.candidaliste.dossier.wizard"
    _description = "Mise à jour dossier candidaliste"

    dossier_incomplet = fields.Boolean(string="Dossier incomplet")
    dossier_motif_incomplet = fields.Text(string="Motif dossier incomplet")

    @api.constrains("dossier_incomplet", "dossier_motif_incomplet")
    def _check_motif_if_incomplete(self):
        for wizard in self:
            if wizard.dossier_incomplet and not (wizard.dossier_motif_incomplet or "").strip():
                raise ValidationError("Le motif est obligatoire si le dossier est incomplet.")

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

        motif_text = (self.dossier_motif_incomplet or "").strip()
        for candidat in candidats:
            vals = {
                "dossier_complet": not bool(self.dossier_incomplet),
                "dossier_motif_incomplet": motif_text if self.dossier_incomplet else False,
            }

            if self.dossier_incomplet:
                vals.update(
                    {
                        "state": "refusé",
                        "refus_type": "dossier",
                        "motif": motif_text,
                    }
                )
            elif candidat.state == "refusé" and candidat.refus_type == "dossier":
                vals.update(
                    {
                        "state": "candidat",
                        "refus_type": False,
                        "motif": False,
                    }
                )

            candidat.write(vals)

            if self.dossier_incomplet:
                candidat.message_post(
                    body=_("Dossier marqué comme <b>incomplet</b>.<br/>Motif : %s") % motif_text,
                )
            else:
                candidat.message_post(body=_("Dossier marqué comme <b>complet</b>"))
        return {"type": "ir.actions.act_window_close"}
