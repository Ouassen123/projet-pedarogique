import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['--db_host=projetpedarogique-db-1', '--db_user=odoo', '--db_password=odoo', '-d', 'fsjest', '--stop-after-init', '--no-http'])
registry = Registry('fsjest')

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})

    # Test enseignant report
    try:
        teacher = env['master.enseignant'].search([], limit=1)
        print("Testing enseignant report with teacher id=%s" % teacher.id)
        pdf_content, ext = env['ir.actions.report']._render_qweb_pdf('gestion_des_masters.report_enseignant_fiche', res_ids=[teacher.id])
        print("Enseignant PDF: %d bytes" % len(pdf_content))
    except Exception as e:
        print("Enseignant report error: %s" % e)

    # Test economic payment report
    try:
        teacher = env['master.enseignant'].search([], limit=1)
        payment = env['master.economic.payment'].create({
            'name': 'Test PDF Payment',
            'enseignant_id': teacher.id,
            'date_debut': '2025-07-01',
            'date_fin': '2025-07-31',
            'taux_cours': 150.0,
            'taux_td': 120.0,
            'taux_tp': 100.0,
            'taux_evaluation': 80.0,
        })
        payment.action_compute_lines()
        print("Payment created: id=%s, lines=%d" % (payment.id, len(payment.line_ids)))
        pdf_content, ext = env['ir.actions.report']._render_qweb_pdf('gestion_des_masters.action_report_economic_payment', res_ids=[payment.id])
        print("Economic PDF: %d bytes" % len(pdf_content))
        with open('/tmp/test_payment.pdf', 'wb') as f:
            f.write(pdf_content)
        print("PDF saved to /tmp/test_payment.pdf")
    except Exception as e:
        print("Economic report error: %s" % e)
        import traceback
        traceback.print_exc()

    cr.rollback()
