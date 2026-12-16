from odoo import models, fields
import base64
from io import BytesIO
from openpyxl import load_workbook


class BudgetImportWizard(models.TransientModel):
    _name = 'budget.import.wizard'
    _description = 'Import Budget Excel Wizard'

    annee_budgetaire = fields.Char(string="Année budgétaire", required=True)
    fichier_excel = fields.Binary(string="Fichier Excel", required=True)
    nom_fichier = fields.Char(string="Nom du fichier")

    def action_import_budget(self):
        fichier = base64.b64decode(self.fichier_excel)

        workbook = load_workbook(
            filename=BytesIO(fichier),
            data_only=True,
            read_only=True
        )

        BudgetRubrique = self.env['budget.rubrique']

        created = 0
        updated = 0
        skipped = 0

        for sheet in workbook.worksheets:

            if sheet.title == 'EXPLOITATION_MDD':
                chapitre_value = '5.2.1.2.0.11.002'
                budget_abreviation = 'MDD'
                idx_code_cgnc = 1
                idx_article = 2
                idx_paragraphe = 3
                idx_ligne = 4
                idx_rubrique = 5

            elif sheet.title == 'Personnel':
                chapitre_value = '5.2.1.1.0.11.002'
                budget_abreviation = 'PERS'
                idx_code_cgnc = 0
                idx_article = 1
                idx_paragraphe = 2
                idx_ligne = 3
                idx_rubrique = 4

            else:
                continue

            article_titles = {}
            paragraphe_titles = {}

            # PASSAGE 1 : récupérer les titres Article / Paragraphe
            rows = list(sheet.iter_rows(min_row=2, max_col=6, values_only=True))

            for row in rows:
                article = row[idx_article]
                paragraphe = row[idx_paragraphe]
                ligne = row[idx_ligne]
                rubrique = row[idx_rubrique]

                if not article or not rubrique:
                    continue

                article_code = str(article).strip()
                paragraphe_code = str(paragraphe).strip() if paragraphe else ''
                rubrique_code = str(ligne).strip() if ligne else ''
                rubrique_text = str(rubrique).strip()

                rubrique_lower = rubrique_text.lower()

                if 'total paragraphe' in rubrique_lower or 'total article' in rubrique_lower:
                    continue

                # Ligne article principal
                if not paragraphe_code and not rubrique_code:
                    article_titles[article_code] = rubrique_text
                    continue

                # Ligne paragraphe
                if paragraphe_code and not rubrique_code:
                    paragraphe_titles[(article_code, paragraphe_code)] = rubrique_text
                    continue

            # PASSAGE 2 : créer les vraies rubriques
            for row in rows:
                code_cgnc = row[idx_code_cgnc]
                article = row[idx_article]
                paragraphe = row[idx_paragraphe]
                ligne = row[idx_ligne]
                rubrique = row[idx_rubrique]

                if not article or not rubrique:
                    skipped += 1
                    continue

                article_code = str(article).strip()
                paragraphe_code = str(paragraphe).strip() if paragraphe else ''
                rubrique_code = str(ligne).strip() if ligne else ''
                rubrique_text = str(rubrique).strip()

                rubrique_lower = rubrique_text.lower()

                if 'total paragraphe' in rubrique_lower or 'total article' in rubrique_lower:
                    skipped += 1
                    continue

                # Ne pas créer les lignes Article / Paragraphe
                if not paragraphe_code or not rubrique_code:
                    skipped += 1
                    continue

                values = {
                    'annee_budgetaire': self.annee_budgetaire,
                    'article_code': article_code,
                    'paragraphe_code': paragraphe_code,
                    'rubrique_code': rubrique_code,
                    'chapitre_numero': chapitre_value,
                    'budget_abreviation': budget_abreviation,
                    'article_intitule': article_titles.get(article_code, ''),
                    'paragraphe_intitule': paragraphe_titles.get((article_code, paragraphe_code), ''),
                    'intitule_rubrique': rubrique_text,
                    'code_cgnc': str(code_cgnc).strip() if code_cgnc else '',
                    'active': True,
                }

                existing = BudgetRubrique.search([
                    ('annee_budgetaire', '=', self.annee_budgetaire),
                    ('budget_abreviation', '=', budget_abreviation),
                    ('article_code', '=', article_code),
                    ('paragraphe_code', '=', paragraphe_code),
                    ('rubrique_code', '=', rubrique_code),
                ], limit=1)

                if existing:
                    existing.write(values)
                    updated += 1
                else:
                    BudgetRubrique.create(values)
                    created += 1

        workbook.close()

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Import Budget Excel',
                'message': f'Import terminé : {created} créées, {updated} mises à jour, {skipped} ignorées.',
                'type': 'success',
                'sticky': True,
            }
        }