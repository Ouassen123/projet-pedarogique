# -*- coding: utf-8 -*-

import io
import base64
from datetime import datetime, date
from odoo import models, fields, api
from odoo.exceptions import UserError

try:
    import openpyxl
except ImportError:
    openpyxl = None


class JournalFinancierImportWizard(models.TransientModel):
    _name = 'journal.financier.import.wizard'
    _description = "Assistant d'Importation du Journal Financier Excel"

    file = fields.Binary(string="Fichier Excel (.xlsx)", required=True)
    filename = fields.Char(string="Nom du fichier")
    state = fields.Selection([
        ('draft', 'Sélection du fichier'),
        ('preview', 'Aperçu & Contrôle de cohérence'),
        ('done', 'Importation terminée'),
    ], default='draft', string="État")

    total_lignes_excel = fields.Integer(string="Lignes lues dans Excel", readonly=True)
    lignes_valides_count = fields.Integer(string="Écritures valides à importer", readonly=True)
    lignes_ignorees_count = fields.Integer(string="Lignes ignorées (totaux/vides)", readonly=True)
    
    solde_ouverture = fields.Monetary(
        string="Solde d'ouverture N-1 (DH)",
        currency_field='currency_id',
        readonly=True
    )
    total_recettes = fields.Monetary(
        string="Total Recettes (DH)",
        currency_field='currency_id',
        readonly=True
    )
    total_depenses = fields.Monetary(
        string="Total Dépenses (DH)",
        currency_field='currency_id',
        readonly=True
    )
    solde_final_calcule = fields.Monetary(
        string="Solde final calculé (DH)",
        currency_field='currency_id',
        readonly=True
    )
    solde_final_excel = fields.Monetary(
        string="Solde final Excel (DH)",
        currency_field='currency_id',
        readonly=True
    )

    has_duplicates = fields.Boolean(string="Doublons détectés", readonly=True, default=False)
    has_errors = fields.Boolean(string="Erreurs bloquantes", readonly=True, default=False)
    log_details = fields.Html(string="Rapport de contrôle", readonly=True)
    currency_id = fields.Many2one(
        'res.currency',
        string="Devise",
        default=lambda self: self.env.company.currency_id
    )

    def _parse_and_validate_file(self):
        """
        Analyse et valide l'intégralité du fichier Excel en mémoire (Dry Run).
        Retourne : (vals_list, stats_dict)
        """
        self.ensure_one()
        if not self.file:
            raise UserError("Veuillez sélectionner un fichier Excel (.xlsx).")

        if not openpyxl:
            raise UserError("La bibliothèque python 'openpyxl' est requise pour l'importation Excel.")

        try:
            file_bytes = base64.b64decode(self.file)
            workbook = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
        except Exception as e:
            raise UserError(f"Impossible de lire le fichier Excel : {str(e)}")

        sheet = None
        for name in workbook.sheetnames:
            if 'journal' in name.lower():
                sheet = workbook[name]
                break

        if not sheet:
            raise UserError(
                f"Le classeur ne contient aucune feuille 'journal'. Feuilles disponibles : {', '.join(workbook.sheetnames)}"
            )

        # Extraction des métadonnées du compte (Lignes 2 et 3)
        compte_financier = 'subvention_exploitation'

        vals_list = []
        lignes_ignorees = 0
        running_solde = 0.0
        solde_ouverture_val = 0.0
        solde_final_excel_val = 0.0
        tot_recettes = 0.0
        tot_depenses = 0.0
        errors = []
        duplicates = []

        # Récupération des signatures d'écritures existantes en base Odoo pour anti-doublon robuste
        existing_records = self.env['journal.financier.ligne'].search([('active', '=', True)])
        existing_signatures = set()
        for rec in existing_records:
            sig = (
                rec.compte_financier,
                str(rec.date_operation or ''),
                str(rec.numero_op or '').strip(),
                str(rec.libelle or '').strip(),
                str(rec.reference_paiement or '').strip(),
                str(rec.numero_facture or '').strip(),
                round(rec.montant_recette or 0.0, 2),
                round(rec.montant_depense or 0.0, 2),
            )
            existing_signatures.add(sig)

        def clean_str(val):
            if val is None:
                return False
            s = str(val).strip()
            return s if s else False

        def parse_date(val):
            if not val:
                return False
            if isinstance(val, (datetime, date)):
                return val.strftime('%Y-%m-%d')
            s = str(val).strip()
            for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%Y-%m-%d %H:%M:%S', '%d-%m-%Y'):
                try:
                    return datetime.strptime(s, fmt).strftime('%Y-%m-%d')
                except ValueError:
                    continue
            return False

        header_found = False
        start_row = 1

        for r in range(1, min(15, sheet.max_row + 1)):
            c1 = clean_str(sheet.cell(r, 1).value)
            if c1 and ('n° op' in c1.lower() or 'no op' in c1.lower() or 'n°' in c1.lower()):
                header_found = True
                start_row = r + 1
                break

        if not header_found:
            start_row = 9

        total_rows_read = 0

        for r in range(start_row, sheet.max_row + 1):
            row_vals = [sheet.cell(r, c).value for c in range(1, 20)]
            total_rows_read += 1

            if all(v is None or str(v).strip() == '' for v in row_vals):
                lignes_ignorees += 1
                continue

            num_op = clean_str(row_vals[0])
            compte_num = clean_str(row_vals[1])
            nature_rub = clean_str(row_vals[2])
            annee_orig = clean_str(row_vals[3])
            col_libre = clean_str(row_vals[4])
            libelle = clean_str(row_vals[5])
            num_avis = clean_str(row_vals[6])
            date_avis = parse_date(row_vals[7])
            date_pv_nom = parse_date(row_vals[8])
            date_pv_ouv = parse_date(row_vals[9])
            date_bc = parse_date(row_vals[10])
            num_bc = clean_str(row_vals[11])
            num_fact = clean_str(row_vals[12])
            ref_pay = clean_str(row_vals[13])
            date_pay = parse_date(row_vals[14])
            recette_val = float(row_vals[15] or 0.0) if row_vals[15] is not None else 0.0
            depense_val = float(row_vals[16] or 0.0) if row_vals[16] is not None else 0.0
            solde_excel_val = float(row_vals[17] or 0.0) if row_vals[17] is not None else 0.0
            date_dec = parse_date(row_vals[18])

            # Détection de ligne de totalisation
            first_text = ' '.join([str(v) for v in row_vals[:6] if v]).lower()
            if 'total à reporter' in first_text or 'total a reporter' in first_text or 'total' in (libelle or '').lower():
                lignes_ignorees += 1
                solde_final_excel_val = solde_excel_val
                continue

            if not libelle:
                errors.append(f"Ligne {r} : Le libellé (Bénéficiaire / Désignation) est obligatoire.")
                continue

            if not date_pay:
                errors.append(f"Ligne {r} : Date d'opération manquante ou format invalide ({row_vals[14]}).")
                continue

            if recette_val < 0 or depense_val < 0:
                errors.append(f"Ligne {r} : Montants négatifs interdits (Recette: {recette_val}, Dépense: {depense_val}).")
                continue

            if recette_val > 0 and depense_val > 0:
                errors.append(f"Ligne {r} : Une écriture ne peut comporter simultanément une Recette et une Dépense.")
                continue

            # Qualification du type d'écriture et de la séquence
            if 'disponible au 31/12' in (libelle or '').lower():
                type_ecr = 'ouverture'
                seq = 0
                solde_ouverture_val = recette_val
            elif num_op and str(num_op).startswith('OR.'):
                type_ecr = 'recette'
                seq = r * 10
            elif num_op and '/T' in str(num_op):
                type_ecr = 'virement_interne'
                seq = r * 10
            elif recette_val > 0:
                type_ecr = 'recette'
                seq = r * 10
            else:
                type_ecr = 'depense_op'
                seq = r * 10

            tot_recettes += recette_val
            tot_depenses += depense_val
            running_solde += recette_val - depense_val

            # Contrôle de cohérence avec le solde de la ligne Excel
            if abs(running_solde - solde_excel_val) > 0.01:
                errors.append(
                    f"Ligne {r} (Réf: {num_op or libelle}) : Discordance de solde. "
                    f"Calculé: {running_solde:.2f} DH vs Excel: {solde_excel_val:.2f} DH"
                )

            # Contrôle anti-doublon contre la base Odoo
            sig = (
                compte_financier,
                str(date_pay),
                str(num_op or '').strip(),
                str(libelle or '').strip(),
                str(ref_pay or '').strip(),
                str(num_fact or '').strip(),
                round(recette_val, 2),
                round(depense_val, 2),
            )
            if sig in existing_signatures:
                duplicates.append(
                    f"Ligne {r} : Doublon détecté en base Odoo -> N° OP: {num_op or '-'}, "
                    f"Date: {date_pay}, Libellé: '{libelle}', Montant: {depense_val or recette_val} DH"
                )

            vals_list.append({
                'numero_op': num_op,
                'compte_numero': compte_num,
                'nature_rubrique': nature_rub,
                'annee_origine': annee_orig,
                'colonne_libre': col_libre,
                'libelle': libelle,
                'avis_achat_numero': num_avis,
                'avis_achat_date': date_avis,
                'date_pv_nomination': date_pv_nom,
                'date_pv_ouverture': date_pv_ouv,
                'date_bc': date_bc,
                'numero_bc': num_bc,
                'numero_facture': num_fact,
                'reference_paiement': ref_pay,
                'date_operation': date_pay,
                'montant_recette': recette_val,
                'montant_depense': depense_val,
                'date_decaissement': date_dec,
                'compte_financier': compte_financier,
                'type_ecriture': type_ecr,
                'sequence': seq,
                'active': True,
            })

        if not solde_final_excel_val and vals_list:
            solde_final_excel_val = row_vals[17] if len(row_vals) > 17 and row_vals[17] else running_solde

        stats = {
            'total_rows_read': total_rows_read,
            'lignes_valides_count': len(vals_list),
            'lignes_ignorees_count': lignes_ignorees,
            'solde_ouverture': solde_ouverture_val,
            'total_recettes': tot_recettes,
            'total_depenses': tot_depenses,
            'solde_final_calcule': running_solde,
            'solde_final_excel': solde_final_excel_val or running_solde,
            'errors': errors,
            'duplicates': duplicates,
        }

        return vals_list, stats

    def action_preview(self):
        """Exécute l'analyse préalable et affiche l'écran d'aperçu & contrôle."""
        self.ensure_one()
        vals_list, stats = self._parse_and_validate_file()

        has_err = bool(stats['errors'])
        has_dup = bool(stats['duplicates'])

        log_html = ["<div style='font-family: sans-serif; font-size: 13px; line-height: 1.5;'>"]
        
        if has_dup:
            log_html.append(
                f"<div class='alert alert-danger' style='padding: 10px; border-radius: 4px; margin-bottom: 10px; background-color: #fee2e2; color: #991b1b; border: 1px solid #f87171;'>"
                f"<strong>⚠️ BLOCAGE : {len(stats['duplicates'])} collision(s) de doublons détectée(s) en base Odoo.</strong><br/>"
                f"L'importation est strictement bloquée pour préserver l'intégrité financière.<br/>"
                f"<ul>"
            )
            for d in stats['duplicates'][:10]:
                log_html.append(f"<li>{d}</li>")
            if len(stats['duplicates']) > 10:
                log_html.append(f"<li>... et {len(stats['duplicates']) - 10} autre(s) collision(s).</li>")
            log_html.append("</ul></div>")

        if has_err:
            log_html.append(
                f"<div class='alert alert-danger' style='padding: 10px; border-radius: 4px; margin-bottom: 10px; background-color: #fee2e2; color: #991b1b; border: 1px solid #f87171;'>"
                f"<strong>❌ ERREURS BLOQUANTES ({len(stats['errors'])} anomalie(s)) :</strong><br/>"
                f"<ul>"
            )
            for e in stats['errors'][:10]:
                log_html.append(f"<li>{e}</li>")
            if len(stats['errors']) > 10:
                log_html.append(f"<li>... et {len(stats['errors']) - 10} autre(s) anomalie(s).</li>")
            log_html.append("</ul></div>")

        if not has_err and not has_dup:
            log_html.append(
                f"<div class='alert alert-success' style='padding: 10px; border-radius: 4px; margin-bottom: 10px; background-color: #dcfce7; color: #166534; border: 1px solid #86efac;'>"
                f"<strong>✅ CONTRÔLE DE COHÉRENCE RÉUSSI</strong><br/>"
                f"• Écritures valides prêtes à être importées : <strong>{stats['lignes_valides_count']}</strong><br/>"
                f"• Ligne d'ouverture N-1 : <strong>{stats['solde_ouverture']:,.2f} DH</strong><br/>"
                f"• Total Recettes : <strong>{stats['total_recettes']:,.2f} DH</strong><br/>"
                f"• Total Dépenses : <strong>{stats['total_depenses']:,.2f} DH</strong><br/>"
                f"• Solde final calculé continu : <strong>{stats['solde_final_calcule']:,.2f} DH</strong> (Concordance parfaite avec Excel)<br/>"
                f"• Doublons en base : <strong>0</strong><br/>"
                f"• Anomalies de format : <strong>0</strong>"
                f"</div>"
            )

        log_html.append("</div>")

        self.write({
            'state': 'preview',
            'total_lignes_excel': stats['total_rows_read'],
            'lignes_valides_count': stats['lignes_valides_count'],
            'lignes_ignorees_count': stats['lignes_ignorees_count'],
            'solde_ouverture': stats['solde_ouverture'],
            'total_recettes': stats['total_recettes'],
            'total_depenses': stats['total_depenses'],
            'solde_final_calcule': stats['solde_final_calcule'],
            'solde_final_excel': stats['solde_final_excel'],
            'has_duplicates': has_dup,
            'has_errors': has_err,
            'log_details': ''.join(log_html),
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'journal.financier.import.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_import(self):
        """Valide et insère les écritures dans une transaction atomique."""
        self.ensure_one()
        vals_list, stats = self._parse_and_validate_file()

        if stats['errors']:
            raise UserError(f"Importation impossible : {len(stats['errors'])} erreur(s) bloquante(s) détectée(s).")

        if stats['duplicates']:
            raise UserError(
                f"Importation bloquée : {len(stats['duplicates'])} doublon(s) détecté(s) en base Odoo. "
                "Une revue manuelle est exigée."
            )

        JournalObj = self.env['journal.financier.ligne']

        # Transaction atomique
        with self.env.cr.savepoint():
            created_records = JournalObj.create(vals_list)
            
            # Vérification de sécurité du solde final en base
            created_records._recompute_comptes_soldes()
            last_record = JournalObj.search([
                ('compte_financier', '=', 'subvention_exploitation'),
                ('active', '=', True)
            ], order='date_operation desc, sequence desc, id desc', limit=1)

            final_db_solde = last_record.solde_cumule if last_record else 0.0

            if abs(final_db_solde - stats['solde_final_calcule']) > 0.01:
                raise UserError(
                    f"Échec du contrôle de solde en base : Solde calculé {final_db_solde:.2f} DH "
                    f"diffère du solde attendu {stats['solde_final_calcule']:.2f} DH. Annulation complète."
                )

        self.write({'state': 'done'})

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': "Importation réussie",
                'message': f"{len(vals_list)} écritures du Journal Financier 2025 ont été importées avec succès (Solde final : {final_db_solde:,.2f} DH).",
                'type': 'success',
                'sticky': False,
            }
        }

    def action_reset(self):
        """Réinitialise l'assistant pour choisir un nouveau fichier."""
        self.ensure_one()
        self.write({
            'state': 'draft',
            'file': False,
            'filename': False,
            'log_details': False,
            'has_duplicates': False,
            'has_errors': False,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'journal.financier.import.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
