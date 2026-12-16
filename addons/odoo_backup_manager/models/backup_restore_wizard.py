# -*- coding: utf-8 -*-
import base64
from io import BytesIO

from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.service import db as service_db


class OdooBackupRestoreWizard(models.TransientModel):
    _name = 'odoo.backup.restore.wizard'
    _description = 'Odoo Backup Restore Wizard'

    backup_file = fields.Binary(string='Fichier de sauvegarde', required=True)
    backup_filename = fields.Char(string='Nom du fichier')

    def action_restore_backup(self):
        self.ensure_one()
        if not self.backup_file:
            raise UserError(_('Veuillez sélectionner un fichier ZIP de sauvegarde.'))
        if self.backup_filename and not self.backup_filename.lower().endswith('.zip'):
            raise UserError(_('Le fichier sélectionné doit être un ZIP.'))

        try:
            payload = base64.b64decode(self.backup_file)
        except Exception as exc:
            raise UserError(_('Impossible de lire le fichier de sauvegarde.\nErreur: %s') % exc)

        if not payload:
            raise UserError(_('Le fichier de sauvegarde est vide.'))

        dump_file = BytesIO(payload)
        try:
            service_db.restore_db(self.env.cr.dbname, dump_file, copy=False, neutralize_database=False)
        except Exception as exc:
            raise UserError(_(
                'La restauration a échoué. Vérifiez que le ZIP provient bien de ce système Odoo.\nErreur: %s'
            ) % exc)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Restauration lancée'),
                'message': _('La sauvegarde a été envoyée au moteur de restauration. Rechargez la page après le redémarrage du service.'),
                'type': 'warning',
                'sticky': True,
            },
        }
