# -*- coding: utf-8 -*-

import io
import base64
from datetime import datetime, date
from odoo import models, fields, api
from odoo.exceptions import UserError

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    openpyxl = None


class JournalFinancierExportWizard(models.TransientModel):
    _name = 'journal.financier.export.wizard'
    _description = "Assistant d'Exportation du Journal Financier"

    def _get_year_selection(self):
        return [(str(year), str(year)) for year in range(2024, 2091)]

    export_type = fields.Selection([
        ('excel', 'Fichier Excel (.xlsx)'),
        ('pdf', 'Document PDF Imprimable'),
    ], string="Format d'export", default='excel', required=True)

    compte_financier = fields.Selection([
        ('all', 'Tous les comptes'),
        ('subvention_exploitation', "Subventions d'exploitation"),
        ('fonds_propres', "Fonds propres"),
    ], string="Compte financier", default='all', required=True)

    type_ecriture = fields.Selection([
        ('all', 'Tous les types'),
        ('ouverture', "Solde d'ouverture N-1"),
        ('depense_op', "Dépenses OP"),
        ('recette', "Recettes"),
        ('virement_interne', "Virements internes"),
        ('divers', "Opérations diverses"),
    ], string="Type d'écriture", default='all', required=True)

    periode_type = fields.Selection([
        ('all', 'Toutes les écritures'),
        ('exercice', 'Par exercice'),
        ('trimestre', 'Par trimestre'),
        ('mois', 'Par mois'),
        ('personnalise', 'Période personnalisée'),
    ], string="Période", default='all', required=True)

    exercice = fields.Selection(
        selection=_get_year_selection,
        string="Exercice",
        default=lambda self: str(fields.Date.today().year)
    )

    trimestre = fields.Selection([
        ('T1', '1er Trimestre (Jan - Mar)'),
        ('T2', '2ème Trimestre (Avr - Jun)'),
        ('T3', '3ème Trimestre (Juil - Sep)'),
        ('T4', '4ème Trimestre (Oct - Déc)'),
    ], string="Trimestre", default='T1')

    mois = fields.Selection([
        ('01', 'Janvier'),
        ('02', 'Février'),
        ('03', 'Mars'),
        ('04', 'Avril'),
        ('05', 'Mai'),
        ('06', 'Juin'),
        ('07', 'Juillet'),
        ('08', 'Août'),
        ('09', 'Septembre'),
        ('10', 'Octobre'),
        ('11', 'Novembre'),
        ('12', 'Décembre'),
    ], string="Mois", default='01')

    date_debut = fields.Date(string="Date début")
    date_fin = fields.Date(string="Date fin")

    file_data = fields.Binary(string="Fichier", readonly=True)
    file_name = fields.Char(string="Nom du fichier", readonly=True)
    state = fields.Selection([
        ('choose', 'Critères'),
        ('get', 'Téléchargement')
    ], default='choose')

    def _get_records_to_export(self):
        """Récupère les écritures de journal selon le contexte ou les filtres du wizard."""
        journal_obj = self.env['journal.financier.ligne']

        active_ids = self.env.context.get('active_ids')
        if active_ids and self.env.context.get('active_model') == 'journal.financier.ligne':
            return journal_obj.browse(active_ids).sorted(
                key=lambda r: (r.date_operation or date.min, r.sequence or 0, r.id or 0)
            )

        domain = [('active', '=', True)]

        # Filtre compte financier
        if self.compte_financier and self.compte_financier != 'all':
            domain.append(('compte_financier', '=', self.compte_financier))

        # Filtre type d'écriture
        if self.type_ecriture and self.type_ecriture != 'all':
            domain.append(('type_ecriture', '=', self.type_ecriture))

        # Filtres temporels basés sur date_operation
        year_str = self.exercice or str(fields.Date.today().year)
        if self.periode_type == 'exercice':
            domain.extend([
                ('date_operation', '>=', f'{year_str}-01-01'),
                ('date_operation', '<=', f'{year_str}-12-31')
            ])
        elif self.periode_type == 'trimestre':
            trim_map = {
                'T1': ('01-01', '03-31'),
                'T2': ('04-01', '06-30'),
                'T3': ('07-01', '09-30'),
                'T4': ('10-01', '12-31'),
            }
            start_m, end_m = trim_map.get(self.trimestre or 'T1', ('01-01', '03-31'))
            domain.extend([
                ('date_operation', '>=', f'{year_str}-{start_m}'),
                ('date_operation', '<=', f'{year_str}-{end_m}')
            ])
        elif self.periode_type == 'mois':
            m = self.mois or '01'
            last_days = {'01': 31, '02': 29, '03': 31, '04': 30, '05': 31, '06': 30,
                         '07': 31, '08': 31, '09': 30, '10': 31, '11': 30, '12': 31}
            last_d = last_days.get(m, 30)
            domain.extend([
                ('date_operation', '>=', f'{year_str}-{m}-01'),
                ('date_operation', '<=', f'{year_str}-{m}-{last_d}')
            ])
        elif self.periode_type == 'personnalise':
            if self.date_debut:
                domain.append(('date_operation', '>=', self.date_debut))
            if self.date_fin:
                domain.append(('date_operation', '<=', self.date_fin))

        return journal_obj.search(domain, order='date_operation asc, sequence asc, id asc')

    def _get_periode_label(self):
        year_str = self.exercice or str(fields.Date.today().year)
        if self.periode_type == 'all':
            return "Toutes les dates"
        elif self.periode_type == 'exercice':
            return f"Exercice {year_str}"
        elif self.periode_type == 'trimestre':
            trim_labels = {'T1': '1er Trimestre', 'T2': '2ème Trimestre', 'T3': '3ème Trimestre', 'T4': '4ème Trimestre'}
            return f"{trim_labels.get(self.trimestre, self.trimestre)} {year_str}"
        elif self.periode_type == 'mois':
            mois_labels = dict(self._fields['mois'].selection)
            return f"{mois_labels.get(self.mois, self.mois)} {year_str}"
        elif self.periode_type == 'personnalise':
            d_deb = self.date_debut.strftime('%d/%m/%Y') if self.date_debut else "Début"
            d_fin = self.date_fin.strftime('%d/%m/%Y') if self.date_fin else "Fin"
            return f"Du {d_deb} au {d_fin}"
        return ""

    def _get_compte_label(self):
        if self.compte_financier == 'subvention_exploitation':
            return "Subventions d'exploitation"
        elif self.compte_financier == 'fonds_propres':
            return "Fonds propres"
        return "Tous les comptes financiers"

    def action_generate_export(self):
        self.ensure_one()
        records = self._get_records_to_export()

        if not records:
            raise UserError("Aucune écriture du Journal Financier ne correspond aux critères sélectionnés.")

        if self.export_type == 'pdf':
            report_action = self.env.ref('ordre_paiement.action_report_journal_financier')
            return report_action.with_context(
                periode_label=self._get_periode_label(),
                compte_label=self._get_compte_label()
            ).report_action(records)

        if not openpyxl:
            raise UserError("La bibliothèque openpyxl est requise pour l'exportation Excel.")

        file_content = self._generate_excel_binary(records)
        now_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_name = f"Journal_Financier_{now_str}.xlsx"

        self.write({
            'state': 'get',
            'file_data': base64.b64encode(file_content),
            'file_name': file_name,
        })

        return {
            'type': 'ir.actions.act_window',
            'name': "Télécharger le Journal Financier Excel",
            'res_model': 'journal.financier.export.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def _generate_excel_binary(self, records):
        """Génère le fichier binaire Excel avec les 19 colonnes officielles A à S."""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Journal Financier"

        # Styles
        title_font = Font(name='Calibri', size=14, bold=True, color='FFFFFF')
        title_fill = PatternFill(start_color='1E293B', end_color='1E293B', fill_type='solid')

        info_font = Font(name='Calibri', size=10, italic=True)
        header_font = Font(name='Calibri', size=10, bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')

        data_font = Font(name='Calibri', size=9)
        total_font = Font(name='Calibri', size=10, bold=True)
        total_fill = PatternFill(start_color='E2E8F0', end_color='E2E8F0', fill_type='solid')

        thin_side = Side(border_style="thin", color="CCCCCC")
        thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        double_bottom = Border(top=thin_side, bottom=Side(border_style="double", color="000000"))

        align_center = Alignment(horizontal='center', vertical='center')
        align_left = Alignment(horizontal='left', vertical='center')
        align_right = Alignment(horizontal='right', vertical='center')

        # Ligne 1 : Titre principal
        ws.merge_cells('A1:S1')
        title_cell = ws['A1']
        title_cell.value = "JOURNAL FINANCIER DES OPÉRATIONS DE TRÉSORERIE"
        title_cell.font = title_font
        title_cell.fill = title_fill
        title_cell.alignment = align_center
        ws.row_dimensions[1].height = 30

        # Ligne 2 : Métadonnées
        ws.merge_cells('A2:S2')
        meta_cell = ws['A2']
        compte_lbl = self._get_compte_label()
        periode_lbl = self._get_periode_label()
        gen_date = fields.Date.today().strftime('%d/%m/%Y')
        meta_cell.value = f"Compte : {compte_lbl}  |  Période : {periode_lbl}  |  Édité le : {gen_date}"
        meta_cell.font = info_font
        meta_cell.alignment = align_left
        ws.row_dimensions[2].height = 20

        # Ligne 3 : 19 Colonnes officielles (A à S)
        headers = [
            "A - N° OP / Réf.",
            "B - N° Compte",
            "C - Nature Rubrique",
            "D - Année Origine",
            "E - Col. Libre",
            "F - Bénéficiaire / Désignation",
            "G - N° Avis Achat",
            "H - Date Avis",
            "I - Date PV Nom.",
            "J - Date PV Ouv.",
            "K - Date BC",
            "L - N° BC / Marché / Conv.",
            "M - N° Facture",
            "N - Réf. Paiement",
            "O - Date Opération",
            "P - Recettes (DH)",
            "Q - Dépenses (DH)",
            "R - Solde Cumulé (DH)",
            "S - Date Décaissement",
        ]

        for col_idx, h in enumerate(headers, 1):
            c = ws.cell(row=3, column=col_idx, value=h)
            c.font = header_font
            c.fill = header_fill
            c.alignment = align_center
            c.border = thin_border
        ws.row_dimensions[3].height = 26

        # Données
        current_row = 4
        tot_recettes = 0.0
        tot_depenses = 0.0
        solde_final = 0.0

        for rec in records:
            r_val = rec.montant_recette or 0.0
            d_val = rec.montant_depense or 0.0
            tot_recettes += r_val
            tot_depenses += d_val
            solde_final = rec.solde_cumule or 0.0

            row_data = [
                rec.numero_op or "-",
                rec.compte_numero or "-",
                rec.nature_rubrique or "-",
                rec.annee_origine or "-",
                rec.colonne_libre or "-",
                rec.libelle or "-",
                rec.avis_achat_numero or "-",
                rec.avis_achat_date.strftime('%d/%m/%Y') if rec.avis_achat_date else "-",
                rec.date_pv_nomination.strftime('%d/%m/%Y') if rec.date_pv_nomination else "-",
                rec.date_pv_ouverture.strftime('%d/%m/%Y') if rec.date_pv_ouverture else "-",
                rec.date_bc.strftime('%d/%m/%Y') if rec.date_bc else "-",
                rec.numero_bc or "-",
                rec.numero_facture or "-",
                rec.reference_paiement or "-",
                rec.date_operation.strftime('%d/%m/%Y') if rec.date_operation else "-",
                r_val,
                d_val,
                rec.solde_cumule or 0.0,
                rec.date_decaissement.strftime('%d/%m/%Y') if rec.date_decaissement else "-",
            ]

            for col_idx, val in enumerate(row_data, 1):
                cell = ws.cell(row=current_row, column=col_idx, value=val)
                cell.font = data_font
                cell.border = thin_border

                # Alignements & Formats
                if col_idx in [16, 17, 18]:
                    cell.alignment = align_right
                    cell.number_format = '#,##0.00 "DH"'
                elif col_idx in [1, 2, 4, 7, 8, 9, 10, 11, 13, 14, 15, 19]:
                    cell.alignment = align_center
                else:
                    cell.alignment = align_left

            ws.row_dimensions[current_row].height = 18
            current_row += 1

        # Ligne de Totaux & Solde Final
        ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=15)
        lbl_tot = ws.cell(row=current_row, column=1, value="TOTAUX DES FLUX & SOLDE DE CLÔTURE")
        lbl_tot.font = total_font
        lbl_tot.fill = total_fill
        lbl_tot.alignment = align_right

        # Bordures fusion
        for col in range(1, 16):
            ws.cell(row=current_row, column=col).border = double_bottom
            ws.cell(row=current_row, column=col).fill = total_fill

        # Total Recettes
        c_rec = ws.cell(row=current_row, column=16, value=tot_recettes)
        c_rec.font = total_font
        c_rec.fill = total_fill
        c_rec.alignment = align_right
        c_rec.border = double_bottom
        c_rec.number_format = '#,##0.00 "DH"'

        # Total Dépenses
        c_dep = ws.cell(row=current_row, column=17, value=tot_depenses)
        c_dep.font = total_font
        c_dep.fill = total_fill
        c_dep.alignment = align_right
        c_dep.border = double_bottom
        c_dep.number_format = '#,##0.00 "DH"'

        # Solde Final
        c_solde = ws.cell(row=current_row, column=18, value=solde_final)
        c_solde.font = total_font
        c_solde.fill = total_fill
        c_solde.alignment = align_right
        c_solde.border = double_bottom
        c_solde.number_format = '#,##0.00 "DH"'

        c_dec = ws.cell(row=current_row, column=19, value="-")
        c_dec.fill = total_fill
        c_dec.border = double_bottom
        c_dec.alignment = align_center

        ws.row_dimensions[current_row].height = 22

        # Freeze Panes en-dessous des en-têtes
        ws.freeze_panes = 'A4'

        # Ajustement des largeurs de colonnes
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 11)

        ws.column_dimensions['F'].width = 30  # Bénéficiaire
        ws.column_dimensions['C'].width = 25  # Nature rubrique
        ws.column_dimensions['A'].width = 16  # N° OP

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output.read()
