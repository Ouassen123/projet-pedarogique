import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['--db_host=projetpedarogique-db-1', '--db_user=odoo', '--db_password=odoo', '-d', 'fsjest', '--stop-after-init', '--no-http'])
registry = Registry('fsjest')

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})

    Enseignant = env['master.enseignant']
    EmploiTemps = env['master.emploi.temps']
    Payment = env['master.economic.payment']
    Module = env['master.module']
    Filiere = env['master.filiere']
    Salle = env['master.salle']

    teachers = Enseignant.search([], limit=5)
    print(f"Found {len(teachers)} teachers")
    for t in teachers:
        print(f"  Teacher {t.id}: {t.prenom} {t.nom}")

    modules = Module.search([], limit=5)
    print(f"Found {len(modules)} modules")

    filieres = Filiere.search([], limit=3)
    print(f"Found {len(filieres)} filieres")

    salles = Salle.search([], limit=10)
    print(f"Found {len(salles)} salles")
    for s in salles:
        print(f"  S{s.id}: {s.nom} type={getattr(s, 'type_salle', 'N/A')}")

    if not modules or not filieres or not salles:
        print("ERROR: Missing modules/filieres/salles for demo data")
        cr.rollback()
        exit(1)

    # Find compatible rooms
    salles_cours = Salle.search([('type_salle', 'in', ['cours', 'amphi', 'td'])], limit=5)
    salles_tp = Salle.search([('type_salle', 'in', ['tp', 'amphi'])], limit=5)
    salles_eval = Salle.search([('type_salle', 'in', ['evaluation', 'amphi'])], limit=5)
    print(f"Cours rooms: {len(salles_cours)}, TP rooms: {len(salles_tp)}, Eval rooms: {len(salles_eval)}")

    # Fallback: if no typed rooms, just use all salles
    if not salles_cours:
        salles_cours = salles
    if not salles_tp:
        salles_tp = salles
    if not salles_eval:
        salles_eval = salles

    from datetime import date, timedelta

    # Clean old demo data if any
    old_payments = Payment.search([("name", "like", "Paiement ")])
    if old_payments:
        old_payments.unlink()
    old_sessions = EmploiTemps.search([("state", "=", "realise"), ("date", ">=", "2025-07-01"), ("date", "<=", "2025-07-31")])
    if old_sessions:
        old_sessions.unlink()

    base_date = date(2025, 7, 1)
    sessions_created = []

    type_seances = ['cours', 'td', 'tp', 'evaluation']
    durees = [2.0, 1.5, 3.0, 2.0, 1.5, 2.0, 3.0, 2.0]
    heures_debut = [9.0, 11.0, 14.0, 16.0]

    idx = 0
    day_offset = 0
    for teacher in teachers[:3]:
        for i in range(6):
            d = base_date + timedelta(days=day_offset)
            # Skip Sundays (weekday 6)
            while d.weekday() == 6:
                day_offset += 1
                d = base_date + timedelta(days=day_offset)
            ts = type_seances[idx % 4]
            hd = heures_debut[idx % 4]
            dur = durees[idx % len(durees)]
            # Pick compatible room
            if ts == 'tp':
                room = salles_tp[idx % len(salles_tp)]
            elif ts == 'evaluation':
                room = salles_eval[idx % len(salles_eval)]
            else:
                room = salles_cours[idx % len(salles_cours)]
            session = EmploiTemps.create({
                'enseignant_id': teacher.id,
                'module_id': modules[idx % len(modules)].id,
                'filiere_id': filieres[idx % len(filieres)].id,
                'salle_id': room.id,
                'date': d,
                'heure_debut': hd,
                'heure_fin': hd + dur,
                'type_seance': ts,
                'state': 'realise',
                'duree': dur,
            })
            sessions_created.append(session)
            idx += 1
            day_offset += 2

    print(f"Created {len(sessions_created)} realized sessions")

    payments_created = []
    for teacher in teachers[:3]:
        payment = Payment.create({
            'name': f'Paiement {teacher.nom} - Juillet 2025',
            'enseignant_id': teacher.id,
            'date_debut': date(2025, 7, 1),
            'date_fin': date(2025, 7, 31),
            'taux_cours': 150.0,
            'taux_td': 120.0,
            'taux_tp': 100.0,
            'taux_evaluation': 80.0,
        })
        payment.action_compute_lines()
        payments_created.append(payment)
        print(f"  Payment {payment.name}: {payment.total_heures}h, {payment.total_montant} DH, {len(payment.line_ids)} lines")

    print(f"Created {len(payments_created)} payments")

    # Test PDF generation
    if payments_created:
        p = payments_created[0]
        pdf_content, ext = env['ir.actions.report']._render_qweb_pdf('gestion_des_masters.action_report_economic_payment', res_ids=[p.id])
        print(f"PDF generated: {len(pdf_content)} bytes, extension: {ext}")
        with open('/tmp/test_payment.pdf', 'wb') as f:
            f.write(pdf_content)
        print("PDF saved to /tmp/test_payment.pdf")
        # Also generate for all 3 payments
        for idx, pay in enumerate(payments_created):
            pdf, _ = env['ir.actions.report']._render_qweb_pdf('gestion_des_masters.action_report_economic_payment', res_ids=[pay.id])
            with open(f'/tmp/test_payment_{idx+1}.pdf', 'wb') as f:
                f.write(pdf)
            print(f"  Payment {idx+1} PDF: {len(pdf)} bytes -> /tmp/test_payment_{idx+1}.pdf")

    cr.commit()
    print("DONE - demo data created and PDF tested")
