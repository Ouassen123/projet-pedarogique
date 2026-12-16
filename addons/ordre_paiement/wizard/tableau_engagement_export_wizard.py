# -*- coding: utf-8 -*-

import io
import base64
from datetime import datetime
from odoo import models, fields, api
from odoo.exceptions import UserError

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    openpyxl = None


class TableauEngagementExportWizard(models.TransientModel):
    _name = 'tableau.engagement.export.wizard'
    _description = "Assistant d'Exportation du Tableau d'Engagement"

    def _get_year_selection(self):
        return [(str(year), str(year)) for year in range(2024, 2091)]

    export_type = fields.Selection([
        ('excel', 'Fichier Excel (.xlsx)'),
        ('pdf', 'Document PDF Imprimable'),
    ], string="Format d'export", default='excel', required=True)

    exercice_origine = fields.Selection(
        selection=_get_year_selection,
        string="Exercice d'origine"
    )

    mode_engagement = fields.Selection([
        ('avis_achat', "Avis d'achat"),
        ('depense_urgence', "Dépense urgente"),
        ('convention', "Convention"),
        ('marche', "Marché public"),
    ], string="Mode d'engagement")

    etat = fields.Selection([
        ('paye', "Payé"),
        ('en_cours', "En cours"),
        ('impayee', "Impayée"),
    ], string="État des OP")

    situation_financiere = fields.Selection([
        ('solde', "Soldé"),
        ('partiellement_paye', "Partiellement payé"),
        ('non_paye', "Non payé"),
        ('depassement', "Dépassement"),
    ], string="Situation financière")

    inclure_situation_financiere = fields.Boolean(
        string="Inclure la colonne Situation financière",
        default=False,
        help="Ajoute une 17e colonne analytique (Situation financière) à la fin du tableau officiel. "
             "Par défaut, l'export respecte strictement les 16 colonnes officielles du cahier des charges."
    )

    file_data = fields.Binary(string="Fichier", readonly=True)
    file_name = fields.Char(string="Nom du fichier", readonly=True)
    state = fields.Selection([
        ('choose', 'Critères'),
        ('get', 'Téléchargement')
    ], default='choose')

    def _get_records_to_export(self):
        """Récupère les enregistrements selon le contexte actif ou les critères sélectionnés."""
        tableau_obj = self.env['tableau.engagement.consolide']
        
        # Si invoqué depuis des enregistrements sélectionnés dans la liste
        active_ids = self.env.context.get('active_ids')
        if active_ids and self.env.context.get('active_model') == 'tableau.engagement.consolide':
            return tableau_obj.browse(active_ids)
        
        # Sinon applique les filtres choisis
        domain = []
        if self.exercice_origine:
            domain.append(('exercice_origine', '=', self.exercice_origine))
        if self.mode_engagement:
            domain.append(('mode_engagement', '=', self.mode_engagement))
        if self.etat:
            domain.append(('etat', '=', self.etat))
        if self.situation_financiere:
            domain.append(('situation_financiere', '=', self.situation_financiere))
            
        return tableau_obj.search(domain)

    def action_generate_export(self):
        self.ensure_one()
        records = self._get_records_to_export()
        
        if not records:
            raise UserError("Aucun engagement consolidé ne correspond aux critères sélectionnés.")

        if self.export_type == 'pdf':
            # Déclenche le rapport QWeb PDF
            report_action = self.env.ref('ordre_paiement.action_report_tableau_engagement_consolide')
            return report_action.report_action(records)

        # Génération Excel (.xlsx) via openpyxl
        if not openpyxl:
            raise UserError("La bibliothèque openpyxl est requise pour l'export Excel.")

        file_content = self._generate_excel_binary(records)
        now_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_name = f"Tableau_Engagement_Consolide_{now_str}.xlsx"

        self.write({
            'state': 'get',
            'file_data': base64.b64encode(file_content),
            'file_name': file_name,
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def _generate_excel_binary(self, records):
        """Construit le classeur Excel professionnel respectant les 16 colonnes officielles."""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Tableau d'Engagement"
        ws.views.sheetView[0].showGridLines = True

        # Styles
        font_title = Font(name="Calibri", size=14, bold=True, color="1A365D")
        font_meta = Font(name="Calibri", size=10, italic=True, color="4A5568")
        font_header = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        font_data = Font(name="Calibri", size=10)
        font_total = Font(name="Calibri", size=10, bold=True, color="1A365D")

        fill_header = PatternFill(start_color="1A365D", end_color="1A365D", fill_type="solid")
        fill_zebra = PatternFill(start_color="F7FAFC", end_color="F7FAFC", fill_type="solid")
        fill_total = PatternFill(start_color="EDF2F7", end_color="EDF2F7", fill_type="solid")

        align_center = Alignment(horizontal="center", vertical="center")
        align_left = Alignment(horizontal="left", vertical="center")
        align_right = Alignment(horizontal="right", vertical="center")

        thin_side = Side(style="thin", color="CBD5E0")
        thick_top = Side(style="thin", color="1A365D")
        double_bottom = Side(style="double", color="1A365D")

        border_cell = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        border_total = Border(left=thin_side, right=thin_side, top=thick_top, bottom=double_bottom)

        inclure_sf = self.inclure_situation_financiere
        last_col_letter = 'Q' if inclure_sf else 'P'
        last_col_idx = 17 if inclure_sf else 16

        # 1. En-tête du document dynamique
        ws.merge_cells(f"A1:{last_col_letter}1")
        ws["A1"] = "TABLEAU D'ENGAGEMENT CONSOLIDÉ MULTI-SOURCES"
        ws["A1"].font = font_title
        ws["A1"].alignment = align_left

        total_montant = sum(r.montant or 0.0 for r in records)
        date_exp = datetime.now().strftime('%d/%m/%Y à %H:%M')
        ws.merge_cells(f"A2:{last_col_letter}2")
        ws["A2"] = f"Date d'extraction : {date_exp}  |  Nombre de lignes : {len(records)}  |  Total consolidé : {total_montant:,.2f} DH"
        ws["A2"].font = font_meta
        ws["A2"].alignment = align_left

        # 2. En-têtes des 16 colonnes officielles (+ 17e colonne optionnelle)
        headers = [
            "N° OP",
            "Exercice d'origine",
            "Rubrique",
            "RAP (DH)",
            "Nature Dépense",
            "Intitulé Rubrique",
            "Libellé",
            "Mode d'engagement",
            "N° BC/Convention/Marché",
            "Date engagement",
            "N° Facture",
            "État",
            "Référence de paiement",
            "Date de paiement",
            "Montant (DH)",
            "Date décaissement",
        ]
        if inclure_sf:
            headers.append("Situation Financière")

        row_num = 4
        for col_idx, header_text in enumerate(headers, 1):
            cell = ws.cell(row=row_num, column=col_idx, value=header_text)
            cell.font = font_header
            cell.fill = fill_header
            cell.alignment = align_center
            cell.border = border_cell

        ws.row_dimensions[row_num].height = 24

        # Mapping Libellés
        mode_labels = {
            'avis_achat': "Avis d'achat",
            'depense_urgence': "Dépense urgente",
            'convention': "Convention",
            'marche': "Marché public",
        }
        etat_labels = {
            'paye': "Payé",
            'en_cours': "En cours",
            'impayee': "Impayée",
        }
        situation_labels = {
            'solde': "Soldé",
            'partiellement_paye': "Partiellement payé",
            'non_paye': "Non payé",
            'depassement': "Dépassement",
        }

        # 3. Lignes de données
        start_data_row = 5
        row_num = start_data_row
        for r in records:
            row_vals = [
                r.numero_op or "-",
                r.exercice_origine or "-",
                r.rubrique or "-",
                r.rap or 0.0,
                r.nature_depense_id.name or "-",
                r.intitule_rubrique or "-",
                r.libelle or "-",
                mode_labels.get(r.mode_engagement, r.mode_engagement or "-"),
                r.numero_engagement or "-",
                r.date_engagement.strftime('%d/%m/%Y') if r.date_engagement else "-",
                r.numero_facture or "-",
                etat_labels.get(r.etat, r.etat or "-"),
                r.reference_paiement or "-",
                r.date_paiement.strftime('%d/%m/%Y') if r.date_paiement else "-",
                r.montant or 0.0,
                r.date_decaissement.strftime('%d/%m/%Y') if r.date_decaissement else "-",
            ]
            if inclure_sf:
                row_vals.append(situation_labels.get(r.situation_financiere, r.situation_financiere or "-"))

            is_zebra = (row_num % 2 == 0)
            current_fill = fill_zebra if is_zebra else None

            for col_idx, val in enumerate(row_vals, 1):
                cell = ws.cell(row=row_num, column=col_idx, value=val)
                cell.font = font_data
                cell.border = border_cell
                if current_fill:
                    cell.fill = current_fill

                # Alignements et formats
                if col_idx in (1, 2, 3, 8, 9, 10, 11, 12, 13, 14, 16, 17):
                    cell.alignment = align_center
                elif col_idx in (4, 15):
                    cell.alignment = align_right
                    cell.number_format = '#,##0.00'
                else:
                    cell.alignment = align_left

            ws.row_dimensions[row_num].height = 19
            row_num += 1

        # 4. Ligne Totaux
        total_row = row_num
        for col_idx in range(1, last_col_idx + 1):
            cell = ws.cell(row=total_row, column=col_idx)
            cell.font = font_total
            cell.fill = fill_total
            cell.border = border_total

        ws.cell(row=total_row, column=1, value="TOTAL")
        ws.cell(row=total_row, column=1).alignment = align_center
        
        # Formule SUM pour RAP (colonne 4) et Montant (colonne 15)
        cell_rap = ws.cell(row=total_row, column=4)
        cell_rap.value = f"=SUM(D{start_data_row}:D{total_row - 1})"
        cell_rap.number_format = '#,##0.00'
        cell_rap.alignment = align_right

        cell_montant = ws.cell(row=total_row, column=15)
        cell_montant.value = f"=SUM(O{start_data_row}:O{total_row - 1})"
        cell_montant.number_format = '#,##0.00'
        cell_montant.alignment = align_right

        ws.row_dimensions[total_row].height = 22

        # 5. Ajustement automatique de la largeur des colonnes
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

        # Figer les volets sous les en-têtes (ligne 5)
        ws.freeze_panes = "A5"

        # Écriture dans BytesIO
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output.getvalue()
