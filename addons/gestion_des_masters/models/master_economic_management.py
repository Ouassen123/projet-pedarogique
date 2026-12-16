from datetime import date

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MasterEconomicConflict(models.Model):
    _name = "master.economic.conflict"
    _description = "Conflit économique enseignant"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"

    name = fields.Char(string="Référence", required=True, default="Nouveau conflit", tracking=True)
    enseignant_id = fields.Many2one("master.enseignant", string="Enseignant", required=True, tracking=True)
    session_id = fields.Many2one("master.emploi.temps", string="Séance concernée", tracking=True)
    type_conflict = fields.Selection(
        [
            ("horaires", "Conflit horaire"),
            ("surcharge", "Surcharge"),
            ("disponibilite", "Disponibilité"),
            ("remplacement", "Remplacement"),
            ("validation", "Validation administrative"),
        ],
        string="Type de conflit",
        required=True,
        default="horaires",
        tracking=True,
    )
    date_conflict = fields.Date(string="Date du conflit", default=fields.Date.context_today, tracking=True)
    description = fields.Text(string="Description")
    state = fields.Selection(
        [("draft", "Brouillon"), ("signal", "Signalé"), ("review", "En cours"), ("resolved", "Résolu"), ("rejected", "Rejeté")],
        string="Statut",
        default="draft",
        tracking=True,
    )
    responsable_id = fields.Many2one("res.users", string="Responsable")

    def action_signal(self):
        self.write({"state": "signal"})

    def action_review(self):
        self.write({"state": "review"})

    def action_resolve(self):
        self.write({"state": "resolved"})

    def action_reject(self):
        self.write({"state": "rejected"})


class MasterEconomicReplacement(models.Model):
    _name = "master.economic.replacement"
    _description = "Remplacement enseignant"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"

    name = fields.Char(string="Référence", required=True, default="Nouveau remplacement", tracking=True)
    enseignant_initial_id = fields.Many2one("master.enseignant", string="Professeur initial", required=True, tracking=True)
    enseignant_remplacant_id = fields.Many2one("master.enseignant", string="Professeur remplaçant", required=True, tracking=True)
    session_id = fields.Many2one("master.emploi.temps", string="Séance", required=True, tracking=True)
    motif = fields.Text(string="Motif")
    date_debut = fields.Date(string="Date début", default=fields.Date.context_today, tracking=True)
    date_fin = fields.Date(string="Date fin", tracking=True)
    state = fields.Selection(
        [
            ("draft", "Brouillon"),
            ("coordinator", "Avis coordinatrice"),
            ("dean", "Avis doyen"),
            ("replacement", "Avis remplaçant"),
            ("validated", "Validé"),
            ("refused", "Refusé"),
        ],
        string="Statut",
        default="draft",
        tracking=True,
    )
    avis_coordinatrice = fields.Boolean(string="Avis coordinatrice", default=False)
    avis_coordinatrice_date = fields.Date(string="Date avis coordinatrice")
    avis_coordinatrice_user = fields.Many2one("res.users", string="Validé par (coordinatrice)")
    avis_doyen = fields.Boolean(string="Avis doyen", default=False)
    avis_doyen_date = fields.Date(string="Date avis doyen")
    avis_doyen_user = fields.Many2one("res.users", string="Validé par (doyen)")
    avis_remplacant = fields.Boolean(string="Avis remplaçant", default=False)
    avis_remplacant_date = fields.Date(string="Date avis remplaçant")
    avis_remplacant_user = fields.Many2one("res.users", string="Validé par (remplaçant)")
    observation = fields.Text(string="Observations")

    @api.constrains("enseignant_initial_id", "enseignant_remplacant_id")
    def _check_different_teachers(self):
        for rec in self:
            if rec.enseignant_initial_id and rec.enseignant_initial_id == rec.enseignant_remplacant_id:
                raise ValidationError("Le professeur remplaçant doit être différent du professeur initial.")

    def action_submit(self):
        self.write({"state": "coordinator"})

    def action_approve_coordinator(self):
        self.write({
            "avis_coordinatrice": True,
            "avis_coordinatrice_date": fields.Date.context_today(self),
            "avis_coordinatrice_user": self.env.user.id,
            "state": "dean",
        })

    def action_approve_dean(self):
        self.write({
            "avis_doyen": True,
            "avis_doyen_date": fields.Date.context_today(self),
            "avis_doyen_user": self.env.user.id,
            "state": "replacement",
        })

    def action_approve_replacement(self):
        self.write({
            "avis_remplacant": True,
            "avis_remplacant_date": fields.Date.context_today(self),
            "avis_remplacant_user": self.env.user.id,
            "state": "validated",
        })
        if self.session_id:
            self.session_id.enseignant_remplacement_id = self.enseignant_remplacant_id

    def action_validate(self):
        self.write({"state": "validated"})
        if self.session_id:
            self.session_id.enseignant_remplacement_id = self.enseignant_remplacant_id

    def action_refuse(self):
        self.write({"state": "refused"})


class MasterEconomicPaymentLine(models.Model):
    _name = "master.economic.payment.line"
    _description = "Ligne de paiement enseignant"

    payment_id = fields.Many2one("master.economic.payment", string="Paie", ondelete="cascade", required=True)
    session_id = fields.Many2one("master.emploi.temps", string="Séance", required=True)
    enseignant_id = fields.Many2one("master.enseignant", string="Enseignant", required=True)
    module_id = fields.Many2one("master.module", string="Module", related="session_id.module_id", store=True, readonly=True)
    filiere_id = fields.Many2one("master.filiere", string="Filière", related="session_id.filiere_id", store=True, readonly=True)
    date_session = fields.Date(string="Date", related="session_id.date", store=True, readonly=True)
    type_seance = fields.Selection(related="session_id.type_seance", string="Type", store=True, readonly=True)
    state_session = fields.Selection(related="session_id.state", string="État séance", store=True, readonly=True)
    heures = fields.Float(string="Heures", related="session_id.duree", store=True, readonly=True)
    taux_applique = fields.Float(string="Taux appliqué")
    montant = fields.Float(string="Montant")


class MasterEconomicPayment(models.Model):
    _name = "master.economic.payment"
    _description = "Paiement enseignant"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"

    name = fields.Char(string="Référence", required=True, default="Nouveau paiement", tracking=True)
    enseignant_id = fields.Many2one("master.enseignant", string="Enseignant", required=True, tracking=True)
    date_debut = fields.Date(string="Date début", required=True, default=lambda self: date(date.today().year, date.today().month, 1), tracking=True)
    date_fin = fields.Date(string="Date fin", required=True, tracking=True)
    taux_cours = fields.Float(string="Taux horaire Cours", default=0.0, tracking=True)
    taux_td = fields.Float(string="Taux horaire TD", default=0.0, tracking=True)
    taux_tp = fields.Float(string="Taux horaire TP", default=0.0, tracking=True)
    taux_evaluation = fields.Float(string="Taux horaire Évaluation", default=0.0, tracking=True)
    line_ids = fields.One2many("master.economic.payment.line", "payment_id", string="Lignes")
    total_heures = fields.Float(string="Total heures", compute="_compute_totaux", store=True)
    total_montant = fields.Float(string="Total montant", compute="_compute_totaux", store=True)
    total_heures_cours = fields.Float(string="Heures cours", compute="_compute_totaux", store=True)
    total_heures_td = fields.Float(string="Heures TD", compute="_compute_totaux", store=True)
    total_heures_tp = fields.Float(string="Heures TP", compute="_compute_totaux", store=True)
    total_heures_evaluation = fields.Float(string="Heures évaluation", compute="_compute_totaux", store=True)
    total_montant_cours = fields.Float(string="Montant cours", compute="_compute_totaux", store=True)
    total_montant_td = fields.Float(string="Montant TD", compute="_compute_totaux", store=True)
    total_montant_tp = fields.Float(string="Montant TP", compute="_compute_totaux", store=True)
    total_montant_evaluation = fields.Float(string="Montant évaluation", compute="_compute_totaux", store=True)
    state = fields.Selection(
        [("draft", "Brouillon"), ("computed", "Calculé"), ("validated", "Validé"), ("paid", "Payé")],
        string="Statut",
        default="draft",
        tracking=True,
    )

    @api.depends("line_ids.heures", "line_ids.montant", "line_ids.type_seance")
    def _compute_totaux(self):
        for rec in self:
            rec.total_heures = sum(rec.line_ids.mapped("heures"))
            rec.total_montant = sum(rec.line_ids.mapped("montant"))
            rec.total_heures_cours = sum(l.heures for l in rec.line_ids if l.type_seance == "cours")
            rec.total_heures_td = sum(l.heures for l in rec.line_ids if l.type_seance == "td")
            rec.total_heures_tp = sum(l.heures for l in rec.line_ids if l.type_seance == "tp")
            rec.total_heures_evaluation = sum(l.heures for l in rec.line_ids if l.type_seance == "evaluation")
            rec.total_montant_cours = sum(l.montant for l in rec.line_ids if l.type_seance == "cours")
            rec.total_montant_td = sum(l.montant for l in rec.line_ids if l.type_seance == "td")
            rec.total_montant_tp = sum(l.montant for l in rec.line_ids if l.type_seance == "tp")
            rec.total_montant_evaluation = sum(l.montant for l in rec.line_ids if l.type_seance == "evaluation")

    def _get_taux_for_type(self, type_seance):
        mapping = {
            "cours": self.taux_cours,
            "td": self.taux_td,
            "tp": self.taux_tp,
            "evaluation": self.taux_evaluation,
        }
        return mapping.get(type_seance, 0.0)

    def action_compute_lines(self):
        for rec in self:
            sessions = self.env["master.emploi.temps"].search([
                ("enseignant_id", "=", rec.enseignant_id.id),
                ("date", ">=", rec.date_debut),
                ("date", "<=", rec.date_fin),
                ("state", "=", "realise"),
                ("est_payant", "=", True),
            ])
            rec.line_ids.unlink()
            lines = []
            for session in sessions:
                taux = rec._get_taux_for_type(session.type_seance)
                hours = session.duree
                lines.append((0, 0, {
                    "session_id": session.id,
                    "enseignant_id": rec.enseignant_id.id,
                    "taux_applique": taux,
                    "montant": hours * taux,
                }))
            rec.write({"line_ids": lines, "state": "computed"})

    def action_validate(self):
        self.write({"state": "validated"})

    def action_mark_paid(self):
        self.write({"state": "paid"})

    def action_print_payment(self):
        self.ensure_one()
        return self.env.ref("gestion_des_masters.action_report_economic_payment").report_action(self)


class MasterEconomicInterventionLine(models.Model):
    _name = "master.economic.intervention.line"
    _description = "Tableau des interventions économiques"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"
    _order = "date_session desc, heure_debut desc, id desc"

    name = fields.Char(string="Référence", required=True, default="Nouvelle intervention", tracking=True)
    session_id = fields.Many2one("master.emploi.temps", string="Séance", required=True, ondelete="cascade", index=True)
    matiere = fields.Char(string="Matière", required=True, tracking=True)
    module_id = fields.Many2one("master.module", related="session_id.module_id", string="Module", store=True, readonly=True)
    element_module_id = fields.Many2one("master.element.module", related="session_id.element_module_id", string="Élément", store=True, readonly=True)
    filiere_id = fields.Many2one("master.filiere", related="session_id.filiere_id", string="Filière", store=True, readonly=True)
    semestre_id = fields.Many2one("master.semestre", related="session_id.semestre_id", string="Semestre", store=True, readonly=True)
    annee_id = fields.Many2one("master.annee", related="session_id.annee_id", string="Année", store=True, readonly=True)
    date_session = fields.Date(related="session_id.date", string="Date", store=True, readonly=True)
    heure_debut = fields.Float(related="session_id.heure_debut", string="Heure début", store=True, readonly=True)
    heure_fin = fields.Float(related="session_id.heure_fin", string="Heure fin", store=True, readonly=True)
    heures_reelles = fields.Float(related="session_id.duree", string="Heures réelles", store=True, readonly=True)
    temps_regime = fields.Selection(related="session_id.temps_regime", string="Régime", store=True, readonly=True)
    state_session = fields.Selection(related="session_id.state", string="État séance", store=True, readonly=True)

    enseignant_original_id = fields.Many2one(
        "master.enseignant",
        related="session_id.enseignant_id",
        string="Professeur original",
        store=True,
        readonly=True,
    )
    grade_original_id = fields.Many2one(
        "master.grade",
        related="enseignant_original_id.grade_id",
        string="Grade original",
        store=True,
        readonly=True,
    )
    enseignant_effectif_id = fields.Many2one(
        "master.enseignant",
        related="session_id.enseignant_effectif_id",
        string="Professeur effectif",
        store=True,
        readonly=True,
    )
    grade_effectif_id = fields.Many2one(
        "master.grade",
        related="enseignant_effectif_id.grade_id",
        string="Grade effectif",
        store=True,
        readonly=True,
    )

    heures_cahier_charge = fields.Float(string="Heures cahier de charge", default=50.0)
    jours_travailles = fields.Float(string="Jours travaillés", compute="_compute_jours_travailles", store=False)
    taux_applique = fields.Float(string="Taux appliqué", compute="_compute_taux_applique", store=False)
    total_montant = fields.Float(string="Total", compute="_compute_total_montant", store=False)

    passation_document_ids = fields.Many2many(
        "master.document.affectation",
        string="Fichiers de passation",
        compute="_compute_documents",
        store=False,
    )
    resignation_document_ids = fields.Many2many(
        "master.document.affectation",
        string="Fichiers de résignation / renonciation",
        compute="_compute_documents",
        store=False,
    )
    passation_document_count = fields.Integer(string="Nb. passations", compute="_compute_document_counts", store=False)
    resignation_document_count = fields.Integer(string="Nb. résignations", compute="_compute_document_counts", store=False)

    _sql_constraints = [
        ("uniq_session_intervention", "unique(session_id)", "Une seule ligne d'intervention peut exister par séance."),
    ]

    @api.depends("heures_reelles")
    def _compute_jours_travailles(self):
        for rec in self:
            rec.jours_travailles = round((rec.heures_reelles or 0.0) / 6.0, 2)

    def _get_rate_for_grade(self, grade):
        if not grade:
            return 0.0
        if grade.taux_horaire:
            return grade.taux_horaire
        if grade.grade and "PES" in grade.grade.upper():
            return 2000.0
        return 0.0

    @api.depends("grade_effectif_id", "grade_effectif_id.taux_horaire", "grade_effectif_id.grade")
    def _compute_taux_applique(self):
        for rec in self:
            rec.taux_applique = rec._get_rate_for_grade(rec.grade_effectif_id)

    @api.depends("heures_reelles", "taux_applique")
    def _compute_total_montant(self):
        for rec in self:
            rec.total_montant = (rec.heures_reelles or 0.0) * (rec.taux_applique or 0.0)

    @api.depends("session_id", "session_id.module_id", "session_id.element_module_id", "session_id.enseignant_id", "session_id.enseignant_effectif_id")
    def _compute_documents(self):
        Document = self.env["master.document.affectation"].sudo()
        for rec in self:
            rec.passation_document_ids = False
            rec.resignation_document_ids = False
            if not rec.session_id or not rec.session_id.module_id or not rec.enseignant_original_id:
                continue

            domain = [
                ("affectation_id.module_id", "=", rec.session_id.module_id.id),
                ("enseignant_id", "=", rec.enseignant_original_id.id),
                ("type_document", "in", ["passation", "resignation", "renonciation"]),
            ]
            if rec.session_id.element_module_id:
                domain.append(("affectation_id.element_module_id", "=", rec.session_id.element_module_id.id))

            documents = Document.search(domain)
            rec.passation_document_ids = documents.filtered(
                lambda doc: doc.type_document == "passation"
                and (
                    not doc.enseignant_to_id
                    or doc.enseignant_to_id.id == (rec.enseignant_effectif_id.id if rec.enseignant_effectif_id else False)
                )
            )
            rec.resignation_document_ids = documents.filtered(lambda doc: doc.type_document in ("resignation", "renonciation"))

    @api.depends("passation_document_ids", "resignation_document_ids")
    def _compute_document_counts(self):
        for rec in self:
            rec.passation_document_count = len(rec.passation_document_ids)
            rec.resignation_document_count = len(rec.resignation_document_ids)

    @api.model
    def refresh_from_sessions(self):
        sessions = self.env["master.emploi.temps"].sudo().search([
            ("state", "=", "realise"),
            ("est_payant", "=", True),
        ])
        self.search([]).unlink()
        for session in sessions:
            self.create(session._prepare_economic_intervention_line_vals())



