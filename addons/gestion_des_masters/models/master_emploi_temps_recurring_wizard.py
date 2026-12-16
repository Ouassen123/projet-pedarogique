# -*- coding: utf-8 -*-
from datetime import date, timedelta

from odoo import fields, models, api
from odoo.exceptions import UserError, ValidationError


class MasterEmploiTempsRecurringWizard(models.TransientModel):
    _name = "master.emploi.temps.recurring.wizard"
    _description = "Assistant de séances récurrentes"

    filiere_id = fields.Many2one("master.filiere", string="Filière", required=True)
    module_id = fields.Many2one(
        "master.module", string="Module", required=True,
        domain="[('filiere_id','=',filiere_id)]",
    )
    element_module_id = fields.Many2one(
        "master.element.module", string="Élément de module",
        domain="[('id','in',available_element_ids)]",
    )
    available_element_ids = fields.Many2many(
        "master.element.module",
        string="Éléments disponibles",
        compute="_compute_available_elements",
    )
    enseignant_id = fields.Many2one("master.enseignant", string="Enseignant", required=True)
    salle_id = fields.Many2one("master.salle", string="Salle")
    semestre_id = fields.Many2one("master.semestre", string="Semestre")
    annee_id = fields.Many2one("master.annee", string="Année universitaire")

    type_seance = fields.Selection(
        [
            ("cours", "Cours"),
            ("td", "TD"),
            ("tp", "TP"),
            ("evaluation", "Évaluation"),
        ],
        string="Type de séance",
        default="cours",
        required=True,
    )
    temps_regime = fields.Selection(
        [
            ("normal", "Temps normal"),
            ("amenage", "Temps aménagé"),
            ("les_deux", "Les deux"),
        ],
        string="Régime",
        default="normal",
    )

    date_start = fields.Date(string="Date de début", required=True, default=fields.Date.context_today)
    date_end = fields.Date(string="Date de fin", required=True)
    jour_semaine = fields.Selection(
        [
            ("0", "Lundi"),
            ("1", "Mardi"),
            ("2", "Mercredi"),
            ("3", "Jeudi"),
            ("4", "Vendredi"),
            ("5", "Samedi"),
        ],
        string="Jour de la semaine",
        required=True,
    )
    heure_debut = fields.Float(string="Heure début", required=True, default=9.0)
    heure_fin = fields.Float(string="Heure fin", required=True, default=11.0)

    recurrence_pattern = fields.Selection(
        [
            ("weekly", "Chaque semaine"),
            ("biweekly", "Toutes les 2 semaines"),
        ],
        string="Récurrence",
        default="weekly",
        required=True,
    )
    skip_holidays = fields.Boolean(string="Ignorer les jours fériés", default=True)

    created_count = fields.Integer(string="Séances créées", readonly=True)
    skipped_count = fields.Integer(string="Séances ignorées (conflit)", readonly=True)

    @api.depends("module_id")
    def _compute_available_elements(self):
        for rec in self:
            if rec.module_id and rec.module_id.element_module_ids:
                rec.available_element_ids = rec.module_id.element_module_ids
            else:
                rec.available_element_ids = False

    @api.onchange("filiere_id")
    def _onchange_filiere_id(self):
        self.module_id = False
        self.element_module_id = False

    @api.onchange("module_id")
    def _onchange_module_id(self):
        self.element_module_id = False
        if self.module_id:
            affectations = self.env["master.affectation"].search([
                ("module_id", "=", self.module_id.id),
            ])
            enseignants = affectations.mapped("enseignant_id")
            if len(enseignants) == 1:
                self.enseignant_id = enseignants[0].id

    @api.constrains("heure_debut", "heure_fin")
    def _check_heures(self):
        for rec in self:
            if rec.heure_debut >= rec.heure_fin:
                raise ValidationError("L'heure de fin doit être supérieure à l'heure de début.")
            if rec.heure_debut < 9.0 or rec.heure_fin > 19.0:
                raise ValidationError(
                    "Les heures de cours doivent être comprises entre 09h00 et 19h00."
                )

    @api.constrains("date_start", "date_end")
    def _check_dates(self):
        for rec in self:
            if rec.date_end and rec.date_start and rec.date_end < rec.date_start:
                raise ValidationError("La date de fin doit être postérieure à la date de début.")

    def _is_holiday(self, d):
        holidays = [
            (1, 1), (1, 5), (23, 5), (1, 7), (14, 7),
            (20, 8), (21, 8), (6, 11), (18, 11), (1, 12),
        ]
        return (d.day, d.month) in holidays

    def action_generate(self):
        self.ensure_one()
        EmploiTemps = self.env["master.emploi.temps"]
        created = 0
        skipped = 0

        target_weekday = int(self.jour_semaine)
        step = 14 if self.recurrence_pattern == "biweekly" else 7

        current = self.date_start
        while current.weekday() != target_weekday:
            current += timedelta(days=1)

        while current <= self.date_end:
            if current.weekday() == 6:
                current += timedelta(days=step)
                continue
            if self.skip_holidays and self._is_holiday(current):
                current += timedelta(days=step)
                continue

            conflict_domain = [
                ("enseignant_id", "=", self.enseignant_id.id),
                ("date", "=", current),
                ("state", "!=", "annule"),
                ("heure_debut", "<", self.heure_fin),
                ("heure_fin", ">", self.heure_debut),
            ]
            if self.salle_id:
                conflict_domain.append(("salle_id", "=", self.salle_id.id))

            existing = EmploiTemps.search(conflict_domain, limit=1)
            if existing:
                skipped += 1
                current += timedelta(days=step)
                continue

            vals = {
                "filiere_id": self.filiere_id.id,
                "module_id": self.module_id.id,
                "enseignant_id": self.enseignant_id.id,
                "salle_id": self.salle_id.id if self.salle_id else False,
                "date": current,
                "heure_debut": self.heure_debut,
                "heure_fin": self.heure_fin,
                "type_seance": self.type_seance,
                "temps_regime": self.temps_regime,
                "semestre_id": self.semestre_id.id if self.semestre_id else False,
                "annee_id": self.annee_id.id if self.annee_id else False,
            }
            if self.element_module_id:
                vals["element_module_id"] = self.element_module_id.id

            try:
                EmploiTemps.create(vals)
                created += 1
            except ValidationError:
                skipped += 1

            current += timedelta(days=step)

        self.write({"created_count": created, "skipped_count": skipped})

        return {
            "type": "ir.actions.act_window",
            "name": "Séances créées",
            "res_model": "master.emploi.temps",
            "view_mode": "calendar,list,form",
            "domain": [
                ("filiere_id", "=", self.filiere_id.id),
                ("module_id", "=", self.module_id.id),
                ("date", ">=", self.date_start),
                ("date", "<=", self.date_end),
            ],
            "target": "current",
        }
