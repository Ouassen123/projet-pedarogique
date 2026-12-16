# -*- coding: utf-8 -*-
{
    'name': 'Odoo Backup Manager',
    'version': '19.0.1.0.0',
    'category': 'Tools',
    'summary': 'Manual backup button for database backup to a server folder',
    'description': 'Adds a button in Settings to create a ZIP backup of the current database and filestore to a configurable folder.',
    'author': 'Cascade',
    'website': '',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'views/backup_restore_wizard_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
