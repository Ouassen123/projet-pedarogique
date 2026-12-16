from odoo import models, fields, api, _
from odoo.exceptions import UserError


class MasterCronAlerts(models.Model):
    _name = "master.cron.alerts"
    _description = "Alertes automatiques et activités planifiées"

    name = fields.Char(string="Nom", default="Alertes automatiques")
    last_run = fields.Datetime(string="Dernière exécution", readonly=True)
    alerts_generated = fields.Integer(string="Alertes générées", readonly=True)

    def _get_model_id(self, model_name):
        return self.env['ir.model'].sudo().search([('model', '=', model_name)], limit=1).id

    def _activity_exists(self, res_model, res_id, activity_type_id):
        self.env.cr.execute(
            """
                SELECT 1
                  FROM mail_activity
                 WHERE res_model = %s
                   AND res_id = %s
                   AND activity_type_id = %s
                 LIMIT 1
            """,
            (res_model, res_id, activity_type_id),
        )
        return bool(self.env.cr.fetchone())

    def _generate_module_without_teacher_alerts(self):
        """Crée des activités pour les modules sans enseignant."""
        Module = self.env['master.module']
        Activity = self.env['mail.activity']
        ActivityType = self.env['mail.activity.type']
        count = 0
        activity_type = ActivityType.search([('name', '=', 'Warning')], limit=1)
        if not activity_type:
            activity_type = ActivityType.search([], limit=1)
        if not activity_type:
            return 0
        model_id = self._get_model_id('master.module')
        modules = Module.search([('affectation_ids', '=', False)])
        for module in modules:
            if not self._activity_exists('master.module', module.id, activity_type.id):
                Activity.create({
                    'activity_type_id': activity_type.id,
                    'res_model_id': model_id,
                    'res_model': 'master.module',
                    'res_id': module.id,
                    'date_deadline': fields.Date.context_today(self),
                    'summary': _('Module sans enseignant'),
                    'note': _('Le module "%s" (%s) n\'a aucun enseignant affecté.') % (module.nom_module, module.code_module),
                    'user_id': self.env.user.id,
                })
                count += 1
        return count

    def _generate_accreditation_renewal_alerts(self):
        """Crée des activités pour les accréditations à renouveler."""
        Accreditation = self.env['master.accreditation']
        Activity = self.env['mail.activity']
        ActivityType = self.env['mail.activity.type']
        count = 0
        activity_type = ActivityType.search([('name', '=', 'Warning')], limit=1)
        if not activity_type:
            activity_type = ActivityType.search([], limit=1)
        if not activity_type:
            return 0
        model_id = self._get_model_id('master.accreditation')
        accreditations = Accreditation.search([('state', 'in', ['brouillon', 'validee'])])
        for accr in accreditations:
            if not self._activity_exists('master.accreditation', accr.id, activity_type.id):
                Activity.create({
                    'activity_type_id': activity_type.id,
                    'res_model_id': model_id,
                    'res_model': 'master.accreditation',
                    'res_id': accr.id,
                    'date_deadline': fields.Date.context_today(self),
                    'summary': _('Accréditation à renouveler'),
                    'note': _('L\'accréditation "%s" est en état "%s". Action requise.') % (accr.nom, accr.state),
                    'user_id': self.env.user.id,
                })
                count += 1
        return count

    def _generate_admis_non_valides_alerts(self):
        """Crée des activités pour les candidats admis non validés."""
        Candidaliste = self.env['master.candidaliste']
        Activity = self.env['mail.activity']
        ActivityType = self.env['mail.activity.type']
        count = 0
        activity_type = ActivityType.search([('name', '=', 'Warning')], limit=1)
        if not activity_type:
            activity_type = ActivityType.search([], limit=1)
        if not activity_type:
            return 0
        model_id = self._get_model_id('master.candidaliste')
        candidats = Candidaliste.search([('state', '=', 'admis'), ('valide_diplome', '=', False)])
        for cand in candidats:
            if not self._activity_exists('master.candidaliste', cand.id, activity_type.id):
                Activity.create({
                    'activity_type_id': activity_type.id,
                    'res_model_id': model_id,
                    'res_model': 'master.candidaliste',
                    'res_id': cand.id,
                    'date_deadline': fields.Date.context_today(self),
                    'summary': _('Admis non validé'),
                    'note': _('Le candidat "%s %s" est admis mais son diplôme n\'est pas validé.') % (cand.prenom, cand.nom),
                    'user_id': self.env.user.id,
                })
                count += 1
        return count

    def _get_coordinator_email(self):
        """Récupère l'email du coordinateur (responsable de filière) ou admin."""
        res_users = self.env['res.users'].search([('share', '=', False)], limit=1)
        return res_users.email if res_users else False

    def _send_alert_email(self, template_xmlid, ctx_data):
        """Envoie un email d'alerte avec le template donné."""
        template = self.env.ref(template_xmlid, raise_if_not_found=False)
        if not template:
            return
        email_to = self._get_coordinator_email()
        if not email_to:
            return
        ctx_data['email_to'] = email_to
        template.with_context(**ctx_data).send_mail(
            self.id,
            force_send=False,
            email_values={'email_to': email_to},
        )

    def action_run_alerts(self):
        """Exécute toutes les vérifications d'alertes et envoie les emails."""
        total = 0
        modules_count = self._generate_module_without_teacher_alerts()
        accreditations_count = self._generate_accreditation_renewal_alerts()
        candidats_count = self._generate_admis_non_valides_alerts()
        total = modules_count + accreditations_count + candidats_count

        if modules_count > 0:
            modules = self.env['master.module'].search([('affectation_ids', '=', False)])
            self._send_alert_email('gestion_des_masters.mail_template_alert_modules_sans_enseignant', {
                'modules': [{'name': m.nom_module, 'code': m.code_module, 'filiere': m.filiere_id.display_name} for m in modules],
            })
        if accreditations_count > 0:
            accrs = self.env['master.accreditation'].search([('state', 'in', ['brouillon', 'validee'])])
            self._send_alert_email('gestion_des_masters.mail_template_alert_accreditations', {
                'accreditations': [{'name': a.nom, 'state': a.state, 'filiere': a.filiere_id.display_name} for a in accrs],
            })
        if candidats_count > 0:
            cands = self.env['master.candidaliste'].search([('state', '=', 'admis'), ('valide_diplome', '=', False)])
            self._send_alert_email('gestion_des_masters.mail_template_alert_admis_non_valides', {
                'candidats': [{'name': f"{c.prenom} {c.nom}", 'dossier': c.num_dossier, 'filiere': c.filiere_id.display_name} for c in cands],
            })

        self.write({'last_run': fields.Datetime.now(), 'alerts_generated': total})
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Alertes générées'),
                'message': _('%s alertes/activités ont été générées. Emails envoyés.') % total,
                'type': 'success' if total > 0 else 'info',
                'sticky': False,
            }
        }

    @api.model
    def _cron_run_alerts(self):
        """Méthode appelée par le cron planifié."""
        alert = self.search([], limit=1)
        if not alert:
            alert = self.create({'name': 'Alertes automatiques'})
        alert.action_run_alerts()
