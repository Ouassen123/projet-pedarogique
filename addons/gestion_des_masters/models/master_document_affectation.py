from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MasterDocumentAffectation(models.Model):
    _name = "master.document.affectation"
    _description = "Document d'affectation"
    _rec_name = "nom_document"
    _order = "date_creation desc"

    nom_document = fields.Char(string="Nom du document", required=True)
    type_document = fields.Selection(
        [
            ("passation", "Passation"),
            ("resignation", "Résignation"),
            ("renonciation", "Renonciation à l'enseignement"),
            ("pv", "PV"),
            ("autre", "Autre"),
        ],
        string="Type",
        required=True,
        default="passation",
    )

    affectation_id = fields.Many2one(
        "master.affectation", string="Affectation", required=True, ondelete="cascade"
    )
    module_id = fields.Many2one(
        related="affectation_id.module_id", string="Module", store=True, readonly=True
    )
    filiere_id = fields.Many2one(
        related="module_id.filiere_id", string="Filière", store=True, readonly=True
    )
    accreditation_id = fields.Many2one(
        related="module_id.accreditation_id",
        string="Accréditation",
        store=True,
        readonly=True,
    )
    departement_id = fields.Many2one(
        related="module_id.filiere_id.departement_id",
        string="Département",
        store=True,
        readonly=True,
    )
    annee_id = fields.Many2one(
        related="module_id.annee_id", string="Année", store=True, readonly=True
    )
    enseignant_id = fields.Many2one(
        related="affectation_id.enseignant_id",
        string="Enseignant",
        store=True,
        readonly=True,
    )
    enseignant_to_id = fields.Many2one(
        "master.enseignant",
        string="Transféré à",
        help="Renseigner le professeur destinataire uniquement en cas de passation.",
    )
    element_module_id = fields.Many2one(
        related="affectation_id.element_module_id",
        string="Élément",
        store=True,
        readonly=True,
    )

    date_creation = fields.Date(string="Date", default=fields.Date.today)
    date_signature = fields.Date(string="Date de signature")

    measure_count = fields.Integer(string="Nombre", default=1, readonly=True, group_operator="sum")

    fichier = fields.Binary(string="Fichier", required=True, attachment=True)
    fichier_nom = fields.Char(string="Nom du fichier")
    fichier_signe = fields.Binary(string="Fichier signé", attachment=True)
    fichier_signe_nom = fields.Char(string="Nom du fichier signé")

    langue_document = fields.Selection(
        [
            ("fr", "Français"),
            ("ar", "Arabe"),
        ],
        string="Langue du document",
        compute="_compute_langue_document",
        store=True,
        readonly=True,
    )

    description = fields.Text(string="Description")
    actif = fields.Boolean(string="Actif", default=True)

    @api.constrains("type_document", "enseignant_to_id", "enseignant_id")
    def _check_passation(self):
        for rec in self:
            if rec.type_document == "passation":
                if not rec.enseignant_to_id:
                    raise ValidationError(
                        "Pour une passation, veuillez renseigner le professeur destinataire (Transféré à)."
                    )
                if rec.enseignant_to_id == rec.enseignant_id:
                    raise ValidationError(
                        "Le professeur destinataire doit être différent du professeur source."
                    )

    @api.depends("filiere_id", "filiere_id.langue_principale")
    def _compute_langue_document(self):
        for rec in self:
            if rec.filiere_id and rec.filiere_id._get_document_language() == "ar":
                rec.langue_document = "ar"
            else:
                rec.langue_document = "fr"

    def _get_langue_document(self):
        self.ensure_one()
        return self.langue_document or "fr"

    def _get_person_name(self, partner):
        self.ensure_one()
        if not partner:
            return ""
        return f"{partner.prenom or ''} {partner.nom or ''}".strip()

    def _get_remplacement_name(self):
        self.ensure_one()
        return self._get_person_name(self.enseignant_to_id)

    def _get_document_title(self):
        self.ensure_one()
        lang = self._get_langue_document()
        titles = {
            "passation": {"fr": "PASSATION D'ENSEIGNEMENT", "ar": "محضر تحويل التدريس"},
            "resignation": {"fr": "DEMANDE DE RÉSIGNATION", "ar": "طلب الاستقالة من تدريس مادة"},
            "renonciation": {"fr": "RENONCIATION À L'ENSEIGNEMENT D'UNE MATIÈRE", "ar": "التنازل عن تدريس مادة"},
        }
        return titles.get(self.type_document, {}).get(lang, self.nom_document or "Document")

    def action_print_document(self):
        self.ensure_one()
        return self.env.ref("gestion_des_masters.action_report_conflict_document").report_action(self)

    def action_mark_signed(self):
        for rec in self:
            if rec.fichier_signe:
                rec.date_signature = fields.Date.context_today(rec)
