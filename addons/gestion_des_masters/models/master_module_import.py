from odoo import api, fields, models, exceptions

import base64
import csv
from io import StringIO


class MasterModuleImport(models.TransientModel):
    _name = "master.module.import"
    _description = "Import Modules depuis CSV"

    fichier = fields.Binary(string="Fichier CSV", required=True)
    nom_fichier = fields.Char(string="Nom du fichier")

    filiere_id = fields.Many2one(
        "master.filiere",
        string="Filière",
    )

    format_fichier = fields.Selection(
        [
            ("csv", "CSV (séparateur ; )"),
            ("csv_comma", "CSV (séparateur , )"),
        ],
        string="Format",
        default="csv",
        required=True,
    )

    update_existing = fields.Boolean(string="Mettre à jour si existe déjà", default=True)

    def action_importer(self):
        self.ensure_one()

        if not self.fichier:
            raise exceptions.UserError("Veuillez sélectionner un fichier CSV")

        try:
            file_data = base64.b64decode(self.fichier)
            try:
                content = file_data.decode("utf-8")
            except Exception:
                content = file_data.decode("latin-1")
        except Exception as e:
            raise exceptions.UserError(f"Erreur de lecture du fichier: {str(e)}")

        delimiter = ";" if self.format_fichier == "csv" else ","

        try:
            csv_file = StringIO(content)
            reader = csv.reader(csv_file, delimiter=delimiter)
            rows = list(reader)
        except Exception as e:
            raise exceptions.UserError(f"Erreur de parsing CSV: {str(e)}")

        if len(rows) < 2:
            raise exceptions.UserError(
                "Le fichier CSV doit contenir au moins une ligne d'en-tête et une ligne de données"
            )

        headers = [str(h).strip() if h else "" for h in rows[0]]
        col_mapping = self._get_column_mapping(headers)

        modules_crees = 0
        modules_maj = 0
        modules_ignores = 0

        for row in rows[1:]:
            values = self._extract_row_values(row, col_mapping)

            if not values.get("code_module") and not values.get("nom_module"):
                modules_ignores += 1
                continue

            if self.filiere_id:
                values["filiere_id"] = self.filiere_id.id

            if not values.get("filiere_id"):
                raise exceptions.UserError(
                    "Filière obligatoire: sélectionne une Filière dans l'assistant d'import."
                )

            domain = [("filiere_id", "=", values["filiere_id"])]
            if values.get("code_module"):
                domain.append(("code_module", "=", values["code_module"]))
                existing = self.env["master.module"].search(domain, limit=1)
            else:
                domain.append(("nom_module", "=", values.get("nom_module")))
                existing = self.env["master.module"].search(domain, limit=1)

            if existing:
                if self.update_existing:
                    existing.write(values)
                    modules_maj += 1
                else:
                    modules_ignores += 1
            else:
                self.env["master.module"].create(values)
                modules_crees += 1

        message = (
            f"Import terminé:\n"
            f"- {modules_crees} modules créés\n"
            f"- {modules_maj} modules mis à jour\n"
            f"- {modules_ignores} lignes ignorées"
        )

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Import Modules",
                "message": message,
                "sticky": True,
                "type": "success" if (modules_crees + modules_maj) > 0 else "warning",
            },
        }

    def _get_column_mapping(self, headers):
        mapping = {}

        for idx, header in enumerate(headers):
            h = (header or "").lower().strip()
            h = (
                h.replace("é", "e")
                .replace("è", "e")
                .replace("ê", "e")
                .replace("à", "a")
                .replace("â", "a")
                .replace("ç", "c")
                .replace("ô", "o")
                .replace("ù", "u")
                .replace("û", "u")
                .replace("î", "i")
                .replace("ï", "i")
            )
            h = " ".join(h.split())

            if "code" in h and "module" in h:
                mapping["code_module"] = idx
            elif h in {"nom module", "nom_module"} or ("nom" in h and "module" in h):
                mapping["nom_module"] = idx
            elif "nom" in h and "ar" in h:
                mapping["nom_module_ar"] = idx
            elif "credit" in h:
                mapping["credits"] = idx
            elif "vh" in h and "global" in h:
                mapping["vh_global"] = idx
            elif "vh" in h and "cours" in h:
                mapping["vh_cours"] = idx
            elif "vh" in h and "td" in h:
                mapping["vh_td"] = idx
            elif "vh" in h and "tp" in h:
                mapping["vh_tp"] = idx
            elif "vh" in h and ("evaluation" in h or "eval" in h):
                mapping["vh_evaluation"] = idx

        return mapping

    def _extract_row_values(self, row, col_mapping):
        values = {}

        for field, col_idx in col_mapping.items():
            if col_idx >= len(row):
                continue
            raw = row[col_idx]
            raw = raw.strip() if raw else ""
            if raw == "":
                continue

            if field in {
                "credits",
                "vh_global",
                "vh_cours",
                "vh_td",
                "vh_tp",
                "vh_evaluation",
            }:
                try:
                    raw = raw.replace(",", ".")
                    values[field] = int(float(raw))
                except Exception:
                    continue
            else:
                values[field] = raw

        return values
