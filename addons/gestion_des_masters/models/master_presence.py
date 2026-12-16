from odoo import fields, models, api
from odoo.exceptions import ValidationError


class MasterPresence(models.Model):
    _name = "master.presence"
    _description = "Présence d'un candidat à une séance"
    _rec_name = "candidaliste_id"

    emploi_temps_id = fields.Many2one("master.emploi.temps", string="Séance", required=True, ondelete="cascade")
    candidaliste_id = fields.Many2one("master.candidaliste", string="Candidat", required=True)
    filiere_id = fields.Many2one(related="emploi_temps_id.filiere_id", string="Filière", store=False, readonly=True)
    module_id = fields.Many2one(related="emploi_temps_id.module_id", string="Module", store=False, readonly=True)
    date_seance = fields.Date(related="emploi_temps_id.date", string="Date", store=False, readonly=True)
    groupe_etude = fields.Char(related="candidaliste_id.groupe_etude", string="Groupe / Section", store=False, readonly=True)

    state = fields.Selection(
        [
            ("present", "Présent"),
            ("absent", "Absent"),
            ("excuse", "Excusé"),
            ("attente", "En attente"),
        ],
        string="Présence",
        default="attente",
    )

    candidat_nom = fields.Char(related="candidaliste_id.nom", string="Nom", store=False)
    candidat_prenom = fields.Char(related="candidaliste_id.prenom", string="Prénom", store=False)
    candidat_num_dossier = fields.Char(related="candidaliste_id.num_dossier", string="N° Dossier", store=False)
    candidat_state = fields.Selection(related="candidaliste_id.state", string="Statut candidat", store=False)
    candidat_temps_regime = fields.Selection(related="candidaliste_id.temps_regime", string="Régime", store=False)

    @api.constrains("emploi_temps_id", "candidaliste_id")
    def _check_unique_presence(self):
        for rec in self:
            if not rec.emploi_temps_id or not rec.candidaliste_id:
                continue
            duplicates = self.search([
                ("id", "!=", rec.id),
                ("emploi_temps_id", "=", rec.emploi_temps_id.id),
                ("candidaliste_id", "=", rec.candidaliste_id.id),
            ], limit=1)
            if duplicates:
                raise ValidationError(
                    "Un candidat ne peut avoir qu'une seule ligne de présence par séance."
                )

    def action_set_present(self):
        for rec in self:
            rec.state = "present"

    def action_set_absent(self):
        for rec in self:
            rec.state = "absent"

    def action_set_excuse(self):
        for rec in self:
            rec.state = "excuse"
