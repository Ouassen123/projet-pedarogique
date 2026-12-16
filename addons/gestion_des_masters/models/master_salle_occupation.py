# -*- coding: utf-8 -*-
"""Occupation récurrente des salles par les programmes hors Masters
(Licences, etc.) — importée de l'application officielle MasterTime / du site.

Une ligne = un cours hebdomadaire : même jour et même heure chaque semaine.
Ces occupations rendent la salle (et le professeur) indisponibles pour le
planning des masters, notamment dans l'assistant « Déplacer une séance ».
"""
from odoo import api, fields, models


def normalize_ar_name(name):
    """Normalise un nom arabe pour comparer deux orthographes
    (variantes d'alef, ya, hamza, espaces multiples)."""
    s = (name or "").strip()
    for a, b in [("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ٱ", "ا"), ("ى", "ي"), ("ؤ", "و"), ("ئ", "ي")]:
        s = s.replace(a, b)
    return "".join(ch for ch in s if ch.isalnum()).lower()


class MasterSalleOccupation(models.Model):
    _name = "master.salle.occupation"
    _description = "Occupation de salle (Licence et autres programmes)"
    _order = "jour_semaine, heure_debut"

    programme = fields.Char(string="Programme", required=True, index=True)
    groupe = fields.Char(string="Groupe")
    module = fields.Char(string="Module")
    professeur = fields.Char(string="Professeur")
    salle_id = fields.Many2one("master.salle", string="Salle", required=True, index=True)
    jour_semaine = fields.Selection(
        [
            ("0", "Lundi"),
            ("1", "Mardi"),
            ("2", "Mercredi"),
            ("3", "Jeudi"),
            ("4", "Vendredi"),
            ("5", "Samedi"),
        ],
        string="Jour",
        required=True,
        index=True,
    )
    heure_debut = fields.Float(string="Heure début", required=True)
    heure_fin = fields.Float(string="Heure fin", required=True)
    source = fields.Char(string="Source")

    def _compute_display_name(self):
        for rec in self:
            label = rec.programme or ""
            if rec.groupe:
                label += " (%s)" % rec.groupe
            if rec.module:
                label += " — " + rec.module
            rec.display_name = label
