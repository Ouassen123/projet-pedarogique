import base64
import csv
import io
import unicodedata
from datetime import date, datetime

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class FormationDUSessionImportWizard(models.TransientModel):
    _name = "formation.du.session.import.wizard"
    _description = "Import inscrits DU (Excel/CSV)"

    session_id = fields.Many2one(
        "formation.du.session",
        string="Session",
        required=True,
        ondelete="cascade",
    )

    file = fields.Binary(string="Fichier", required=True)
    filename = fields.Char(string="Nom du fichier")

    sheet_name = fields.Char(string="Feuille (optionnel)")

    create_missing_students = fields.Boolean(string="Créer les étudiants manquants", default=True)
    update_existing_students = fields.Boolean(string="Mettre à jour les étudiants existants", default=False)
    update_existing_inscriptions = fields.Boolean(string="Mettre à jour les inscriptions existantes", default=True)

    def _normalize(self, value):
        value = (value or "").strip().lower()
        value = unicodedata.normalize("NFKD", value)
        value = "".join([c for c in value if not unicodedata.combining(c)])
        value = value.replace("'", "").replace("’", "")
        value = value.replace(" ", "_")
        return value

    def _truthy(self, v):
        if v is None:
            return False
        if isinstance(v, bool):
            return v
        s = str(v).strip().lower()
        return s in {"1", "true", "vrai", "oui", "o", "x", "yes"}

    def _parse_date(self, v):
        if not v:
            return False
        if isinstance(v, date) and not isinstance(v, datetime):
            return v
        if isinstance(v, datetime):
            return v.date()
        s = str(v).strip()
        for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y"):
            try:
                return datetime.strptime(s, fmt).date()
            except Exception:
                continue
        return False

    def _read_rows_csv(self, content_bytes):
        text = content_bytes.decode("utf-8-sig", errors="replace")
        lines = [l for l in (text or "").splitlines() if l is not None]
        if not lines:
            return []

        sample = lines[0]
        delimiter = ";" if sample.count(";") >= sample.count(",") else ","

        reader = csv.reader(lines, delimiter=delimiter)
        rows = list(reader)
        if not rows:
            return []

        header_idx, headers, start_idx = self._detect_and_build_headers(rows)
        if headers is None:
            return []

        result = []
        for r in rows[start_idx:]:
            if not r or all((v is None) or (str(v).strip() == "") for v in r):
                continue
            d = {}
            for i, h in enumerate(headers):
                if not h:
                    continue
                d[h] = r[i] if i < len(r) else False
            result.append(d)
        return result

    def _read_rows_xlsx(self, content_bytes):
        try:
            from openpyxl import load_workbook
        except Exception as e:
            raise UserError(
                _(
                    "Import XLSX indisponible (librairie openpyxl manquante). "
                    "Installe openpyxl dans l'image Odoo, ou exporte le fichier en CSV. Détail: %s"
                )
                % (str(e),)
            )

        wb = load_workbook(filename=io.BytesIO(content_bytes), data_only=True)

        ws = wb[self._choose_sheet_name(wb)]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []

        header_idx, headers, start_idx = self._detect_and_build_headers(rows)
        if headers is None:
            return []

        result = []
        for r in rows[start_idx:]:
            if not r or all(v is None or str(v).strip() == "" for v in r):
                continue
            d = {}
            for i, h in enumerate(headers):
                if not h:
                    continue
                d[h] = r[i] if i < len(r) else False
            result.append(d)
        return result

    def _choose_sheet_name(self, workbook):
        self.ensure_one()
        if self.sheet_name:
            for name in workbook.sheetnames:
                if (name or "").strip() == self.sheet_name.strip():
                    return name
            raise UserError(_("Feuille '%s' introuvable dans le fichier.") % self.sheet_name)

        cycle = self.session_id.cycle
        if cycle:
            wanted = self._normalize(cycle)
            for name in workbook.sheetnames:
                if wanted in self._normalize(name or ""):
                    return name

        return workbook.active.title

    def _detect_and_build_headers(self, rows):
        """Return (header_idx, headers, start_idx).

        headers are already normalized.
        start_idx is the first data row.
        """

        def normalize_cell(v):
            if v is None:
                return ""
            s = str(v).strip()
            return self._normalize(s)

        header_idx = None
        for i, r in enumerate(rows[:300]):
            if not r:
                continue
            vals = [normalize_cell(c) for c in r if c is not None and str(c).strip()]
            if not vals:
                continue
            if "nom" in vals and ("prenom" in vals or "prenom_" in vals) and ("cin" in vals or "cne" in vals):
                header_idx = i
                break

        if header_idx is None:
            header_idx = 0

        header1 = list(rows[header_idx] or [])
        header2 = list(rows[header_idx + 1] or []) if header_idx + 1 < len(rows) else []

        header2_has_values = any(
            (c is not None) and (str(c).strip() != "") for c in header2
        )

        headers_raw = []
        max_cols = max(len(header1), len(header2))
        for col in range(max_cols):
            h1 = header1[col] if col < len(header1) else ""
            h2 = header2[col] if col < len(header2) else ""
            chosen = h2 if (h2 is not None and str(h2).strip() != "") else h1
            headers_raw.append(normalize_cell(chosen))

        headers = headers_raw
        start_idx = header_idx + (2 if header2_has_values else 1)
        return header_idx, headers, start_idx

    def _map_row(self, row):
        keymap = {
            "nom": {"nom", "name"},
            "prenom": {"prenom", "prénom", "prenom_"},
            "date_naissance": {"date_de_naissance", "date_naissance", "naissance"},
            "cin": {"cin"},
            "cne": {"cne"},
            "nationalite": {"nationalite", "nationalité"},
            "genre": {"genre", "sexe"},
            "annee_bac": {
                "annee_dobtention_du_baccalaureat",
                "annee_obtention_du_baccalaureat",
                "annee_obtention_baccalaureat",
                "annee_baccalaureat",
                "annee_obtention_bac",
                "annee_bac",
            },
            "diplome_acces": {"diplome_dacces", "diplome_acces", "diplome", "diplome_acces_"},
            "handicap": {"handicap"},
            "nouveaux": {"nouveaux", "nouveau"},
            "reinscrits": {"reinscrits", "reinscrit", "reinscrits_"},
            "inscrits": {"inscrits", "inscrit"},
        }

        normalized = {self._normalize(k): v for k, v in (row or {}).items()}

        def pick(field):
            for k in keymap[field]:
                nk = self._normalize(k)
                if nk in normalized:
                    return normalized.get(nk)
            return False

        nom = pick("nom")
        prenom = pick("prenom")
        cin = pick("cin")
        cne = pick("cne")
        nat = pick("nationalite")
        genre = pick("genre")
        annee_bac = pick("annee_bac")
        diplome_acces = pick("diplome_acces")
        handicap = pick("handicap")

        nouveaux = pick("nouveaux")
        reinscrits = pick("reinscrits")
        inscrits = pick("inscrits")

        if self._truthy(nouveaux):
            type_inscription = "nouveau"
        elif self._truthy(reinscrits):
            type_inscription = "reinscrit"
        else:
            s = str(inscrits or "").strip().lower()
            type_inscription = "reinscrit" if s in {"reinscrit", "réinscrit", "reinscription", "r"} else "nouveau"

        sexe = False
        if genre:
            g = str(genre).strip().upper()
            if g == "M":
                sexe = "masculin"
            elif g == "F":
                sexe = "feminin"

        date_naissance = self._parse_date(pick("date_naissance"))

        return {
            "nom": (str(nom).strip() if nom else ""),
            "prenom": (str(prenom).strip() if prenom else ""),
            "date_naissance": date_naissance,
            "cin": (str(cin).strip() if cin else ""),
            "cne": (str(cne).strip() if cne else ""),
            "nationalite": (str(nat).strip() if nat else "MAROCAINE"),
            "sexe": sexe,
            "annee_obtention_bac": (str(annee_bac).strip() if annee_bac else ""),
            "diplome_acces": (str(diplome_acces).strip() if diplome_acces else ""),
            "handicap": (str(handicap).strip() if handicap else ""),
            "type_inscription": type_inscription,
        }

    def action_import(self):
        self.ensure_one()
        if not self.file:
            raise UserError(_("Veuillez choisir un fichier."))

        filename = (self.filename or "").lower().strip()
        content = base64.b64decode(self.file)

        if filename.endswith(".xlsx"):
            rows = self._read_rows_xlsx(content)
        elif filename.endswith(".csv"):
            rows = self._read_rows_csv(content)
        else:
            raise UserError(_("Format non supporté. Utilise .xlsx ou .csv"))

        if not rows:
            raise UserError(_("Aucune ligne trouvée dans le fichier."))

        Candidaliste = self.env["master.candidaliste"].sudo()
        Inscription = self.env["formation.du.inscription"].sudo()

        created = 0
        updated = 0

        for idx, raw in enumerate(rows, start=1):
            data = self._map_row(raw)
            if not data["nom"] and not data["prenom"] and not data["cin"] and not data["cne"]:
                continue

            cand = False
            if data["cin"]:
                cand = Candidaliste.search([("cin", "=", data["cin"])], limit=1)
            if not cand and data["cne"]:
                cand = Candidaliste.search([("cne", "=", data["cne"])], limit=1)

            if not cand and self.create_missing_students:
                vals = {
                    "nom": data["nom"],
                    "prenom": data["prenom"],
                    "cin": data["cin"] or False,
                    "cne": data["cne"] or False,
                    "date_naissance": data["date_naissance"] or False,
                    "sexe": data["sexe"] or False,
                    "annee_obtention_bac": data["annee_obtention_bac"] or False,
                    "handicap": data["handicap"] or False,
                    "filiere_id": self.session_id.filiere_id.id,
                }
                cand = Candidaliste.create(vals)
            elif cand and self.update_existing_students:
                vals = {}
                if data["nom"] and (not cand.nom):
                    vals["nom"] = data["nom"]
                if data["prenom"] and (not cand.prenom):
                    vals["prenom"] = data["prenom"]
                if data["date_naissance"] and (not cand.date_naissance):
                    vals["date_naissance"] = data["date_naissance"]
                if data["sexe"] and (not cand.sexe):
                    vals["sexe"] = data["sexe"]
                if data["annee_obtention_bac"] and (not cand.annee_obtention_bac):
                    vals["annee_obtention_bac"] = data["annee_obtention_bac"]
                if data["handicap"] and (not cand.handicap):
                    vals["handicap"] = data["handicap"]
                if vals:
                    cand.write(vals)

            if not cand:
                raise UserError(_("Ligne %s: étudiant introuvable (CIN/CNE) et création désactivée.") % idx)

            insc = Inscription.search(
                [("session_id", "=", self.session_id.id), ("etudiant_id", "=", cand.id)],
                limit=1,
            )

            insc_vals = {
                "session_id": self.session_id.id,
                "etudiant_id": cand.id,
                "nationalite": data["nationalite"] or "MAROCAINE",
                "diplome_acces": data["diplome_acces"] or False,
                "type_inscription": data["type_inscription"],
            }

            if insc:
                if self.update_existing_inscriptions:
                    insc.write(insc_vals)
                    updated += 1
            else:
                Inscription.create(insc_vals)
                created += 1

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Import terminé"),
                "message": _("Créés: %s, Mis à jour: %s") % (created, updated),
                "sticky": False,
                "type": "success",
            },
        }
