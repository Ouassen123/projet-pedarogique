import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['--db_host=projetpedarogique-db-1', '--db_user=odoo', '--db_password=odoo', '-d', 'fsjest', '--stop-after-init', '--no-http'])
registry = Registry('fsjest')

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    # Check report exists
    try:
        report = env.ref('gestion_des_masters.action_report_economic_payment')
        print("Report found: id=%s, name=%s, report_name=%s, model=%s" % (report.id, report.name, report.report_name, report.model))
    except Exception as e:
        print("Report not found: %s" % e)

    # Check enseignant report for comparison
    try:
        report2 = env.ref('gestion_des_masters.report_enseignant_fiche')
        print("Enseignant report: id=%s, name=%s, report_name=%s, model=%s" % (report2.id, report2.name, report2.report_name, report2.model))
    except Exception as e:
        print("Enseignant report not found: %s" % e)

    # Check payments exist
    payments = env['master.economic.payment'].search([])
    print("Payments in DB: %d" % len(payments))
    for p in payments:
        print("  P%s: %s, state=%s, heures=%.1f, montant=%.1f, lines=%d" % (p.id, p.name, p.state, p.total_heures, p.total_montant, len(p.line_ids)))

    cr.rollback()
