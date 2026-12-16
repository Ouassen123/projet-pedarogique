# -*- coding: utf-8 -*-
import logging
import re
from io import BytesIO
from pathlib import Path
from datetime import date as date_cls

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.service import db as service_db

_logger = logging.getLogger(__name__)


class OdooBackupManager(models.Model):
    _name = 'odoo.backup.manager'
    _description = 'Odoo Backup Manager'

    def _get_icp(self):
        return self.env['ir.config_parameter'].sudo()

    def _get_setting(self, key, default=None):
        return self._get_icp().get_param(key, default)

    def _set_setting(self, key, value):
        self._get_icp().set_param(key, value or '')

    def _get_backup_directory(self):
        return (self._get_setting('odoo_backup_manager.backup_directory', '') or '').strip()

    def _get_auto_enabled(self):
        return (self._get_setting('odoo_backup_manager.auto_enabled', 'False') or 'False') == 'True'

    def _get_backup_frequency(self):
        return (self._get_setting('odoo_backup_manager.backup_frequency', 'weekly_sunday') or 'weekly_sunday').strip()

    def _get_backup_retention(self):
        raw_value = self._get_setting('odoo_backup_manager.backup_retention', '10') or '10'
        try:
            return max(1, int(raw_value))
        except Exception:
            return 10

    def _get_last_backup_date(self):
        last_backup = self._get_setting('odoo_backup_manager.last_backup_date', '') or ''
        if not last_backup:
            return None
        try:
            return fields.Date.to_date(last_backup)
        except Exception:
            return None

    def _backup_due(self, frequency, last_backup_date, today):
        if frequency == 'daily':
            return last_backup_date != today
        if frequency == 'weekly_sunday':
            if today.weekday() != 6:
                return False
            if not last_backup_date:
                return True
            return last_backup_date.isocalendar()[:2] != today.isocalendar()[:2]
        if frequency == 'every_15_days':
            if not last_backup_date:
                return True
            return (today - last_backup_date).days >= 15
        if frequency == 'monthly':
            if not last_backup_date:
                return True
            return (last_backup_date.year, last_backup_date.month) != (today.year, today.month)
        return False

    def _normalize_backup_directory(self, backup_directory):
        backup_directory = (backup_directory or '').strip()
        if not backup_directory:
            return backup_directory

        windows_drive_match = re.match(r'^(?P<drive>[A-Za-z]):[\\/](?P<rest>.*)$', backup_directory)
        if windows_drive_match:
            drive = windows_drive_match.group('drive').lower()
            rest = windows_drive_match.group('rest').replace('\\', '/').lstrip('/')
            return f'/mnt/{drive}/{rest}' if rest else f'/mnt/{drive}'

        return backup_directory

    def _create_backup_file(self, backup_directory):
        normalized_directory = self._normalize_backup_directory(backup_directory)
        target_dir = Path(normalized_directory)
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            raise UserError(_(
                'Impossible de créer ou d’accéder au dossier de sauvegarde "%s".\n'
                'Chemin utilisé côté Docker: "%s".\nErreur: %s'
            ) % (backup_directory, str(target_dir), exc))

        if not target_dir.exists() or not target_dir.is_dir():
            raise UserError(_(
                'Le chemin de sauvegarde n’est pas un dossier valide.\n'
                'Chemin saisi: %s\nChemin utilisé côté Docker: %s'
            ) % (backup_directory, str(target_dir)))

        db_name = self.env.cr.dbname
        timestamp = fields.Datetime.now().strftime('%Y%m%d_%H%M%S')
        file_name = f'{db_name}_{timestamp}.zip'
        file_path = target_dir / file_name

        stream = BytesIO()
        try:
            service_db.dump_db(db_name, stream, backup_format='zip', with_filestore=True)
        except Exception as exc:
            _logger.exception('Database backup failed for %s', db_name)
            raise UserError(_(
                'La sauvegarde a échoué pour la base "%s".\nErreur: %s'
            ) % (db_name, exc))

        try:
            with open(file_path, 'wb') as backup_file:
                backup_file.write(stream.getvalue())
        except Exception as exc:
            raise UserError(_(
                'Le fichier de sauvegarde n’a pas pu être écrit dans "%s".\nErreur: %s'
            ) % (str(file_path), exc))

        self._rotate_backups(target_dir, self._get_backup_retention())

        return file_path

    def _rotate_backups(self, target_dir, keep_count):
        try:
            backups = sorted(
                [path for path in target_dir.glob('*.zip') if path.is_file()],
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )
        except Exception as exc:
            _logger.warning('Unable to list backup files for rotation in %s: %s', target_dir, exc)
            return

        for old_backup in backups[keep_count:]:
            try:
                old_backup.unlink()
                _logger.info('Removed old backup: %s', old_backup)
            except Exception as exc:
                _logger.warning('Unable to remove old backup %s: %s', old_backup, exc)

    def _notify_success(self, file_path):
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Sauvegarde terminée'),
                'message': _('Backup créé: %s') % str(file_path),
                'type': 'success',
                'sticky': False,
            },
        }

    def action_backup_now(self):
        self.ensure_one()
        backup_directory = self._get_backup_directory()
        if not backup_directory:
            raise UserError(_(
                'Veuillez renseigner un dossier de sauvegarde avant de lancer le backup.'
            ))

        file_path = self._create_backup_file(backup_directory)
        self._set_setting('odoo_backup_manager.last_backup_date', fields.Date.to_string(fields.Date.context_today(self)))
        return self._notify_success(file_path)

    @api.model
    def cron_auto_backup(self):
        if not self._get_auto_enabled():
            return

        backup_directory = self._get_backup_directory()
        if not backup_directory:
            _logger.info('Automatic backup skipped: no backup directory configured')
            return

        today = fields.Date.context_today(self)
        last_backup_date = self._get_last_backup_date()
        frequency = self._get_backup_frequency()
        if not self._backup_due(frequency, last_backup_date, today):
            _logger.info(
                'Automatic backup skipped: not due yet (frequency=%s, last_backup=%s, today=%s)',
                frequency,
                last_backup_date,
                today,
            )
            return

        file_path = self._create_backup_file(backup_directory)
        self._set_setting('odoo_backup_manager.last_backup_date', fields.Date.to_string(today))
        _logger.info('Automatic backup created: %s', file_path)
        return True
