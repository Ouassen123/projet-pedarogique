from odoo import api, fields, models

class MasterConventionStage(models.Model):
    _name = "master.convention.stage"
    _description = "Convention de stage"
    _order = "date_demande desc, id desc"
    _rec_name = "name"

    name = fields.Char(string="Titre", compute="_compute_name", store=True)

    date_demande = fields.Date(string="Date demande", default=fields.Date.context_today, required=True)

    filiere_id = fields.Many2one("master.filiere", string="Filière")

    etudiant_id = fields.Many2one("master.candidaliste", string="Étudiant")
    etudiant_nom = fields.Char(string="Nom et prénom", required=True)
    etudiant_adresse = fields.Char(string="Adresse étudiant")
    etudiant_tel = fields.Char(string="Tel étudiant")
    etudiant_email = fields.Char(string="Email étudiant")

    organisme_nom = fields.Char(string="Raison sociale", required=True)
    organisme_adresse = fields.Char(string="Adresse organisme")
    organisme_tel = fields.Char(string="Tel organisme")
    organisme_fax = fields.Char(string="Fax")
    organisme_site = fields.Char(string="Site Web")
    organisme_email = fields.Char(string="Email organisme")
    organisme_representant = fields.Char(string="Représenté(e) par")

    annee_universitaire = fields.Char(string="Année universitaire")
    stage_theme = fields.Char(string="Thème du stage")
    stage_date_debut = fields.Date(string="Date début")
    stage_date_fin = fields.Date(string="Date fin")

    lieu_signature = fields.Char(string="Fait à")
    date_signature = fields.Date(string="Le", default=fields.Date.context_today)

    state = fields.Selection(
        [
            ("brouillon", "Brouillon"),
            ("imprimee", "Imprimée"),
        ],
        string="État",
        default="brouillon",
    )

    @api.depends("filiere_id", "etudiant_nom", "date_demande")
    def _compute_name(self):
        for record in self:
            filiere_name = record.filiere_id.nom_filiere_fr if record.filiere_id else ""
            etudiant_name = record.etudiant_nom or ""
            record.name = (f"Convention de stage - {filiere_name} - {etudiant_name}").strip(" -")

    @api.onchange("etudiant_id")
    def _onchange_etudiant_id(self):
        for record in self:
            if not record.etudiant_id:
                continue
            record.etudiant_nom = " ".join(
                [x for x in [record.etudiant_id.nom, record.etudiant_id.prenom] if x]
            ).strip() or record.etudiant_nom
            record.etudiant_tel = record.etudiant_id.telephone or record.etudiant_tel
            record.etudiant_email = record.etudiant_id.email or record.etudiant_email
            record.filiere_id = record.etudiant_id.filiere_id or record.filiere_id

    def action_print_convention(self):
        self.ensure_one()
        self.state = "imprimee"
        return self.env.ref("gestion_des_masters.action_report_convention_stage").report_action(self)
