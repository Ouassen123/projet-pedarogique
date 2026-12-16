from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    is_faculty_teacher = fields.Boolean(string="Professeur de la faculté", copy=False, default=False)
    master_enseignant_id = fields.Many2one(
        "master.enseignant",
        string="Enseignant Master",
        copy=False,
        ondelete="set null",
    )
    master_grade_id = fields.Many2one("master.grade", string="Grade Master", copy=False, ondelete="set null")
    master_specialite_id = fields.Many2one("master.specialite", string="Spécialité Master", copy=False, ondelete="set null")
    master_departement_id = fields.Many2one("master.departement", string="Département Master", copy=False, ondelete="set null")
    master_scale_id = fields.Many2one("master.scale", string="Échelle Master", copy=False, ondelete="set null")
    master_step_id = fields.Many2one("master.step", string="Échelon Master", copy=False, ondelete="set null")
    master_recruitment_method_id = fields.Many2one(
        "master.recruitment.method",
        string="Méthode de recrutement Master",
        copy=False,
        ondelete="set null",
    )
    master_cin = fields.Char(string="CIN Master", copy=False)
    master_date_naissance = fields.Date(string="Date de naissance Master", copy=False)
    master_lieu_naissance = fields.Char(string="Lieu de naissance Master", copy=False)
    master_adresse = fields.Text(string="Adresse Master", copy=False)
    master_sexe = fields.Selection([("homme", "Homme"), ("femme", "Femme")], string="Sexe Master", copy=False)
    master_statut = fields.Selection(
        [
            ("titulaire", "Titulaire"),
            ("vacataire", "Vacataire"),
            ("associe", "Associé"),
            ("visiteur", "Visiteur"),
        ],
        string="Statut Master",
        copy=False,
    )
    master_date_recrutement = fields.Date(string="Date de recrutement Master", copy=False)

    def _prepare_master_enseignant_vals(self):
        self.ensure_one()
        return {
            "nom": self.name or False,
            "prenom": False,
            "email": self.work_email or False,
            "telephone": self.work_phone or self.mobile_phone or False,
            "image": self.image_1920 or False,
            "active": self.active,
            "grade_id": self.master_grade_id.id or False,
            "specialite_id": self.master_specialite_id.id or False,
            "departement_id": self.master_departement_id.id or False,
            "master_scale_id": self.master_scale_id.id or False,
            "master_step_id": self.master_step_id.id or False,
            "master_recruitment_method_id": self.master_recruitment_method_id.id or False,
            "cin": self.master_cin or False,
            "date_naissance": self.master_date_naissance or False,
            "lieu_naissance": self.master_lieu_naissance or False,
            "adresse": self.master_adresse or False,
            "sexe": self.master_sexe or False,
            "statut": self.master_statut or False,
            "date_recrutement": self.master_date_recrutement or False,
        }

    def _sync_to_master_enseignant(self):
        MasterTeacher = self.env["master.enseignant"].sudo()
        for employee in self:
            if not employee.is_faculty_teacher and not employee.master_enseignant_id:
                continue

            vals = employee._prepare_master_enseignant_vals()
            vals.update({
                "hr_employee_id": employee.id,
            })

            if employee.master_enseignant_id:
                employee.master_enseignant_id.with_context(skip_employee_sync=True).write(vals)
                continue

            teacher = MasterTeacher.search([("hr_employee_id", "=", employee.id)], limit=1)
            if teacher:
                teacher.with_context(skip_employee_sync=True).write(vals)
            else:
                teacher = MasterTeacher.with_context(skip_employee_sync=True).create(vals)
            employee.master_enseignant_id = teacher.id

    @api.model_create_multi
    def create(self, vals_list):
        employees = super().create(vals_list)
        if not self.env.context.get("skip_master_sync"):
            employees._sync_to_master_enseignant()
        return employees

    def write(self, vals):
        res = super().write(vals)
        if self.env.context.get("skip_master_sync"):
            return res

        sync_fields = {
            "name",
            "work_email",
            "work_phone",
            "mobile_phone",
            "image_1920",
            "active",
            "is_faculty_teacher",
            "master_enseignant_id",
            "master_grade_id",
            "master_specialite_id",
            "master_departement_id",
            "master_scale_id",
            "master_step_id",
            "master_recruitment_method_id",
            "master_cin",
            "master_date_naissance",
            "master_lieu_naissance",
            "master_adresse",
            "master_sexe",
            "master_statut",
            "master_date_recrutement",
        }
        if sync_fields.intersection(vals):
            self._sync_to_master_enseignant()
        return res


def _sync_existing_teachers_to_hr_employee(env):
    teachers = env["master.enseignant"].sudo().search([])
    Employee = env["hr.employee"].sudo()

    for teacher in teachers:
        vals = {
            "name": f"{teacher.prenom or ''} {teacher.nom or ''}".strip() or teacher.nom or teacher.prenom or "Enseignant",
            "work_email": teacher.email or False,
            "work_phone": teacher.telephone or False,
            "mobile_phone": teacher.telephone or False,
            "image_1920": teacher.image or False,
            "active": teacher.active,
            "is_faculty_teacher": True,
            "master_enseignant_id": teacher.id,
            "master_grade_id": teacher.grade_id.id or False,
            "master_specialite_id": teacher.specialite_id.id or False,
            "master_departement_id": teacher.departement_id.id or False,
            "master_scale_id": teacher.master_scale_id.id or False,
            "master_step_id": teacher.master_step_id.id or False,
            "master_recruitment_method_id": teacher.master_recruitment_method_id.id or False,
            "master_cin": teacher.cin or False,
            "master_date_naissance": teacher.date_naissance or False,
            "master_lieu_naissance": teacher.lieu_naissance or False,
            "master_adresse": teacher.adresse or False,
            "master_sexe": teacher.sexe or False,
            "master_statut": teacher.statut or False,
            "master_date_recrutement": teacher.date_recrutement or False,
        }

        if teacher.hr_employee_id:
            teacher.hr_employee_id.with_context(skip_master_sync=True).write(vals)
            if not teacher.hr_employee_id.master_enseignant_id:
                teacher.hr_employee_id.master_enseignant_id = teacher.id
            continue

        employee = Employee.search([("master_enseignant_id", "=", teacher.id)], limit=1)
        if employee:
            employee.with_context(skip_master_sync=True).write(vals)
        else:
            employee = Employee.with_context(skip_master_sync=True).create(vals)
        teacher.hr_employee_id = employee.id


def post_init_hook(cr, registry):
    from odoo.api import Environment, SUPERUSER_ID

    env = Environment(cr, SUPERUSER_ID, {})
    _sync_existing_teachers_to_hr_employee(env)
    env["master.economic.intervention.line"].sudo().refresh_from_sessions()
