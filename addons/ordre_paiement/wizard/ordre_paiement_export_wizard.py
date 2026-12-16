# -*- coding: utf-8 -*-

import io
import csv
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


class OrdrePaiementExportWizard(models.TransientModel):
    _name = 'ordre.paiement.export.wizard'
    _description = "Assistant d'Exportation des Ordres de Paiement"

    def _get_year_selection(self):
        return [(str(year), str(year)) for year in range(2024, 2091)]

    export_type = fields.Selection([
        ('excel', 'Fichier Excel (.xlsx)'),
        ('csv', 'Fichier CSV (.csv)'),
        ('pdf', 'Rapport imprimable (PDF)'),
    ], string="Format d'export", default='excel', required=True)

    exercice_budgetaire = fields.Selection(
        selection=_get_year_selection,
        string="Exercice budgétaire"
    )

    exercice_origine = fields.Selection(
        selection=_get_year_selection,
        string="Exercice d'origine"
    )

    date_debut = fields.Date(string="Date début")
    date_fin = fields.Date(string="Date fin")

    state_filter = fields.Selection([
        ('all', 'Tous les états'),
        ('draft', 'Brouillon'),
        ('submitted', 'Soumis'),
        ('approved_1', 'Validé Sous-ordonnateur'),
        ('approved_2', 'Validé Fondé de Pouvoir'),
        ('paid', 'Payé'),
        ('cancel', 'Annulé'),
    ], string="État", default='all', required=True)

    type_compte = fields.Selection([
        ('all', 'Tous les comptes'),
        ('exploitation', "Compte d'exploitation"),
        ('fond_propre', "Fond propre"),
    ], string="Type de compte", default='all', required=True)

    categorie_depense = fields.Selection([
        ('all', 'Toutes les catégories'),
        ('fournitures', 'Fournitures'),
        ('services', 'Services'),
        ('travaux', 'Travaux'),
        ('services_conventions', 'Services conventions'),
    ], string="Catégorie de dépense", default='all', required=True)

    beneficiaire_id = fields.Many2one(
        'res.partner',
        string="Bénéficiaire"
    )

    file_data = fields.Binary(string="Fichier", readonly=True)
    file_name = fields.Char(string="Nom du fichier", readonly=True)
    state = fields.Selection([
        ('choose', 'Critères'),
        ('get', 'Téléchargement')
    ], default='choose')

    def _get_records_to_export(self):
        """Récupère les enregistrements selon active_ids ou les filtres du wizard."""
        op_obj = self.env['ordre.paiement']
        
        # Si invoqué depuis des enregistrements sélectionnés dans la liste
        active_ids = self.env.context.get('active_ids')
        if active_ids and self.env.context.get('active_model') == 'ordre.paiement':
            return op_obj.browse(active_ids)
        
        domain = []
        if self.exercice_budgetaire:
            domain.append(('exercice_budgetaire', '=', self.exercice_budgetaire))
        if self.exercice_origine:
            domain.append(('exercice_origine', '=', self.exercice_origine))
        if self.date_debut:
            domain.append(('date_op', '>=', self.date_debut))
        if self.date_fin:
            domain.append(('date_op', '<=', self.date_fin))
        if self.state_filter and self.state_filter != 'all':
            domain.append(('state', '=', self.state_filter))
        if self.type_compte and self.type_compte != 'all':
            domain.append(('type_compte', '=', self.type_compte))
        if self.categorie_depense and self.categorie_depense != 'all':
            domain.append(('categorie_depense', '=', self.categorie_depense))
        if self.beneficiaire_id:
            domain.append(('beneficiaire_id', '=', self.beneficiaire_id.id))
            
        return op_obj.search(domain, order='date_op asc, numero_op asc, id asc')

    def action_generate_export(self):
        self.ensure_one()
        records = self._get_records_to_export()
        
        if not records:
            raise UserError("Aucun ordre de paiement ne correspond aux critères sélectionnés.")

        if self.export_type == 'pdf':
            report_action = self.env.ref('ordre_paiement.action_report_ordre_paiement_etat')
            filtres = []
            if self.exercice_budgetaire:
                filtres.append(f"Ex. Budgétaire: {self.exercice_budgetaire}")
            if self.exercice_origine:
                filtres.append(f"Ex. Origine: {self.exercice_origine}")
            if self.date_debut or self.date_fin:
                d_deb = self.date_debut.strftime('%d/%m/%Y') if self.date_debut else "Début"
                d_fin = self.date_fin.strftime('%d/%m/%Y') if self.date_fin else "Fin"
                filtres.append(f"Période: {d_deb} au {d_fin}")
            if self.state_filter and self.state_filter != 'all':
                filtres.append(f"État: {dict(self._fields['state_filter'].selection).get(self.state_filter)}")
            if self.type_compte and self.type_compte != 'all':
                filtres.append(f"Compte: {dict(self._fields['type_compte'].selection).get(self.type_compte)}")
            if self.categorie_depense and self.categorie_depense != 'all':
                filtres.append(f"Catégorie: {dict(self._fields['categorie_depense'].selection).get(self.categorie_depense)}")
            if self.beneficiaire_id:
                filtres.append(f"Bénéficiaire: {self.beneficiaire_id.name}")

            filtres_str = " | ".join(filtres) if filtres else "Tous les critères (Aucun filtre)"

            return report_action.with_context(
                filtres_label=filtres_str,
                date_edition=datetime.now().strftime('%d/%m/%Y %H:%M')
            ).report_action(records)

        now_str = datetime.now().strftime('%Y%m%d_%H%M%S')

        if self.export_type == 'csv':
            file_content = self._generate_csv_binary(records)
            file_name = f"Ordres_Paiement_{now_str}.csv"
        else:
            if not openpyxl:
                raise UserError("La bibliothèque openpyxl est requise pour l'export Excel.")
            file_content = self._generate_excel_binary(records)
            file_name = f"Ordres_Paiement_{now_str}.xlsx"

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

    def _generate_csv_binary(self, records):
        """Génère le contenu binaire CSV encodé en UTF-8 BOM avec séparateur ';'."""
        output = io.StringIO()
        writer = csv.writer(output, delimiter=';', quotechar='"', quoting=csv.QUOTE_MINIMAL)

        headers = [
            "N° OP",
            "Date OP",
            "Exercice Budgétaire",
            "Exercice d'Origine",
            "Type de Compte",
            "Compte Bancaire",
            "Bénéficiaire",
            "Budget / Imputation",
            "Rubrique Budgétaire",
            "Catégorie de Dépense",
            "Nature de Dépense",
            "Montant Chiffré Brut",
            "Retenue Source (75%)",
            "Montant Net à Payer",
            "État",
            "Date de Paiement"
        ]
        writer.writerow(headers)

        type_compte_labels = {
            'exploitation': "Compte d'exploitation",
            'fond_propre': "Fond propre",
        }
        categorie_labels = {
            'fournitures': "Fournitures",
            'services': "Services",
            'travaux': "Travaux",
            'services_conventions': "Services conventions",
        }
        state_labels = {
            'draft': 'Brouillon',
            'submitted': 'Soumis',
            'approved_1': 'Validé Sous-ordonnateur',
            'approved_2': 'Validé Fondé de Pouvoir',
            'paid': 'Payé',
            'cancel': 'Annulé',
        }

        for rec in records:
            date_op_str = rec.date_op.strftime('%d/%m/%Y') if rec.date_op else ''
            date_paiement_str = rec.date_paiement.strftime('%d/%m/%Y') if rec.date_paiement else ''
            type_cpt_str = type_compte_labels.get(rec.type_compte, rec.type_compte or '')
            cat_str = categorie_labels.get(rec.categorie_depense, rec.categorie_depense or '')
            state_str = state_labels.get(rec.state, rec.state or '')
            rubrique_str = rec.budget_rubrique_id.intitule_rubrique or rec.intitule_rubrique or ''
            nature_str = rec.nature_depense_id.name or ''

            row = [
                rec.numero_op or '',
                date_op_str,
                rec.exercice_budgetaire or '',
                rec.exercice_origine or '',
                type_cpt_str,
                rec.compte_bancaire or '',
                rec.beneficiaire_id.name or '',
                rec.budget_abreviation or '',
                rubrique_str,
                cat_str,
                nature_str,
                f"{float(rec.montant_chiffre or 0.0):.2f}",
                f"{float(rec.ras_75 or 0.0):.2f}",
                f"{float(rec.montant_a_payer or 0.0):.2f}",
                state_str,
                date_paiement_str
            ]
            writer.writerow(row)

        csv_str = output.getvalue()
        output.close()
        return csv_str.encode('utf-8-sig')

    def _generate_excel_binary(self, records):
        """Génère le classeur Excel .xlsx avec styles, en-têtes et totaux par formule."""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Ordres de Paiement"

        # Styles
        title_font = Font(name='Calibri', size=11, bold=True, color='1F497D')
        main_title_font = Font(name='Calibri', size=14, bold=True, color='1F497D')
        meta_font = Font(name='Calibri', size=9, italic=True, color='595959')
        header_font = Font(name='Calibri', size=10, bold=True, color='FFFFFF')
        data_font = Font(name='Calibri', size=10)
        total_font = Font(name='Calibri', size=10, bold=True)

        header_fill = PatternFill(start_color='1F497D', end_color='1F497D', fill_type='solid')
        total_fill = PatternFill(start_color='DCE6F1', end_color='DCE6F1', fill_type='solid')

        thin_side = Side(border_style='thin', color='BFBFBF')
        double_side = Side(border_style='double', color='000000')
        border_all = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        border_total = Border(left=thin_side, right=thin_side, top=thin_side, bottom=double_side)

        align_left = Alignment(horizontal='left', vertical='center')
        align_center = Alignment(horizontal='center', vertical='center')
        align_right = Alignment(horizontal='right', vertical='center')
        align_header = Alignment(horizontal='center', vertical='center', wrap_text=True)

        # En-tête institutionnel
        ws['A1'] = "ROYAUME DU MAROC"
        ws['A1'].font = title_font
        ws['A2'] = "UNIVERSITÉ ABDELMALEK ESSAÂDI"
        ws['A2'].font = title_font
        ws['A3'] = "FACULTÉ DES SCIENCES JURIDIQUES, ÉCONOMIQUES ET SOCIALES DE TANGER"
        ws['A3'].font = title_font

        ws['A5'] = "LISTE DES ORDRES DE PAIEMENT"
        ws['A5'].font = main_title_font

        # Métadonnées
        export_date = datetime.now().strftime('%d/%m/%Y %H:%M')
        user_name = self.env.user.name
        ws['A6'] = f"Exporté le : {export_date} | Utilisateur : {user_name} | Total enregistrements : {len(records)}"
        ws['A6'].font = meta_font

        # Filtres appliqués
        filtres = []
        if self.exercice_budgetaire:
            filtres.append(f"Ex. Budgétaire: {self.exercice_budgetaire}")
        if self.exercice_origine:
            filtres.append(f"Ex. Origine: {self.exercice_origine}")
        if self.date_debut or self.date_fin:
            filtres.append(f"Période: {self.date_debut or 'Début'} au {self.date_fin or 'Fin'}")
        if self.state_filter and self.state_filter != 'all':
            filtres.append(f"État: {dict(self._fields['state_filter'].selection).get(self.state_filter)}")
        if self.type_compte and self.type_compte != 'all':
            filtres.append(f"Compte: {dict(self._fields['type_compte'].selection).get(self.type_compte)}")
        if self.categorie_depense and self.categorie_depense != 'all':
            filtres.append(f"Catégorie: {dict(self._fields['categorie_depense'].selection).get(self.categorie_depense)}")
        if self.beneficiaire_id:
            filtres.append(f"Bénéficiaire: {self.beneficiaire_id.name}")

        ws['A7'] = f"Filtres : {', '.join(filtres) if filtres else 'Aucun (Tous)'}"
        ws['A7'].font = meta_font

        headers = [
            "N° OP",
            "Date OP",
            "Exercice Budgétaire",
            "Exercice d'Origine",
            "Type de Compte",
            "Compte Bancaire",
            "Bénéficiaire",
            "Budget / Imputation",
            "Rubrique Budgétaire",
            "Catégorie de Dépense",
            "Nature de Dépense",
            "Montant Chiffré Brut",
            "Retenue Source (75%)",
            "Montant Net à Payer",
            "État",
            "Date de Paiement"
        ]

        header_row = 9
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=header_row, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = align_header
            cell.border = border_all
        ws.row_dimensions[header_row].height = 28

        type_compte_labels = {
            'exploitation': "Compte d'exploitation",
            'fond_propre': "Fond propre",
        }
        categorie_labels = {
            'fournitures': "Fournitures",
            'services': "Services",
            'travaux': "Travaux",
            'services_conventions': "Services conventions",
        }
        state_labels = {
            'draft': 'Brouillon',
            'submitted': 'Soumis',
            'approved_1': 'Validé Sous-ordonnateur',
            'approved_2': 'Validé Fondé de Pouvoir',
            'paid': 'Payé',
            'cancel': 'Annulé',
        }

        current_row = 10
        for rec in records:
            date_op_str = rec.date_op.strftime('%d/%m/%Y') if rec.date_op else ''
            date_paiement_str = rec.date_paiement.strftime('%d/%m/%Y') if rec.date_paiement else ''
            type_cpt_str = type_compte_labels.get(rec.type_compte, rec.type_compte or '')
            cat_str = categorie_labels.get(rec.categorie_depense, rec.categorie_depense or '')
            state_str = state_labels.get(rec.state, rec.state or '')
            rubrique_str = rec.budget_rubrique_id.intitule_rubrique or rec.intitule_rubrique or ''
            nature_str = rec.nature_depense_id.name or ''

            values = [
                (rec.numero_op or '', align_center, '@'),
                (date_op_str, align_center, 'DD/MM/YYYY'),
                (rec.exercice_budgetaire or '', align_center, '@'),
                (rec.exercice_origine or '', align_center, '@'),
                (type_cpt_str, align_left, '@'),
                (rec.compte_bancaire or '', align_left, '@'),
                (rec.beneficiaire_id.name or '', align_left, '@'),
                (rec.budget_abreviation or '', align_center, '@'),
                (rubrique_str, align_left, '@'),
                (cat_str, align_left, '@'),
                (nature_str, align_left, '@'),
                (float(rec.montant_chiffre or 0.0), align_right, '#,##0.00 "DH"'),
                (float(rec.ras_75 or 0.0), align_right, '#,##0.00 "DH"'),
                (float(rec.montant_a_payer or 0.0), align_right, '#,##0.00 "DH"'),
                (state_str, align_center, '@'),
                (date_paiement_str, align_center, 'DD/MM/YYYY')
            ]

            for col_idx, (val, alignment, num_format) in enumerate(values, 1):
                cell = ws.cell(row=current_row, column=col_idx, value=val)
                cell.font = data_font
                cell.alignment = alignment
                cell.border = border_all
                if num_format:
                    cell.number_format = num_format

            ws.row_dimensions[current_row].height = 20
            current_row += 1

        # Ligne de Totalisation
        total_row = current_row
        start_data_row = 10
        end_data_row = current_row - 1

        for col_idx in range(1, 12):
            cell = ws.cell(row=total_row, column=col_idx)
            cell.fill = total_fill
            cell.border = border_total
        
        cell_label = ws.cell(row=total_row, column=1, value="TOTAL GÉNÉRAL")
        cell_label.font = total_font
        cell_label.alignment = align_left

        # Colonne 12: Montant Chiffré Brut
        col12_letter = get_column_letter(12)
        cell_tot_12 = ws.cell(row=total_row, column=12, value=f"=SUM({col12_letter}{start_data_row}:{col12_letter}{end_data_row})")
        cell_tot_12.font = total_font
        cell_tot_12.fill = total_fill
        cell_tot_12.border = border_total
        cell_tot_12.alignment = align_right
        cell_tot_12.number_format = '#,##0.00 "DH"'

        # Colonne 13: Retenue Source (75%)
        col13_letter = get_column_letter(13)
        cell_tot_13 = ws.cell(row=total_row, column=13, value=f"=SUM({col13_letter}{start_data_row}:{col13_letter}{end_data_row})")
        cell_tot_13.font = total_font
        cell_tot_13.fill = total_fill
        cell_tot_13.border = border_total
        cell_tot_13.alignment = align_right
        cell_tot_13.number_format = '#,##0.00 "DH"'

        # Colonne 14: Montant Net à Payer
        col14_letter = get_column_letter(14)
        cell_tot_14 = ws.cell(row=total_row, column=14, value=f"=SUM({col14_letter}{start_data_row}:{col14_letter}{end_data_row})")
        cell_tot_14.font = total_font
        cell_tot_14.fill = total_fill
        cell_tot_14.border = border_total
        cell_tot_14.alignment = align_right
        cell_tot_14.number_format = '#,##0.00 "DH"'

        # Colonnes 15 et 16
        for col_idx in [15, 16]:
            cell = ws.cell(row=total_row, column=col_idx)
            cell.fill = total_fill
            cell.border = border_total

        ws.row_dimensions[total_row].height = 22

        # Auto-ajustement des largeurs de colonnes
        for col in ws.columns:
            col_letter = get_column_letter(col[0].column)
            max_len = 0
            for cell in col:
                if cell.row < header_row:
                    continue
                val = str(cell.value or '')
                if val.startswith('='):
                    val = "123,456.78 DH"
                max_len = max(max_len, len(val))
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

        output = io.BytesIO()
        wb.save(output)
        excel_data = output.getvalue()
        output.close()
        return excel_data
