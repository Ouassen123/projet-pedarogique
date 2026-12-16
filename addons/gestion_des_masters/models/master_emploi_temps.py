from odoo import fields, models, api
from odoo.exceptions import ValidationError


class MasterEmploiTemps(models.Model):
    _name = "master.emploi.temps"
    _description = "Emploi du temps - Séance de cours"
    _rec_name = "display_name"

    filiere_id = fields.Many2one("master.filiere", string="Filière", required=True, ondelete="cascade")
    departement_id = fields.Many2one(related="filiere_id.departement_id", string="Département", store=True, readonly=True)
    module_id = fields.Many2one("master.module", string="Module", required=True,
                                 domain="[('filiere_id','=',filiere_id)]")
    element_module_id = fields.Many2one("master.element.module", string="Élément de module",
                                         domain="[('id','in',available_element_ids)]")
    available_element_ids = fields.Many2many(
        "master.element.module",
        string="Éléments disponibles",
        compute="_compute_available_elements",
    )
    enseignant_id = fields.Many2one("master.enseignant", string="Enseignant", required=True,
                                     domain="[('id','in',available_enseignant_ids)]")
    enseignant_remplacement_id = fields.Many2one(
        "master.enseignant",
        string="Professeur remplaçant",
        help="Renseigner le professeur qui a effectivement assuré la séance en cas de remplacement.",
    )
    enseignant_effectif_id = fields.Many2one(
        "master.enseignant",
        string="Professeur effectif",
        compute="_compute_enseignant_effectif",
        store=True,
        readonly=True,
    )
    available_enseignant_ids = fields.Many2many(
        "master.enseignant",
        string="Enseignants disponibles",
        compute="_compute_available_enseignants",
    )
    semestre_id = fields.Many2one("master.semestre", string="Semestre")
    annee_id = fields.Many2one("master.annee", string="Année universitaire")

    date = fields.Date(string="Date", required=True)
    jour_semaine = fields.Selection(
        [
            ("0", "Lundi"),
            ("1", "Mardi"),
            ("2", "Mercredi"),
            ("3", "Jeudi"),
            ("4", "Vendredi"),
            ("5", "Samedi"),
            ("6", "Dimanche"),
        ],
        string="Jour",
        compute="_compute_jour_semaine",
        store=True,
    )
    heure_debut = fields.Float(string="Heure début", required=True, default=9.0, help="Format 24h (ex: 8.5 = 8h30)")
    heure_fin = fields.Float(string="Heure fin", required=True, default=11.0, help="Format 24h (ex: 10.5 = 10h30)")
    duree = fields.Float(string="Durée (h)", compute="_compute_duree", store=True)

    salle_id = fields.Many2one("master.salle", string="Salle planifiée")
    salle_nom = fields.Char(related="salle_id.nom", string="Nom salle", store=False)
    salle_capacite = fields.Integer(related="salle_id.capacite", string="Capacité salle", store=False)
    salle_type = fields.Selection(related="salle_id.type_salle", string="Type de salle", store=False)
    salle_active = fields.Boolean(related="salle_id.active", string="Salle active", store=False)
    economic_conflict_ids = fields.One2many("master.economic.conflict", "session_id", string="Conflits économiques")
    economic_replacement_ids = fields.One2many("master.economic.replacement", "session_id", string="Remplacements économiques")
    color = fields.Selection(
        [
            ("0", "Rouge"),
            ("1", "Orange"),
            ("2", "Jaune"),
            ("3", "Vert clair"),
            ("4", "Vert"),
            ("5", "Bleu clair"),
            ("6", "Bleu"),
            ("7", "Violet"),
            ("8", "Rose"),
            ("9", "Marron"),
            ("10", "Gris"),
        ],
        string="Couleur",
        default="0",
    )
    calendar_color = fields.Integer(string="Couleur calendrier", compute="_compute_calendar_color", store=True)
    type_seance = fields.Selection(
        [
            ("cours", "Cours"),
            ("td", "TD"),
            ("tp", "TP"),
            ("evaluation", "Évaluation"),
        ],
        string="Type de séance",
        default="cours",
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
    # Temps aménagé = payant (service économique), temps normal = non payant
    est_payant = fields.Boolean(string="Payant", compute="_compute_est_payant", store=True)

    @api.depends("temps_regime")
    def _compute_est_payant(self):
        for rec in self:
            rec.est_payant = rec.temps_regime == "amenage"

    en_conflit = fields.Boolean(
        string="En conflit",
        compute="_compute_en_conflit",
        store=True,
        index=True,
        help="Vrai si le même enseignant ou la même salle est déjà pris sur ce créneau par une autre séance.",
    )

    state = fields.Selection(
        [
            ("planifie", "Planifié"),
            ("realise", "Réalisé"),
            ("annule", "Annulé"),
        ],
        string="Statut",
        default="planifie",
    )
    est_fixe = fields.Boolean(
        string="Séance fixe",
        default=False,
        help="Une séance fixe est intouchable : elle ne peut pas être déplacée depuis le planning hebdomadaire.",
    )

    # Champs related pour affichage
    filiere_nom = fields.Char(related="filiere_id.nom_filiere_fr", string="Nom filière", store=False)
    module_nom = fields.Char(related="module_id.nom_module", string="Nom module", store=False)
    enseignant_nom = fields.Char(related="enseignant_id.nom", string="Nom enseignant", store=False)
    enseignant_prenom = fields.Char(related="enseignant_id.prenom", string="Prénom enseignant", store=False)
    enseignant_effectif_nom = fields.Char(related="enseignant_effectif_id.nom", string="Nom enseignant effectif", store=False)
    enseignant_effectif_prenom = fields.Char(related="enseignant_effectif_id.prenom", string="Prénom enseignant effectif", store=False)
    cycle = fields.Selection(related="filiere_id.cycle", string="Cycle", store=False)

    # Présences
    presence_ids = fields.One2many("master.presence", "emploi_temps_id", string="Présences")
    effectif_admis = fields.Integer(string="Candidats admis", compute="_compute_effectif_admis")
    effectif_present = fields.Integer(string="Présents", compute="_compute_effectif_present")
    effectif_absent = fields.Integer(string="Absents", compute="_compute_effectif_absent")
    taux_presence = fields.Float(string="Taux présence (%)", compute="_compute_taux_presence")
    presences_cloturees = fields.Boolean(string="Présences clôturées", default=False)

    display_name = fields.Char(compute="_compute_display_name", store=False)
    calendar_display = fields.Char(compute="_compute_calendar_display", store=False)
    date_start_datetime = fields.Datetime(compute="_compute_date_start_datetime", store=True)
    date_stop_datetime = fields.Datetime(compute="_compute_date_stop_datetime", store=True)

    @api.depends("module_id", "element_module_id")
    def _compute_available_elements(self):
        for rec in self:
            if rec.module_id and rec.module_id.element_module_ids:
                rec.available_element_ids = rec.module_id.element_module_ids
            else:
                rec.available_element_ids = False

    @api.depends("temps_regime")
    def _compute_calendar_color(self):
        for rec in self:
            if rec.temps_regime == "amenage":
                rec.calendar_color = 8
            else:
                rec.calendar_color = 0

    @api.depends("module_id", "element_module_id")
    def _compute_available_enseignants(self):
        Affectation = self.env["master.affectation"]
        for rec in self:
            if not rec.module_id:
                rec.available_enseignant_ids = False
                continue
            domain = [("module_id", "=", rec.module_id.id)]
            if rec.element_module_id:
                domain.append(("element_module_id", "=", rec.element_module_id.id))
            affectations = Affectation.search(domain)
            rec.available_enseignant_ids = affectations.mapped("enseignant_id")

    @api.onchange("module_id")
    def _onchange_module_id(self):
        if self.module_id:
            # Réinitialiser l'élément
            self.element_module_id = False
            # Calculer les enseignants disponibles
            affectations = self.env["master.affectation"].search([
                ("module_id", "=", self.module_id.id),
            ])
            enseignants = affectations.mapped("enseignant_id")
            if len(enseignants) == 1:
                # Un seul enseignant → assignation automatique
                self.enseignant_id = enseignants[0].id
            elif len(enseignants) == 0:
                # Pas d'enseignant → on vide et on permet la création
                self.enseignant_id = False
                return {
                    "warning": {
                        "title": "Aucun enseignant",
                        "message": "Aucun enseignant n'est affecté à ce module. "
                                   "Veuillez sélectionner un enseignant ou en créer un nouveau.",
                    }
                }
            else:
                # Plusieurs enseignants → on vide pour forcer le choix
                self.enseignant_id = False
                if self.module_id.element_module_ids:
                    return {
                        "warning": {
                            "title": "Choisir un élément",
                            "message": "Ce module contient plusieurs éléments. "
                                       "Sélectionnez d'abord un élément pour filtrer les enseignants.",
                        }
                    }
                else:
                    return {
                        "warning": {
                            "title": "Choisir un enseignant",
                            "message": "Plusieurs enseignants sont affectés à ce module. "
                                       "Veuillez en sélectionner un.",
                        }
                    }

    @api.onchange("element_module_id")
    def _onchange_element_module_id(self):
        if self.element_module_id:
            affectations = self.env["master.affectation"].search([
                ("module_id", "=", self.module_id.id),
                ("element_module_id", "=", self.element_module_id.id),
            ])
            enseignants = affectations.mapped("enseignant_id")
            if len(enseignants) == 1:
                self.enseignant_id = enseignants[0].id
            elif len(enseignants) == 0:
                self.enseignant_id = False
                return {
                    "warning": {
                        "title": "Aucun enseignant",
                        "message": "Aucun enseignant n'est affecté à cet élément. "
                                   "Veuillez en sélectionner un ou en créer un nouveau.",
                    }
                }
            else:
                self.enseignant_id = False

    @api.depends("filiere_id")
    def _compute_effectif_admis(self):
        Candidaliste = self.env["master.candidaliste"]
        for rec in self:
            if rec.filiere_id:
                rec.effectif_admis = Candidaliste.search_count([
                    ("filiere_id", "=", rec.filiere_id.id),
                    ("state", "=", "admis"),
                ])
            else:
                rec.effectif_admis = 0

    @api.depends("presence_ids", "presence_ids.state")
    def _compute_effectif_present(self):
        for rec in self:
            rec.effectif_present = len(rec.presence_ids.filtered(lambda p: p.state == "present"))

    @api.depends("presence_ids", "presence_ids.state")
    def _compute_effectif_absent(self):
        for rec in self:
            rec.effectif_absent = len(rec.presence_ids.filtered(lambda p: p.state == "absent"))

    @api.depends("effectif_present", "presence_ids")
    def _compute_taux_presence(self):
        for rec in self:
            total = len(rec.presence_ids)
            if total > 0:
                rec.taux_presence = (rec.effectif_present / total) * 100
            else:
                rec.taux_presence = 0.0

    def action_generer_presences(self):
        """Génère les lignes de présence pour tous les candidats admis de la filière."""
        Candidaliste = self.env["master.candidaliste"]
        Presence = self.env["master.presence"]
        for rec in self:
            if rec.presences_cloturees:
                raise ValidationError(
                    "Les présences sont déjà clôturées pour cette séance. Réouvrez-les avant de générer ou modifier la liste."
                )
            existing = rec.presence_ids.mapped("candidaliste_id.id")
            candidats = Candidaliste.search([
                ("filiere_id", "=", rec.filiere_id.id),
                ("state", "=", "admis"),
                ("id", "not in", existing),
            ])
            for cand in candidats:
                Presence.create({
                    "emploi_temps_id": rec.id,
                    "candidaliste_id": cand.id,
                    "state": "attente",
                })

    def action_marquer_tous_presents(self):
        for rec in self:
            if rec.presences_cloturees:
                raise ValidationError("Impossible de modifier les présences : la séance est clôturée.")
            rec.presence_ids.write({"state": "present"})

    def action_marquer_tous_absents(self):
        for rec in self:
            if rec.presences_cloturees:
                raise ValidationError("Impossible de modifier les présences : la séance est clôturée.")
            rec.presence_ids.write({"state": "absent"})

    def action_cloturer_presences(self):
        for rec in self:
            rec.write({"presences_cloturees": True})

    def action_rouvrir_presences(self):
        for rec in self:
            rec.write({"presences_cloturees": False})

    def action_print_presence_sheet(self):
        self.ensure_one()
        return self.env.ref("gestion_des_masters.action_report_presence_sheet").report_action(self)

    def action_open_bulk_presence_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Présences groupées",
            "res_model": "master.presence.bulk.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"active_id": self.id, "active_model": self._name},
        }

    def get_presence_groups(self):
        self.ensure_one()
        grouped = {}
        ordered_lines = self.presence_ids.sorted(
            lambda line: (
                line.groupe_etude or "",
                line.candidaliste_id.nom or "",
                line.candidaliste_id.prenom or "",
                line.candidaliste_id.num_dossier or "",
            )
        )
        for line in ordered_lines:
            key = line.groupe_etude or "Sans groupe"
            grouped.setdefault(key, self.env["master.presence"])
            grouped[key] |= line
        return [(group_name, lines) for group_name, lines in grouped.items()]

    @api.depends("date")
    def _compute_jour_semaine(self):
        for rec in self:
            if rec.date:
                rec.jour_semaine = str(rec.date.weekday())
            else:
                rec.jour_semaine = False

    @api.depends("heure_debut", "heure_fin")
    def _compute_duree(self):
        for rec in self:
            rec.duree = rec.heure_fin - rec.heure_debut

    @api.depends("enseignant_id", "enseignant_remplacement_id")
    def _compute_enseignant_effectif(self):
        for rec in self:
            rec.enseignant_effectif_id = rec.enseignant_remplacement_id or rec.enseignant_id

    @api.depends("module_id", "enseignant_id", "enseignant_remplacement_id", "enseignant_effectif_id", "date", "heure_debut", "heure_fin")
    def _compute_display_name(self):
        for rec in self:
            debut = rec._float_to_time_string(rec.heure_debut)
            fin = rec._float_to_time_string(rec.heure_fin)
            enseignant = f"{rec.enseignant_effectif_prenom or ''} {rec.enseignant_effectif_nom or ''}".strip()
            room = f" - {rec.salle_nom}" if rec.salle_nom else ""
            session_type = dict(self._fields["type_seance"].selection).get(rec.type_seance, "")
            rec.display_name = (
                f"{session_type or 'Séance'} | {rec.module_nom or ''}"
                f" | {enseignant or 'Enseignant'}"
                f" | {debut}-{fin}{room}"
            )

    @api.onchange("type_seance")
    def _onchange_type_seance(self):
        if self.type_seance == "cours":
            self.color = "6"
        elif self.type_seance == "td":
            self.color = "4"
        elif self.type_seance == "tp":
            self.color = "1"
        elif self.type_seance == "evaluation":
            self.color = "0"

    def _float_to_time_string(self, value):
        hours = int(value or 0)
        minutes = int(round(((value or 0) - hours) * 60))
        if minutes == 60:
            hours += 1
            minutes = 0
        return f"{hours:02d}:{minutes:02d}"

    @api.depends("module_id", "enseignant_id", "enseignant_remplacement_id", "enseignant_effectif_id", "salle_id", "type_seance")
    def _compute_calendar_display(self):
        type_labels = {
            "cours": "📘 Cours",
            "td": "🧩 TD",
            "tp": "🛠️ TP",
            "evaluation": "📝 Évaluation",
        }
        for rec in self:
            parts = []
            if rec.module_nom:
                parts.append(rec.module_nom)
            if rec.enseignant_effectif_prenom or rec.enseignant_effectif_nom:
                name = f"{rec.enseignant_effectif_prenom or ''} {rec.enseignant_effectif_nom or ''}".strip()
                parts.append(name)
            if rec.salle_nom:
                parts.append(f"Salle {rec.salle_nom}")
            type_label = type_labels.get(rec.type_seance, "")
            if type_label:
                parts.append(f"[{type_label}]")
            rec.calendar_display = " | ".join(parts)

    @api.depends("date", "heure_debut")
    def _compute_date_start_datetime(self):
        from datetime import datetime, timedelta
        for rec in self:
            if rec.date:
                base = datetime.combine(rec.date, datetime.min.time())
                rec.date_start_datetime = base + timedelta(hours=rec.heure_debut)
            else:
                rec.date_start_datetime = False

    @api.depends("date", "heure_fin")
    def _compute_date_stop_datetime(self):
        from datetime import datetime, timedelta
        for rec in self:
            if rec.date:
                base = datetime.combine(rec.date, datetime.min.time())
                rec.date_stop_datetime = base + timedelta(hours=rec.heure_fin)
            else:
                rec.date_stop_datetime = False

    @api.constrains("heure_debut", "heure_fin")
    def _check_heures(self):
        for rec in self:
            if rec.heure_debut >= rec.heure_fin:
                raise ValidationError("L'heure de fin doit être supérieure à l'heure de début.")
            if rec.heure_debut < 8.0 or rec.heure_fin > 21.5:
                raise ValidationError(
                    "Les heures de cours doivent être comprises entre 08h00 et 21h30 "
                    "(heures d'ouverture de l'établissement, temps aménagé inclus)."
                )

    @api.constrains("date")
    def _check_jour_ouvrable(self):
        for rec in self:
            if rec.date and rec.date.weekday() == 6:
                raise ValidationError(
                    "Impossible de planifier une séance le dimanche. "
                    "Les jours ouvrables sont du lundi au samedi."
                )

    @api.constrains("date", "enseignant_id", "heure_debut", "heure_fin")
    def _check_conflit_enseignant(self):
        if self.env.context.get("ignore_conflits"):
            return
        for rec in self:
            domain = [
                ("enseignant_id", "=", rec.enseignant_id.id),
                ("date", "=", rec.date),
                ("id", "!=", rec.id),
                ("state", "!=", "annule"),
                ("heure_debut", "<", rec.heure_fin),
                ("heure_fin", ">", rec.heure_debut),
            ]
            conflits = self.search(domain)
            if conflits:
                raise ValidationError(
                    f"Conflit horaire pour l'enseignant {rec.enseignant_prenom or ''} {rec.enseignant_nom or ''} "
                    f"le {rec.date} : une autre séance est déjà planifiée sur ce créneau."
                )

    @api.constrains("date", "salle_id", "heure_debut", "heure_fin")
    def _check_conflit_salle(self):
        if self.env.context.get("ignore_conflits"):
            return
        for rec in self:
            if not rec.salle_id:
                continue
            domain = [
                ("salle_id", "=", rec.salle_id.id),
                ("date", "=", rec.date),
                ("id", "!=", rec.id),
                ("state", "!=", "annule"),
                ("heure_debut", "<", rec.heure_fin),
                ("heure_fin", ">", rec.heure_debut),
            ]
            conflits = self.search(domain)
            if conflits:
                raise ValidationError(
                    f"Conflit de salle : {rec.salle_id.nom} est déjà occupée "
                    f"le {rec.date} sur ce créneau horaire par une autre séance."
                )
            occ = self.env["master.salle.occupation"].sudo().search(
                [
                    ("salle_id", "=", rec.salle_id.id),
                    ("jour_semaine", "=", str(rec.date.weekday())),
                    ("heure_debut", "<", rec.heure_fin),
                    ("heure_fin", ">", rec.heure_debut),
                ],
                limit=1,
            )
            if occ:
                raise ValidationError(
                    f"Conflit de salle : {rec.salle_id.nom} est occupée chaque "
                    f"{dict(occ._fields['jour_semaine'].selection).get(occ.jour_semaine)} "
                    f"sur ce créneau par « {occ.display_name} » ({occ.professeur or 'licence'})."
                )

    @api.constrains("type_seance", "salle_id")
    def _check_compatibilite_salle(self):
        for rec in self:
            if not rec.salle_id:
                continue

            salle = rec.salle_id
            equipement = (salle.equipement or "").lower()
            type_salle = salle.type_salle or ""

            if not salle.active:
                raise ValidationError(
                    f"La salle {salle.nom} est inactive. Choisissez une salle disponible."
                )

            if rec.type_seance == "tp":
                if type_salle not in ("tp", "amphi"):
                    raise ValidationError(
                        f"Les séances de TP doivent être planifiées dans une salle de TP ou un amphithéâtre."
                    )
                if "datashow" not in equipement:
                    raise ValidationError(
                        f"La séance de TP en {salle.nom} nécessite un datashow."
                    )

            elif rec.type_seance == "evaluation":
                if type_salle not in ("evaluation", "amphi"):
                    raise ValidationError(
                        f"Les évaluations doivent être planifiées dans une salle d'examen ou un amphithéâtre."
                    )

            elif rec.type_seance == "cours":
                if type_salle == "tp" and "datashow" not in equipement:
                    raise ValidationError(
                        f"La salle {salle.nom} doit disposer d'un datashow pour accueillir ce cours."
                    )

            elif rec.type_seance == "td":
                if type_salle == "evaluation":
                    raise ValidationError(
                        f"Une salle d'examen ne peut pas être utilisée pour une séance de TD."
                    )

    @api.constrains("enseignant_id", "enseignant_remplacement_id")
    def _check_remplacement_enseignant(self):
        for rec in self:
            if rec.enseignant_remplacement_id and rec.enseignant_remplacement_id == rec.enseignant_id:
                raise ValidationError(
                    "Le professeur remplaçant doit être différent du professeur initial."
                )

    def action_realiser(self):
        self.write({"state": "realise"})

    def action_annuler(self):
        self.write({"state": "annule"})

    def action_replanifier(self):
        self.write({"state": "planifie"})

    def action_signaler_conflit_economique(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouveau conflit économique',
            'res_model': 'master.economic.conflict',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_enseignant_id': self.enseignant_id.id,
                'default_session_id': self.id,
                'default_type_conflict': 'validation',
                'default_description': f'Conflit détecté pour la séance du {self.date}',
            },
        }

    def action_proposer_remplacement(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouveau remplacement',
            'res_model': 'master.economic.replacement',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_enseignant_initial_id': self.enseignant_id.id,
                'default_session_id': self.id,
            },
        }

    def _prepare_economic_intervention_line_vals(self):
        self.ensure_one()
        matiere = self.element_module_id.display_name if self.element_module_id else (self.module_id.display_name if self.module_id else "")
        reference = f"{self.module_nom or 'Séance'} - {self.date or ''}"
        if self.enseignant_effectif_prenom or self.enseignant_effectif_nom:
            reference = f"{reference} - {self.enseignant_effectif_prenom or ''} {self.enseignant_effectif_nom or ''}".strip()
        return {
            "name": reference,
            "session_id": self.id,
            "heures_cahier_charge": 50.0,
            "matiere": matiere,
        }

    def _sync_economic_intervention_line(self):
        Line = self.env["master.economic.intervention.line"].sudo()
        for session in self.sudo():
            line = Line.search([("session_id", "=", session.id)], limit=1)
            should_exist = session.state == "realise" and session.est_payant
            if should_exist:
                vals = session._prepare_economic_intervention_line_vals()
                if line:
                    line.write(vals)
                else:
                    Line.create(vals)
            elif line:
                line.unlink()

    @api.depends("date", "enseignant_id", "salle_id", "heure_debut", "heure_fin", "state")
    def _compute_en_conflit(self):
        for rec in self:
            rec.en_conflit = rec._has_overlap()

    def _has_overlap(self):
        self.ensure_one()
        if not self.date or self.state == "annule" or not self.heure_fin:
            return False
        clauses = []
        if self.enseignant_id:
            clauses.append(("enseignant_id", "=", self.enseignant_id.id))
        if self.salle_id:
            clauses.append(("salle_id", "=", self.salle_id.id))
        if not clauses:
            return False
        domain = [
            ("id", "!=", self._origin.id or self.id),
            ("date", "=", self.date),
            ("state", "!=", "annule"),
            ("heure_debut", "<", self.heure_fin),
            ("heure_fin", ">", self.heure_debut),
        ] + ["|"] * (len(clauses) - 1) + clauses
        return bool(self.sudo().search_count(domain))

    def _conflict_neighbors(self):
        """Séances du même jour partageant enseignant ou salle : leur indicateur doit être recalculé."""
        dates = self.mapped("date")
        teachers = self.mapped("enseignant_id").ids
        rooms = self.mapped("salle_id").ids
        if not dates or not (teachers or rooms):
            return self.browse()
        domain = [("date", "in", dates)] + ["|"] + [("enseignant_id", "in", teachers)] + [("salle_id", "in", rooms)]
        return self.sudo().search(domain) - self

    def _refresh_conflict_neighbors(self, neighbors):
        if neighbors:
            self.env.add_to_compute(self._fields["en_conflit"], neighbors)

    @api.model_create_multi
    def create(self, vals_list):
        sessions = super().create(vals_list)
        sessions._refresh_conflict_neighbors(sessions._conflict_neighbors())
        if not self.env.context.get("skip_economic_intervention_sync"):
            sessions._sync_economic_intervention_line()
        return sessions

    def write(self, vals):
        keys = {"date", "enseignant_id", "salle_id", "heure_debut", "heure_fin", "state"}
        track = bool(keys & set(vals))
        before = self._conflict_neighbors() if track else self.browse()
        res = super().write(vals)
        if track:
            self._refresh_conflict_neighbors(before | self._conflict_neighbors())
        if not self.env.context.get("skip_economic_intervention_sync"):
            self._sync_economic_intervention_line()
        return res

    def unlink(self):
        Line = self.env["master.economic.intervention.line"].sudo()
        line_ids = Line.search([("session_id", "in", self.ids)])
        neighbors = self._conflict_neighbors()
        res = super().unlink()
        if line_ids:
            line_ids.unlink()
        if neighbors:
            neighbors.exists()._refresh_conflict_neighbors(neighbors.exists())
        return res

    def action_signaler_conflit_economique(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouveau conflit économique',
            'res_model': 'master.economic.conflict',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_enseignant_id': self.enseignant_id.id,
                'default_session_id': self.id,
                'default_type_conflict': 'validation',
                'default_description': f'Conflit détecté pour la séance du {self.date}',
            },
        }

    def action_proposer_remplacement(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouveau remplacement',
            'res_model': 'master.economic.replacement',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_enseignant_initial_id': self.enseignant_id.id,
                'default_session_id': self.id,
            },
        }
