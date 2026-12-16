# -*- coding: utf-8 -*-
from odoo import fields, models, api
from odoo.exceptions import ValidationError


class MasterSalleAvailabilityWizard(models.TransientModel):
    _name = "master.salle.availability.wizard"
    _description = "Vérifier la disponibilité des salles"

    date = fields.Date(string="Date", required=True, default=fields.Date.context_today)
    heure_debut = fields.Float(string="Heure début", required=True, default=9.0)
    heure_fin = fields.Float(string="Heure fin", required=True, default=11.0)
    type_salle = fields.Selection(
        [
            ("cours", "Salle de cours"),
            ("td", "Salle de TD"),
            ("tp", "Salle de TP / Informatique"),
            ("amphi", "Amphithéâtre"),
            ("evaluation", "Salle d'examen"),
        ],
        string="Type de salle souhaité",
    )
    capacite_min = fields.Integer(string="Capacité minimum", default=0)

    available_salle_ids = fields.One2many(
        "master.salle.availability.line",
        "wizard_id",
        string="Salles disponibles",
        compute="_compute_available_salles",
        store=False,
    )

    @api.constrains("heure_debut", "heure_fin")
    def _check_heures(self):
        for rec in self:
            if rec.heure_debut >= rec.heure_fin:
                raise ValidationError("L'heure de fin doit être supérieure à l'heure de début.")

    def _compute_available_salles(self):
        Salle = self.env["master.salle"]
        EmploiTemps = self.env["master.emploi.temps"]
        for rec in self:
            lines = []
            salle_domain = [("active", "=", True)]
            if rec.type_salle:
                salle_domain.append(("type_salle", "=", rec.type_salle))
            if rec.capacite_min > 0:
                salle_domain.append(("capacite", ">=", rec.capacite_min))

            salles = Salle.search(salle_domain)
            for salle in salles:
                conflicts = EmploiTemps.search([
                    ("salle_id", "=", salle.id),
                    ("date", "=", rec.date),
                    ("state", "!=", "annule"),
                    ("heure_debut", "<", rec.heure_fin),
                    ("heure_fin", ">", rec.heure_debut),
                ])
                is_available = not conflicts
                occupancy = salle.emploi_temps_ids.filtered(
                    lambda s: s.date == rec.date and s.state != "annule"
                )
                total_slots = 10
                occupied_slots = len(set(
                    range(int(s.heure_debut), int(s.heure_fin) + (1 if s.heure_fin % 1 > 0 else 0))
                    for s in occupancy
                ))
                occupancy_rate = round((len(occupancy) / max(total_slots, 1)) * 100, 1)

                lines.append((0, 0, {
                    "salle_id": salle.id,
                    "salle_nom": salle.nom,
                    "salle_code": salle.code,
                    "salle_type": salle.type_salle,
                    "capacite": salle.capacite,
                    "batiment": salle.batiment,
                    "is_available": is_available,
                    "conflict_count": len(conflicts),
                    "occupancy_rate": occupancy_rate,
                    "conflict_info": "; ".join(
                        f"{c.heure_debut:.1f}h-{c.heure_fin:.1f}h ({c.module_nom or 'N/A'})"
                        for c in conflicts
                    ) if conflicts else "",
                }))
            rec.available_salle_ids = lines

    def action_check(self):
        self.ensure_one()
        self._compute_available_salles()
        return {
            "type": "ir.actions.act_window",
            "name": "Salles disponibles",
            "res_model": "master.salle.availability.wizard",
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }


class MasterSalleAvailabilityLine(models.TransientModel):
    _name = "master.salle.availability.line"
    _description = "Ligne de disponibilité de salle"

    wizard_id = fields.Many2one("master.salle.availability.wizard", string="Wizard")
    salle_id = fields.Many2one("master.salle", string="Salle")
    salle_nom = fields.Char(string="Nom")
    salle_code = fields.Char(string="Code")
    salle_type = fields.Selection(
        [
            ("cours", "Salle de cours"),
            ("td", "Salle de TD"),
            ("tp", "Salle de TP / Informatique"),
            ("amphi", "Amphithéâtre"),
            ("evaluation", "Salle d'examen"),
        ],
        string="Type",
    )
    capacite = fields.Integer(string="Capacité")
    batiment = fields.Char(string="Bâtiment")
    is_available = fields.Boolean(string="Disponible")
    conflict_count = fields.Integer(string="Conflits")
    occupancy_rate = fields.Float(string="Taux d'occupation (%)")
    conflict_info = fields.Text(string="Détail des conflits")
