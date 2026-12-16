from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MasterCandidalisteTopWizard(models.TransientModel):
    _name = "master.candidaliste.top.wizard"
    _description = "Sélection Top N candidalistes"

    filiere_id = fields.Many2one("master.filiere", string="Filière")

    stage = fields.Selection(
        [
            ("ecrit", "Convoqués Écrit"),
            ("oral", "Convoqués Oral"),
        ],
        string="Étape",
        required=True,
        default="ecrit",
    )

    ordering = fields.Selection(
        [
            ("merite", "Ordre mérite (note dossier 2)"),
            ("alpha", "Ordre alphabétique"),
        ],
        string="Ordre",
        required=True,
        default="merite",
    )

    nb = fields.Integer(string="Nombre à sélectionner", required=True, default=1)

    @api.constrains("nb")
    def _check_nb(self):
        for wizard in self:
            if wizard.nb <= 0:
                raise ValidationError("Le nombre doit être supérieur à 0.")

    def action_apply(self):
        ctx = self.env.context or {}
        active_domain = ctx.get("active_domain")
        active_ids = ctx.get("active_ids") or []

        if active_domain:
            candidats = self.env["master.candidaliste"].search(active_domain)
        elif active_ids:
            candidats = self.env["master.candidaliste"].browse(active_ids).exists()
        elif self.filiere_id:
            candidats = self.env["master.candidaliste"].search([("filiere_id", "=", self.filiere_id.id)])
        else:
            raise ValidationError("Sélectionnez des candidats ou choisissez une filière.")

        if not candidats:
            return {"type": "ir.actions.act_window_close"}

        if self.stage == "ecrit":
            src_state = "candidat"
            dst_state = "présélectionné"
        else:
            src_state = "présélectionné"
            dst_state = "sélectionné"

        domain = [
            ("id", "in", candidats.ids),
            ("dossier_incomplet", "=", False),
            ("state", "=", src_state),
        ]

        order = "nom asc, prenom asc, id asc"
        if self.ordering == "merite":
            order = "score_merite desc, nom asc, prenom asc, id asc"

        picks = self.env["master.candidaliste"].search(domain, order=order, limit=self.nb)
        if picks:
            picks.write({"state": dst_state})

        return {"type": "ir.actions.act_window_close"}
