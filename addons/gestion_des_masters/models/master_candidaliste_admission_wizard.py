from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MasterCandidalisteAdmissionWizard(models.TransientModel):
    _name = "master.candidaliste.admission.wizard"
    _description = "Admission Top N (admis + attente)"

    filiere_id = fields.Many2one("master.filiere", string="Filière")

    ordering = fields.Selection(
        [
            ("merite", "Ordre mérite (note dossier 2)"),
            ("alpha", "Ordre alphabétique"),
        ],
        string="Ordre",
        required=True,
        default="merite",
    )

    nb_admis = fields.Integer(string="Nombre admis (liste principale)", required=True, default=1)
    nb_attente = fields.Integer(string="Nombre liste d'attente", required=True, default=0)

    @api.constrains("nb_admis", "nb_attente")
    def _check_nb(self):
        for wizard in self:
            if wizard.nb_admis <= 0:
                raise ValidationError("Le nombre admis doit être supérieur à 0.")
            if wizard.nb_attente < 0:
                raise ValidationError("Le nombre de la liste d'attente doit être >= 0.")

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

        domain = [
            ("id", "in", candidats.ids),
            ("dossier_incomplet", "=", False),
            ("state", "=", "sélectionné"),
        ]

        order = "nom asc, prenom asc, id asc"
        if self.ordering == "merite":
            order = "score_merite desc, nom asc, prenom asc, id asc"

        pool = self.env["master.candidaliste"].search(domain, order=order)
        if not pool:
            return {"type": "ir.actions.act_window_close"}

        admis = pool[: self.nb_admis]
        attente = pool[self.nb_admis : self.nb_admis + self.nb_attente] if self.nb_attente else self.env["master.candidaliste"]

        if admis:
            admis.write({"state": "admis"})
        if attente:
            attente.write({"state": "attente"})

        return {"type": "ir.actions.act_window_close"}
