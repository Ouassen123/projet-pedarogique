import base64
from io import BytesIO

from odoo import models, fields
from odoo.exceptions import UserError


class ImportSuiviBcWizard(models.TransientModel):
    _name = 'import.suivi.bc.wizard'
    _description = "Importer Suivi BC Excel"

    file = fields.Binary(string="Fichier Excel", required=True)
    filename = fields.Char(string="Nom du fichier")

    def action_import_suivi_bc(self):
        self.ensure_one()

        if not self.file:
            raise UserError("Veuillez choisir un fichier Excel.")

        try:
            import openpyxl
        except ImportError:
            raise UserError("La bibliothèque openpyxl n'est pas installée dans Odoo.")

        file_data = base64.b64decode(self.file)
        workbook = openpyxl.load_workbook(BytesIO(file_data), data_only=True)

        if "avis d'achat" not in workbook.sheetnames:
            raise UserError("Le fichier Excel doit contenir une feuille nommée : avis d'achat")

        sheet = workbook["avis d'achat"]

        
        

        def clean(value):
            if value is None:
                return False
            value = str(value).strip()
            return value if value else False

        def normalize_num(value):
            value = clean(value)
            if not value:
                return False
            return ''.join(str(value).split()).upper()

        def map_budget(value):
            value = clean(value)
            if not value:
                return False
            value = str(value).replace(" ", "").strip()
            if value == "49011":
                return "MDD"
            if value == "7020288":
                return "PERS"
            return False


        def map_type_compte(value):
            value = clean(value)
            if not value:
                return False

            value = str(value).replace(" ", "").strip()

            if value == "49011":
                return "exploitation"

            if value == "7020288":
                return "fond_propre"

            return False

        def map_categorie(value):
            value = clean(value)
            if not value:
                return False
            v = value.lower().strip()
            if "fourniture" in v:
                return "fournitures"
            if "service" in v:
                return "services"
            if "travaux" in v:
                return "travaux"
            return False

        def map_etat(value):
            value = clean(value)
            if not value:
                return False
            v = value.lower().strip()
            if "bc attribué" in v or "bc attribue" in v:
                return "bc_attribue"
            if "infructueux" in v:
                return "infructueux"
            if "annuler avant ouverture" in v:
                return "annuler_avant_ouverture"
            if "annuler après ouverture" in v or "annuler apres ouverture" in v:
                return "annuler_apres_ouverture"
            if "annuler après attribution" in v or "annuler apres attribution" in v:
                return "annuler_apres_attribution_bc"
            return False

        def get_nature(name, categorie):
            name = clean(name)
            if not name:
                return False

            domain = [('name', '=', name)]
            if categorie:
                domain.append(('categorie', '=', categorie))

            nature = self.env['nature.depense'].search(domain, limit=1)

            if not nature:
                vals = {'name': name}
                if categorie:
                    vals['categorie'] = categorie
                else:
                    vals['categorie'] = 'services'
                nature = self.env['nature.depense'].create(vals)

            return nature.id
        
        def get_partner(name):
            name = clean(name)
            if not name:
                return False

            partner = self.env['res.partner'].search([('name', '=', name)], limit=1)

            if not partner:
                partner = self.env['res.partner'].create({
                    'name': name,
                    'supplier_rank': 1,
                })

            return partner.id
        
        def to_float(value):
            if value is None:
                return 0.0
            value = str(value).replace(" ", "").replace(",", ".").strip()
            try:
                return float(value)
            except Exception:
                return 0.0

        created = 0
        updated = 0
        skipped = 0

        for row in sheet.iter_rows(min_row=12, values_only=True):
            numero = normalize_num(row[0])

            if not numero or numero in ['#REF!', '#N/A', '#VALUE!', '#DIV/0!']:
                skipped += 1
                continue

            budget = map_budget(row[5])
            categorie = map_categorie(row[6])
            nature_id = get_nature(row[7], categorie)

            vals = {
                'numero_avis': numero,
                'date_avis': False,
                'objet': clean(row[2]),
                'etat_avis': map_etat(row[3]),
                'motif_annulation': clean(row[4]),
                'budget_abreviation': budget,
                'type_compte': map_type_compte(row[5]),
                'categorie_depense': categorie,
                'nature_depense_id': nature_id,
                'chapitre': clean(row[8]),
                'article_code': clean(row[9]),
                'paragraphe_code': clean(row[10]),
                'rubrique_code': clean(row[11]),
                'intitule_rubrique': clean(row[12]),
                'date_ouverture': False,
                'fournisseur_id': get_partner(row[37]),
                'montant': to_float(row[38]),
                'bc_numero': clean(row[39]),
                'date_bc': row[40] if row[40] else False,
            }

            vals = {k: v for k, v in vals.items() if v not in [False, None, ""]}

            avis = self.env['avis.achat'].search([('numero_avis', '=', numero)], limit=1)

            if avis:
                avis.write(vals)
                updated += 1
            else:
                self.env['avis.achat'].create(vals)
                created += 1

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Import terminé',
                'message': f'Créés : {created} | Mis à jour : {updated} | Ignorés : {skipped}',
                'type': 'success',
                'sticky': True,
            }
        }