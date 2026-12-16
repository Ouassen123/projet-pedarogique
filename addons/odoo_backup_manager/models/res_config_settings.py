# -*- coding: utf-8 -*-
import logging

from odoo import _, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    backup_directory = fields.Char(
        string='Dossier de sauvegarde',
        config_parameter='odoo_backup_manager.backup_directory',
        help='Chemin complet du dossier où enregistrer les sauvegardes. Exemple: D:\\odoo_backups ou /mnt/d/odoo_backups si le disque D est monté dans le conteneur Docker.',
    )

    auto_backup_enabled = fields.Boolean(
        string='Activer la sauvegarde automatique',
        config_parameter='odoo_backup_manager.auto_enabled',
    )
    auto_backup_frequency = fields.Selection(
        [
            ('daily', 'Chaque jour'),
            ('weekly_sunday', 'Chaque dimanche'),
            ('every_15_days', 'Tous les 15 jours'),
            ('monthly', 'Chaque mois'),
        ],
        string='Fréquence de sauvegarde',
        default='weekly_sunday',
        config_parameter='odoo_backup_manager.backup_frequency',
    )

    backup_retention = fields.Integer(
        string='Nombre de sauvegardes à conserver',
        default=10,
        config_parameter='odoo_backup_manager.backup_retention',
        help='Les sauvegardes les plus anciennes sont supprimées automatiquement après chaque nouveau backup.',
    )

    def action_backup_now(self):
        self.ensure_one()
        backup_directory = (self.backup_directory or '').strip()
        if not backup_directory:
            raise UserError(_(
                'Veuillez renseigner un dossier de sauvegarde avant de lancer le backup.'
            ))
        file_path = self.env['odoo.backup.manager']._create_backup_file(backup_directory)
        self.env['ir.config_parameter'].sudo().set_param(
            'odoo_backup_manager.last_backup_date',
            fields.Date.to_string(fields.Date.context_today(self)),
        )
        return self.env['odoo.backup.manager']._notify_success(file_path)

    def action_open_restore_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Restaurer une sauvegarde'),
            'res_model': 'odoo.backup.restore.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_backup_filename': ''},
        }
