from odoo import fields, models, api


class MasterSalle(models.Model):
    _name = "master.salle"
    _description = "Salle d'enseignement"
    _rec_name = "nom"

    nom = fields.Char(string="Nom de la salle", required=True)
    code = fields.Char(string="Code")
    capacite = fields.Integer(string="Capacité (places)", required=True, default=30)
    type_salle = fields.Selection(
        [
            ("cours", "Salle de cours"),
            ("td", "Salle de TD"),
            ("tp", "Salle de TP / Informatique"),
            ("amphi", "Amphithéâtre"),
            ("evaluation", "Salle d'examen"),
        ],
        string="Type de salle",
        default="cours",
    )
    batiment = fields.Char(string="Bâtiment")
    etage = fields.Char(string="Étage")
    equipement = fields.Text(string="Équipements")
    active = fields.Boolean(string="Active", default=True)

    emploi_temps_ids = fields.One2many("master.emploi.temps", "salle_id", string="Séances planifiées")
    seance_count = fields.Integer(string="Séances", compute="_compute_seance_count")

    @api.depends("emploi_temps_ids")
    def _compute_seance_count(self):
        for rec in self:
            rec.seance_count = len(rec.emploi_temps_ids)
