from odoo import fields, models, api


class MasterFiliere(models.Model):
    _name = "master.filiere"
    _description = "Filiere de master"
    _rec_name = "nom_filiere_fr"
    _rec_names_search = ["nom_filiere_fr", "nom_filiere_ar", "code_filiere"]

    code_filiere = fields.Char(string="Code filiere")
    cycle = fields.Selection(
        [
            ("master", "Master"),
            ("dca", "DCA (Bac+3)"),
            ("dcess", "DCESS (Bac+5)"),
        ],
        string="Cycle",
        default="master",
        required=True,
    )
    nom_filiere_fr = fields.Char(string="Nom filiere FR")
    nom_filiere_ar = fields.Char(string="Nom filiere AR")
    langue_principale = fields.Char(string="Langue principale")
    langue_document = fields.Selection(
        [
            ("fr", "Français"),
            ("ar", "Arabe"),
        ],
        string="Langue des documents",
        compute="_compute_langue_document",
    )
    departement_id = fields.Many2one("master.departement", string="Departement")
    domaine = fields.Selection(related="departement_id.domaine", string="Domaine", store=True, readonly=True)
    responsable_id = fields.Many2one("master.enseignant", string="Responsable de la filiere")
    state = fields.Selection(
        [
            ("brouillon", "Brouillon"),
            ("validee", "Validée"),
            ("accreditee", "Accréditée"),
            ("renouvelee", "2ème accréditation"),
        ],
        string="Etat",
        default="brouillon",
    )
    accreditation_ids = fields.One2many("master.accreditation", "filiere_id", string="Accréditations")
    accreditation_id = fields.Many2one(
        "master.accreditation",
        string="Accréditation principale",
        compute="_compute_accreditation_id",
        store=True,
    )
    module_ids = fields.One2many("master.module", "filiere_id", string="Modules")
    emploi_temps_ids = fields.One2many("master.emploi.temps", "filiere_id", string="Emploi du temps")
    candidaliste_ids = fields.One2many("master.candidaliste", "filiere_id", string="Candidalistes")
    emploi_temps_count = fields.Integer(string="Séances", compute="_compute_emploi_temps_count")

    # Filière divisée en deux régimes : TN = temps normal, TA = temps aménagé
    est_divisee = fields.Boolean(
        string="Filière divisée (TN / TA)",
        default=False,
        help="Cocher si la filière est gérée en deux régimes : "
             "Temps normal (TN) et Temps aménagé (TA). "
             "Les onglets et boutons seront alors séparés par régime.",
    )
    emploi_temps_tn_count = fields.Integer(string="Séances TN", compute="_compute_regime_counts")
    emploi_temps_ta_count = fields.Integer(string="Séances TA", compute="_compute_regime_counts")
    candidaliste_tn_count = fields.Integer(string="Étudiants TN", compute="_compute_regime_counts")
    candidaliste_ta_count = fields.Integer(string="Étudiants TA", compute="_compute_regime_counts")

    @api.depends("emploi_temps_ids")
    def _compute_emploi_temps_count(self):
        for record in self:
            record.emploi_temps_count = len(record.emploi_temps_ids)

    def _compute_display_name(self):
        """Affiche « CODE — nom » ; le nom arabe en priorité car c'est
        l'intitulé officiel utilisé sur le site des emplois du temps."""
        for record in self:
            name = record.nom_filiere_ar or record.nom_filiere_fr or ""
            record.display_name = (
                "%s — %s" % (record.code_filiere, name) if record.code_filiere else name
            )

    def _compute_regime_counts(self):
        Candidaliste = self.env["master.candidaliste"]
        for record in self:
            record.emploi_temps_tn_count = len(record.emploi_temps_ids.filtered(lambda s: s.temps_regime in ("normal", "les_deux")))
            record.emploi_temps_ta_count = len(record.emploi_temps_ids.filtered(lambda s: s.temps_regime in ("amenage", "les_deux")))
            record.candidaliste_tn_count = Candidaliste.search_count([("filiere_id", "=", record.id), ("temps_regime", "=", "normal")])
            record.candidaliste_ta_count = Candidaliste.search_count([("filiere_id", "=", record.id), ("temps_regime", "=", "amenage")])

    @api.depends("accreditation_ids")
    def _compute_accreditation_id(self):
        for record in self:
            record.accreditation_id = record.accreditation_ids[:1]
    
    # Champs related pour affichage dans les listes
    responsable_nom = fields.Char(related="responsable_id.nom", string="Nom Responsable", store=False)
    responsable_prenom = fields.Char(related="responsable_id.prenom", string="Prénom Responsable", store=False)
    departement_nom = fields.Char(related="departement_id.nom", string="Nom Département", store=False)
    nb_accreditations = fields.Integer(string="Nombre d'accréditations", compute="_compute_nb_accreditations")
    candidaliste_count = fields.Integer(string="Candidalistes", compute="_compute_candidaliste_count")

    @api.depends('accreditation_ids')
    def _compute_nb_accreditations(self):
        for record in self:
            record.nb_accreditations = len(record.accreditation_ids)

    @api.depends("langue_principale")
    def _compute_langue_document(self):
        for record in self:
            lang = (record.langue_principale or "").strip().lower()
            if not lang:
                record.langue_document = "fr"
                continue

            if any(token in lang for token in ("ar", "arab", "عربي", "arabe")):
                record.langue_document = "ar"
            else:
                record.langue_document = "fr"

    def _compute_candidaliste_count(self):
        Candidaliste = self.env["master.candidaliste"]
        for record in self:
            record.candidaliste_count = Candidaliste.search_count([("filiere_id", "=", record.id)])

    def action_open_candidalistes(self):
        self.ensure_one()
        xmlid = {
            "master": "gestion_des_masters.action_master_candidaliste",
            "dca": "gestion_des_masters.action_dca_candidaliste",
            "dcess": "gestion_des_masters.action_dcess_candidaliste",
        }.get(self.cycle or "master", "gestion_des_masters.action_master_candidaliste")
        action = self.env.ref(xmlid).read()[0]
        action["domain"] = [("filiere_id", "=", self.id)]
        action["name"] = f"Liste des candidats - Filiere : {self.nom_filiere_fr or ''}".strip()
        ctx = dict(self.env.context or {})
        ctx.update({"default_filiere_id": self.id})
        action["context"] = ctx
        return action

    def _action_emploi_temps_regime(self, regimes, label):
        self.ensure_one()
        action = self.env.ref("gestion_des_masters.action_master_emploi_temps_filiere").read()[0]
        action["domain"] = [("filiere_id", "=", self.id), ("temps_regime", "in", regimes)]
        action["name"] = label
        ctx = dict(self.env.context or {})
        ctx.update({"default_filiere_id": self.id, "default_temps_regime": regimes[0]})
        action["context"] = ctx
        return action

    def action_open_emploi_tn(self):
        return self._action_emploi_temps_regime(["normal", "les_deux"], "Emploi du temps - Temps normal (TN)")

    def action_open_emploi_ta(self):
        return self._action_emploi_temps_regime(["amenage", "les_deux"], "Emploi du temps - Temps aménagé (TA)")

    def _action_candidats_regime(self, regime, label):
        self.ensure_one()
        xmlid = {
            "master": "gestion_des_masters.action_master_candidaliste",
            "dca": "gestion_des_masters.action_dca_candidaliste",
            "dcess": "gestion_des_masters.action_dcess_candidaliste",
        }.get(self.cycle or "master", "gestion_des_masters.action_master_candidaliste")
        action = self.env.ref(xmlid).read()[0]
        action["domain"] = [("filiere_id", "=", self.id), ("temps_regime", "=", regime)]
        action["name"] = label
        ctx = dict(self.env.context or {})
        ctx.update({"default_filiere_id": self.id, "default_temps_regime": regime})
        action["context"] = ctx
        return action

    def action_open_etudiants_tn(self):
        return self._action_candidats_regime("normal", "Étudiants - Temps normal (TN)")

    def action_open_etudiants_ta(self):
        return self._action_candidats_regime("amenage", "Étudiants - Temps aménagé (TA)")

    def action_valider(self):
        self.write({"state": "validee"})

    def action_accrediter(self):
        for record in self:
            state = "renouvelee" if len(record.accreditation_ids) > 1 else "accreditee"
            record.state = state

    def action_remettre_brouillon(self):
        self.write({"state": "brouillon"})

    def _get_document_language(self):
        self.ensure_one()
        return self.langue_document or "fr"

    def _get_document_language_label(self):
        self.ensure_one()
        return "Arabe" if self._get_document_language() == "ar" else "Français"
