from odoo import api, fields, models


class MasterCandidalistePrintWizard(models.TransientModel):
    _name = "master.candidaliste.print.wizard"
    _description = "Imprimer listes candidalistes"

    stage = fields.Selection(
        [
            ("total", "Liste totale"),
            ("ecrit", "Liste convocation écrit"),
            ("oral", "Liste convocation oral"),
            ("admis", "Liste admis final"),
            ("attente", "Liste d'attente"),
            ("refus_dossier", "Liste refus dossier"),
            ("refus_ecrit", "Liste refus écrit"),
            ("refus_oral", "Liste refus oral"),
            ("refus_admin", "Liste refus admin"),
        ],
        string="Liste",
        required=True,
        default="total",
    )

    ordering = fields.Selection(
        [
            ("merite", "Ordre par mérite"),
            ("alpha", "Ordre alphabétique"),
        ],
        string="Ordre",
        required=True,
        default="merite",
    )

    def action_print(self):
        self.ensure_one()
        ctx = self.env.context or {}
        active_domain = ctx.get("active_domain") or []

        domain = list(active_domain)
        if self.stage == "ecrit":
            domain.append(("state", "=", "présélectionné"))
            report = self.env.ref("gestion_des_masters.action_report_candidaliste_preselection")
        elif self.stage == "oral":
            domain.append(("state", "=", "sélectionné"))
            report = self.env.ref("gestion_des_masters.action_report_candidaliste_selection")
        elif self.stage == "admis":
            domain.append(("state", "=", "admis"))
            report = self.env.ref("gestion_des_masters.action_report_candidaliste_admis")
        elif self.stage == "attente":
            domain.append(("state", "=", "attente"))
            report = self.env.ref("gestion_des_masters.action_report_candidaliste_attente")
        elif self.stage == "refus_dossier":
            domain.append(("refus_type", "=", "dossier"))
            report = self.env.ref("gestion_des_masters.action_report_candidaliste")
        elif self.stage == "refus_ecrit":
            domain.append(("state", "=", "refusé"))
            domain.append(("refus_type", "=", "ecrit"))
            report = self.env.ref("gestion_des_masters.action_report_candidaliste")
        elif self.stage == "refus_oral":
            domain.append(("state", "=", "refusé"))
            domain.append(("refus_type", "=", "oral"))
            report = self.env.ref("gestion_des_masters.action_report_candidaliste")
        elif self.stage == "refus_admin":
            domain.append(("state", "=", "refusé"))
            domain.append(("refus_type", "=", "admin"))
            report = self.env.ref("gestion_des_masters.action_report_candidaliste")
        else:
            report = self.env.ref("gestion_des_masters.action_report_candidaliste")

        if self.ordering == "alpha":
            order = "nom, prenom, num_dossier"
        else:
            order = "score_merite desc, nom, prenom, num_dossier"

        records = self.env["master.candidaliste"].search(domain, order=order)
        return report.report_action(records)
