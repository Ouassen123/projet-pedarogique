from odoo import api, fields, models

from . import formation_du_import_wizard


class FormationDUSession(models.Model):
    _name = "formation.du.session"
    _description = "Session de formation continue (DU)"
    _order = "annee_session desc, id desc"

    name = fields.Char(compute="_compute_name", store=True)

    company_id = fields.Many2one(
        "res.company",
        string="Société",
        required=True,
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Devise",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )

    filiere_id = fields.Many2one(
        "master.filiere",
        string="Formation (DU)",
        required=True,
        ondelete="restrict",
    )
    cycle = fields.Selection(related="filiere_id.cycle", store=True, readonly=True)

    annee_session = fields.Char(string="Session", required=True, default=lambda self: str(fields.Date.today().year))

    duree_formation_mois = fields.Integer(string="Durée de la formation (en mois)")
    frais_inscription_diplome = fields.Monetary(
        string="Frais d'inscription par diplôme",
        currency_field="currency_id",
    )
    volume_horaire = fields.Integer(string="Volume horaire de la formation")

    inscription_ids = fields.One2many(
        "formation.du.inscription",
        "session_id",
        string="Inscrits",
    )

    total_inscrits = fields.Integer(string="Total des inscrits", compute="_compute_total_inscrits")

    @api.depends("filiere_id", "annee_session")
    def _compute_name(self):
        for record in self:
            filiere = record.filiere_id.nom_filiere_fr or ""
            record.name = (f"{filiere} - Session {record.annee_session}" if record.annee_session else filiere) or str(record.id)

    def _compute_total_inscrits(self):
        for record in self:
            record.total_inscrits = len(record.inscription_ids)

    def action_print_liste_inscrits(self):
        self.ensure_one()
        return self.env.ref("gestion_des_masters.action_report_liste_inscrits_du").report_action(self)


class FormationDUInscription(models.Model):
    _name = "formation.du.inscription"
    _description = "Inscription à une formation continue (DU)"
    _order = "id"

    session_id = fields.Many2one(
        "formation.du.session",
        string="Session",
        required=True,
        ondelete="cascade",
    )
    company_id = fields.Many2one(related="session_id.company_id", store=True, readonly=True)

    filiere_id = fields.Many2one(related="session_id.filiere_id", store=True, readonly=True)
    cycle = fields.Selection(related="session_id.cycle", store=True, readonly=True)

    etudiant_id = fields.Many2one(
        "master.candidaliste",
        string="Étudiant",
        required=True,
        ondelete="restrict",
    )

    nom = fields.Char(related="etudiant_id.nom", readonly=True)
    prenom = fields.Char(related="etudiant_id.prenom", readonly=True)
    date_naissance = fields.Date(related="etudiant_id.date_naissance", readonly=True)
    cin = fields.Char(related="etudiant_id.cin", readonly=True)
    cne = fields.Char(related="etudiant_id.cne", readonly=True)
    annee_obtention_bac = fields.Char(related="etudiant_id.annee_obtention_bac", readonly=True)
    handicap = fields.Char(related="etudiant_id.handicap", readonly=True)

    valide_diplome = fields.Boolean(related="etudiant_id.valide_diplome", string="Validée", readonly=False)

    nationalite = fields.Char(string="Nationalité", default="MAROCAINE")

    diplome_acces = fields.Char(string="Diplôme d'accès")

    type_inscription = fields.Selection(
        [
            ("nouveau", "Nouveau"),
            ("reinscrit", "Réinscrit"),
        ],
        string="Type d'inscription",
        default="nouveau",
        required=True,
    )

    genre = fields.Char(string="Genre", compute="_compute_genre")

    _uniq_session_etudiant = models.Constraint(
        "UNIQUE (session_id, etudiant_id)",
        "Cet étudiant est déjà inscrit dans cette session.",
    )

    @api.depends("etudiant_id.sexe")
    def _compute_genre(self):
        mapping = {"masculin": "M", "feminin": "F"}
        for record in self:
            record.genre = mapping.get(record.etudiant_id.sexe) or ""

    @api.onchange("etudiant_id", "session_id")
    def _onchange_etudiant_id(self):
        for record in self:
            if not record.etudiant_id:
                continue
            if record.diplome_acces:
                continue
            cycle = record.cycle
            if cycle == "dca":
                record.diplome_acces = record.etudiant_id.diplome_bac2
            elif cycle == "dcess":
                record.diplome_acces = record.etudiant_id.diplome_bac3
            else:
                record.diplome_acces = record.etudiant_id.diplome_bac3 or record.etudiant_id.diplome_bac2

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            if record.etudiant_id and not record.diplome_acces:
                record._onchange_etudiant_id()
        return records
