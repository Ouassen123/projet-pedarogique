# -*- coding: utf-8 -*-
"""Assistant « Déplacer une séance » du planning hebdomadaire.

Le gestionnaire choisit une séance non fixe de la semaine affichée, le système
propose les créneaux où l'enseignant est libre ET où au moins une salle est
libre, puis il choisit le créneau et la salle. La séance déplacée occupe le
nouveau créneau (aucun autre master ne peut le prendre) et l'ancien créneau
redevient libre — uniquement pour cette semaine, car chaque séance est datée.
"""
from datetime import timedelta

from odoo import fields, models, api
from odoo.exceptions import UserError

from .master_salle_occupation import normalize_ar_name


JOURS_FR = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


class MasterEmploiTempsCreneau(models.TransientModel):
    _name = "master.emploi.temps.creneau"
    _description = "Créneau libre proposé"
    _rec_name = "display_name"
    _order = "date, heure_debut"

    wizard_id = fields.Many2one("master.emploi.temps.deplacer.wizard", ondelete="cascade")
    date = fields.Date()
    jour_label = fields.Char(string="Jour")
    heure_debut = fields.Float()
    heure_fin = fields.Float()
    salle_libre_ids = fields.Many2many("master.salle", string="Salles libres")
    display_name = fields.Char(compute="_compute_display_name")

    def _compute_display_name(self):
        for rec in self:
            if rec.date:
                rec.display_name = "%s %s — %02d:%02d à %02d:%02d (%d salle(s) libre(s))" % (
                    rec.jour_label or "",
                    rec.date.strftime("%d/%m"),
                    int(rec.heure_debut), round((rec.heure_debut % 1) * 60),
                    int(rec.heure_fin), round((rec.heure_fin % 1) * 60),
                    len(rec.salle_libre_ids),
                )
            else:
                rec.display_name = ""


class MasterEmploiTempsDeplacerWizard(models.TransientModel):
    _name = "master.emploi.temps.deplacer.wizard"
    _description = "Déplacer une séance (créneau libre)"

    week_start = fields.Date(string="Semaine du", required=True)
    filiere_id = fields.Many2one("master.filiere", string="Filière")
    session_id = fields.Many2one(
        "master.emploi.temps",
        string="Séance à déplacer",
        help="Seules les séances de la semaine non déclarées « fixes » sont proposées.",
    )
    available_session_ids = fields.Many2many(
        "master.emploi.temps",
        compute="_compute_available_session_ids",
        string="Séances déplaçables",
    )
    session_info = fields.Char(string="Séance choisie", compute="_compute_session_info")
    creneau_ids = fields.One2many("master.emploi.temps.creneau", "wizard_id", string="Créneaux libres")
    creneau_id = fields.Many2one("master.emploi.temps.creneau", string="Nouveau créneau")
    salle_id = fields.Many2one("master.salle", string="Salle")
    creneau_salle_ids = fields.Many2many(related="creneau_id.salle_libre_ids")

    def _session_domain(self):
        self.ensure_one()
        domain = [
            ("date", ">=", self.week_start),
            ("date", "<=", self.week_start + timedelta(days=6)),
            ("state", "!=", "annule"),
            ("est_fixe", "=", False),
        ]
        if self.filiere_id:
            domain.append(("filiere_id", "=", self.filiere_id.id))
        return domain

    @api.depends("week_start", "filiere_id")
    def _compute_available_session_ids(self):
        ET = self.env["master.emploi.temps"]
        for rec in self:
            rec.available_session_ids = ET.search(rec._session_domain()) if rec.week_start else False

    @api.depends("session_id")
    def _compute_session_info(self):
        for rec in self:
            s = rec.session_id
            if not s:
                rec.session_info = ""
                continue
            rec.session_info = "%s %s, %02d:%02d–%02d:%02d — %s — %s (%s)" % (
                JOURS_FR[s.date.weekday()],
                s.date.strftime("%d/%m/%Y"),
                int(s.heure_debut), round((s.heure_debut % 1) * 60),
                int(s.heure_fin), round((s.heure_fin % 1) * 60),
                s.module_nom or "",
                "%s %s" % (s.enseignant_effectif_prenom or "", s.enseignant_effectif_nom or ""),
                s.salle_nom or "pas de salle",
            )

    def _build_creneaux(self):
        """(Re)crée les lignes de créneaux libres : enregistrements réels en base
        (le champ many2one ne peut pas proposer des lignes virtuelles)."""
        self.ensure_one()
        Creneau = self.env["master.emploi.temps.creneau"].sudo()
        wid = self._origin.id or self.id
        Creneau.search([("wizard_id", "=", wid)]).unlink()
        if not (self.session_id and self.week_start):
            return
        s = self.session_id
        teacher = s.enseignant_effectif_id or s.enseignant_id
        duree = s.heure_fin - s.heure_debut
        ET = self.env["master.emploi.temps"].sudo()
        salles = self.env["master.salle"].search([("active", "=", True)])
        # occupations récurrentes des licences (toutes salles / profs, par jour)
        occs = self.env["master.salle.occupation"].sudo().search([])
        occ_by_wd = {}
        for o in occs:
            occ_by_wd.setdefault(o.jour_semaine, []).append(o)
        teacher_norm = normalize_ar_name(
            "%s %s" % (teacher.prenom or "", teacher.nom or "") if teacher else ""
        )
        # mêmes départs horaires que le planning officiel, jusqu'à 20h
        for day_offset in range(6):
            day = self.week_start + timedelta(days=day_offset)
            occ_day = occ_by_wd.get(str(day.weekday()), [])
            for debut in (8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0):
                fin = debut + duree
                if fin > 22.0:
                    continue
                overlap = [
                    ("id", "!=", s.id),
                    ("date", "=", day),
                    ("state", "!=", "annule"),
                    ("heure_debut", "<", fin),
                    ("heure_fin", ">", debut),
                ]
                if teacher and ET.search_count(overlap + [("enseignant_id", "=", teacher.id)]):
                    continue  # professeur déjà pris
                occ_overlap = [
                    o for o in occ_day
                    if o.heure_debut < fin and o.heure_fin > debut
                ]
                if teacher_norm and any(
                    normalize_ar_name(o.professeur) == teacher_norm for o in occ_overlap
                ):
                    continue  # professeur déjà pris par une licence
                busy_rooms = ET.search(overlap + [("salle_id", "!=", False)]).mapped("salle_id")
                lic_rooms = self.env["master.salle"].browse(
                    [o.salle_id.id for o in occ_overlap if o.salle_id]
                )
                libres = salles - busy_rooms - lic_rooms
                if libres:
                    Creneau.create({
                        "wizard_id": wid,
                        "date": day,
                        "jour_label": JOURS_FR[day.weekday()],
                        "heure_debut": debut,
                        "heure_fin": fin,
                        "salle_libre_ids": [(6, 0, libres.ids)],
                    })

    @api.onchange("session_id")
    def _onchange_session_id(self):
        self.creneau_id = False
        self._build_creneaux()
        wid = self._origin.id or self.id
        self.creneau_ids = self.env["master.emploi.temps.creneau"].sudo().search(
            [("wizard_id", "=", wid)]
        )

    def action_chercher_creneaux(self):
        """Bouton de secours : recalcule les créneaux et rouvre le formulaire."""
        self.ensure_one()
        self._build_creneaux()
        return {
            "type": "ir.actions.act_window",
            "name": "Déplacer une séance",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }

    @api.onchange("creneau_id")
    def _onchange_creneau_id(self):
        """Pré-remplit la salle si le créneau n'en a qu'une ; vide sinon."""
        if self.salle_id and self.salle_id not in self.creneau_salle_ids:
            self.salle_id = False
        if self.creneau_id and len(self.creneau_salle_ids) == 1:
            self.salle_id = self.creneau_salle_ids

    def action_deplacer(self):
        self.ensure_one()
        s = self.session_id
        if not s:
            raise UserError("Choisissez une séance à déplacer.")
        if s.est_fixe:
            raise UserError("Cette séance est déclarée « fixe » : elle ne peut pas être déplacée.")
        if not self.creneau_id:
            raise UserError("Choisissez un nouveau créneau.")
        if not self.salle_id:
            raise UserError("Choisissez une salle libre.")
        c = self.creneau_id
        if self.salle_id not in c.salle_libre_ids:
            raise UserError("Cette salle n'est pas libre sur ce créneau.")
        old = {"date": s.date, "heure_debut": s.heure_debut, "heure_fin": s.heure_fin, "salle_id": s.salle_id.id}
        salle = self.salle_id._origin or self.salle_id
        s.write({
            "date": c.date,
            "heure_debut": c.heure_debut,
            "heure_fin": c.heure_fin,
            "salle_id": salle.id,
        })
        if s._has_overlap():
            s.write(old)
            raise UserError("Le créneau choisi est en conflit : aucun déplacement n'a été fait.")
        return {"type": "ir.actions.act_window_close"}
