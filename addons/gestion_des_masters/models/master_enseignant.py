from odoo import fields, models, api


class MasterEnseignant(models.Model):
    _name = "master.enseignant"
    _description = "Enseignant de master"
    _rec_name = "nom"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    nom = fields.Char(string="Nom", tracking=True)
    prenom = fields.Char(string="Prenom", tracking=True)
    etablissement_attache = fields.Char(string="Etablissement attache", tracking=True)
    grade_id = fields.Many2one("master.grade", string="Grade", tracking=True)
    specialite_id = fields.Many2one("master.specialite", string="Specialite", tracking=True)
    departement_id = fields.Many2one("master.departement", string="Département", tracking=True)
    master_scale_id = fields.Many2one("master.scale", string="Échelle", tracking=True)
    master_step_id = fields.Many2one("master.step", string="Échelon", tracking=True)
    master_recruitment_method_id = fields.Many2one(
        "master.recruitment.method",
        string="Méthode de recrutement",
        tracking=True,
    )

    # Photo et contact (style Employés Odoo)
    image = fields.Binary(string="Photo")
    telephone = fields.Char(string="Téléphone")
    email = fields.Char(string="Email")
    active = fields.Boolean(string="Actif", default=True, tracking=True)
    hr_employee_id = fields.Many2one("hr.employee", string="Employé RH", copy=False, ondelete="set null")

    # Informations personnelles
    cin = fields.Char(string="CIN", tracking=True)
    date_naissance = fields.Date(string="Date de naissance")
    lieu_naissance = fields.Char(string="Lieu de naissance")
    adresse = fields.Text(string="Adresse")
    sexe = fields.Selection([("homme", "Homme"), ("femme", "Femme")], string="Sexe")
    fiche_signee = fields.Binary(string="Fiche signée", attachment=True)
    fiche_signee_filename = fields.Char(string="Nom de la fiche signée")
    fiche_signee_date = fields.Date(string="Date de dépôt de la fiche signée")

    # Statut professionnel
    statut = fields.Selection(
        [
            ("titulaire", "Titulaire"),
            ("vacataire", "Vacataire"),
            ("associe", "Associé"),
            ("visiteur", "Visiteur"),
        ],
        string="Statut",
        default="titulaire",
        tracking=True,
    )
    date_recrutement = fields.Date(string="Date de recrutement")
    cv_file = fields.Binary(string="CV", help="Téléchargez le CV de l'enseignant")
    cv_file_name = fields.Char(string="Nom du fichier CV")

    # Champs related pour affichage
    grade_nom = fields.Char(related="grade_id.grade", string="Grade (libellé)", store=False)
    specialite_nom = fields.Char(related="specialite_id.specialite", string="Spécialité (libellé)", store=False)
    departement_nom = fields.Char(related="departement_id.nom", string="Département (libellé)", store=False)

    # Relations
    affectation_ids = fields.One2many("master.affectation", "enseignant_id", string="Affectations")
    document_ids = fields.One2many("master.document.enseignant", "enseignant_id", string="Documents")
    emploi_temps_ids = fields.One2many("master.emploi.temps", "enseignant_id", string="Emploi du temps")
    economic_conflict_ids = fields.One2many("master.economic.conflict", "enseignant_id", string="Conflits économiques")
    replacement_initial_ids = fields.One2many("master.economic.replacement", "enseignant_initial_id", string="Remplacements demandés")
    replacement_successor_ids = fields.One2many("master.economic.replacement", "enseignant_remplacant_id", string="Remplacements effectués")
    payment_ids = fields.One2many("master.economic.payment", "enseignant_id", string="Paiements")
    emploi_temps_count = fields.Integer(string="Séances planifiées", compute="_compute_emploi_temps_count")

    @api.depends("emploi_temps_ids")
    def _compute_emploi_temps_count(self):
        for record in self:
            record.emploi_temps_count = len(record.emploi_temps_ids)

    # Statistiques
    affectation_count = fields.Integer(string="Nombre de modules", compute="_compute_affectation_count")
    total_heures = fields.Integer(string="Total heures", compute="_compute_total_heures")
    passation_count = fields.Integer(string="Passations", compute="_compute_passation_count")

    # Charge de travail hebdomadaire
    seances_planifiees = fields.Integer(string="Séances planifiées (charge)", compute="_compute_charge_travail")
    seances_realisees = fields.Integer(string="Séances réalisées", compute="_compute_charge_travail")
    seances_annulees = fields.Integer(string="Séances annulées", compute="_compute_charge_travail")
    heures_planifiees = fields.Float(string="Heures planifiées", compute="_compute_charge_travail")
    heures_realisees = fields.Float(string="Heures réalisées", compute="_compute_charge_travail")
    taux_realisation = fields.Float(string="Taux de réalisation (%)", compute="_compute_charge_travail")
    charge_hebdo_moyenne = fields.Float(string="Charge hebdo. moyenne (h)", compute="_compute_charge_travail")

    @api.depends('affectation_ids')
    def _compute_affectation_count(self):
        for record in self:
            record.affectation_count = len(record.affectation_ids)

    @api.depends('affectation_ids.volume_horaire_attribue')
    def _compute_total_heures(self):
        for record in self:
            record.total_heures = sum(a.volume_horaire_attribue for a in record.affectation_ids)

    @api.depends(
        'affectation_ids.document_ids.type_document',
        'affectation_ids.document_ids.enseignant_to_id',
    )
    def _compute_passation_count(self):
        Document = self.env['master.document.affectation']
        for record in self:
            record.passation_count = Document.search_count([
                ('type_document', '=', 'passation'),
                ('enseignant_to_id', '!=', False),
                '|',
                ('enseignant_id', '=', record.id),
                ('enseignant_to_id', '=', record.id),
            ])

    @api.depends('emploi_temps_ids', 'emploi_temps_ids.state', 'emploi_temps_ids.duree')
    def _compute_charge_travail(self):
        from datetime import date, timedelta
        for rec in self:
            seances = rec.emploi_temps_ids.filtered(lambda s: s.state != 'annule')
            rec.seances_planifiees = len(rec.emploi_temps_ids.filtered(lambda s: s.state == 'planifie'))
            rec.seances_realisees = len(rec.emploi_temps_ids.filtered(lambda s: s.state == 'realise'))
            rec.seances_annulees = len(rec.emploi_temps_ids.filtered(lambda s: s.state == 'annule'))

            rec.heures_planifiees = sum(s.duree for s in seances)
            rec.heures_realisees = sum(s.duree for s in rec.emploi_temps_ids.filtered(lambda s: s.state == 'realise'))

            total_non_annule = rec.seances_planifiees + rec.seances_realisees
            if total_non_annule > 0:
                rec.taux_realisation = round((rec.seances_realisees / total_non_annule) * 100, 1)
            else:
                rec.taux_realisation = 0.0

            if seances:
                dates = [s.date for s in seances if s.date]
                if dates:
                    weeks = set()
                    for d in dates:
                        week_start = d - timedelta(days=d.weekday())
                        weeks.add(week_start)
                    num_weeks = max(len(weeks), 1)
                    rec.charge_hebdo_moyenne = round(rec.heures_planifiees / num_weeks, 1)
                else:
                    rec.charge_hebdo_moyenne = 0.0
            else:
                rec.charge_hebdo_moyenne = 0.0

    @api.depends('nom', 'prenom')
    def _compute_display_name(self):
        for rec in self:
            full_name = f"{rec.prenom or ''} {rec.nom or ''}".strip()
            rec.display_name = full_name or f"Enseignant #{rec.id}"

    def _prepare_hr_employee_vals(self):
        self.ensure_one()
        return {
            "name": f"{self.prenom or ''} {self.nom or ''}".strip() or self.nom or self.prenom or "Enseignant",
            "work_email": self.email or False,
            "work_phone": self.telephone or False,
            "mobile_phone": self.telephone or False,
            "image_1920": self.image or False,
            "active": self.active,
            "is_faculty_teacher": True,
            "master_grade_id": self.grade_id.id or False,
            "master_specialite_id": self.specialite_id.id or False,
            "master_departement_id": self.departement_id.id or False,
            "master_scale_id": self.master_scale_id.id or False,
            "master_step_id": self.master_step_id.id or False,
            "master_recruitment_method_id": self.master_recruitment_method_id.id or False,
            "master_cin": self.cin or False,
            "master_date_naissance": self.date_naissance or False,
            "master_lieu_naissance": self.lieu_naissance or False,
            "master_adresse": self.adresse or False,
            "master_sexe": self.sexe or False,
            "master_statut": self.statut or False,
            "master_date_recrutement": self.date_recrutement or False,
        }

    def _sync_to_hr_employee(self):
        Employee = self.env["hr.employee"].sudo()
        for teacher in self:
            vals = teacher._prepare_hr_employee_vals()
            if teacher.hr_employee_id:
                teacher.hr_employee_id.with_context(skip_master_sync=True).write(vals)
            else:
                employee = Employee.with_context(skip_master_sync=True).create(vals)
                teacher.hr_employee_id = employee.id

    @api.model_create_multi
    def create(self, vals_list):
        teachers = super().create(vals_list)
        if not self.env.context.get("skip_employee_sync"):
            teachers._sync_to_hr_employee()
        return teachers

    def write(self, vals):
        res = super().write(vals)
        if self.env.context.get("skip_employee_sync"):
            return res
        sync_fields = {
            "nom",
            "prenom",
            "email",
            "telephone",
            "image",
            "active",
            "grade_id",
            "specialite_id",
            "departement_id",
            "master_scale_id",
            "master_step_id",
            "master_recruitment_method_id",
            "cin",
            "date_naissance",
            "lieu_naissance",
            "adresse",
            "sexe",
            "statut",
            "date_recrutement",
        }
        if sync_fields.intersection(vals):
            self._sync_to_hr_employee()
        return res

    def action_nouvelle_passation(self):
        self.ensure_one()
        full_name = f"{self.prenom or ''} {self.nom or ''}".strip()
        default_nom = f"Passation - {full_name}" if full_name else "Passation"
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouvelle passation',
            'res_model': 'master.document.affectation',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_type_document': 'passation',
                'default_nom_document': default_nom,
                'enseignant_passation_id': self.id,
            },
        }

    def action_voir_emploi_temps(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Emploi du temps - {self.prenom or ""} {self.nom or ""}',
            'res_model': 'master.emploi.temps',
            'view_mode': 'calendar,list,form',
            'domain': [('enseignant_id', '=', self.id)],
            'target': 'current',
        }

    def action_print_fiche(self):
        self.ensure_one()
        return self.env.ref('gestion_des_masters.report_enseignant_fiche').report_action(self)

    def action_voir_conflits_economiques(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Conflits économiques - {self.prenom or ""} {self.nom or ""}',
            'res_model': 'master.economic.conflict',
            'view_mode': 'list,form',
            'domain': [('enseignant_id', '=', self.id)],
            'target': 'current',
            'context': {'default_enseignant_id': self.id},
        }

    def action_voir_remplacements(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Remplacements - {self.prenom or ""} {self.nom or ""}',
            'res_model': 'master.economic.replacement',
            'view_mode': 'list,form',
            'domain': ['|', ('enseignant_initial_id', '=', self.id), ('enseignant_remplacant_id', '=', self.id)],
            'target': 'current',
            'context': {'default_enseignant_initial_id': self.id},
        }

    def action_voir_paiements(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Paiements - {self.prenom or ""} {self.nom or ""}',
            'res_model': 'master.economic.payment',
            'view_mode': 'list,form',
            'domain': [('enseignant_id', '=', self.id)],
            'target': 'current',
            'context': {'default_enseignant_id': self.id},
        }

    def action_mark_fiche_signed(self):
        for rec in self:
            if rec.fiche_signee:
                rec.fiche_signee_date = fields.Date.context_today(rec)
