# -*- coding: utf-8 -*-
import base64
import csv
import io
import logging
import re
import unicodedata
from io import StringIO

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

_REFUS_LABELS = {
    "dossier": "Dossier incomplet",
    "ecrit": "Concours écrit",
    "oral": "Concours oral",
    "admin": "Décision administrative",
}

REJET_MOTIFS = [
    ("deja_diplome", "Déjà diplômé (Master)"),
    ("note_non_conforme", "Note non conforme avec l'original"),
    ("specialite_non_acceptable", "Spécialité non acceptable"),
    ("manque_document", "Manque de document"),
    ("dossier_vide", "Dossier vide"),
    ("manque_licence", "Manque de licence"),
    ("manque_releve", "Manque de relevé de notes"),
    ("autre", "Autre motif"),
]


class MasterListe(models.Model):
    _name = "master.liste"
    _description = "Master liste - listes d'admission par filière"
    _order = "id desc"
    _rec_name = "name"
    _inherit = ["mail.thread"]

    name = fields.Char(string="Libellé", compute="_compute_name", store=True)
    filiere_id = fields.Many2one("master.filiere", string="Master", tracking=True)
    annee_universitaire = fields.Char(
        string="Année universitaire",
        default=lambda self: self._default_annee_universitaire(),
        help="Format AAAA/AAAA (ex. 2026/2027). Remplie automatiquement, modifiable.",
    )

    fichier = fields.Binary(string="Liste initiale (fichier)")
    nom_fichier = fields.Char(string="Nom du fichier")
    format_fichier = fields.Selection(
        [
            ("csv", "CSV (séparateur ;)"),
            ("csv_comma", "CSV (séparateur ,)"),
            ("xlsx", "Excel (.xlsx)"),
        ],
        string="Format du fichier",
        default="csv",
    )

    nb_admis = fields.Integer(string="Nombre d'admis", required=True, default=1)
    nb_attente = fields.Integer(string="Nombre liste d'attente", required=True, default=0)

    state = fields.Selection(
        [
            ("brouillon", "1. Choisir le master"),
            ("importee", "2. Liste initiale importée"),
            ("generee", "3. Listes générées"),
        ],
        string="État",
        default="brouillon",
        tracking=True,
    )

    line_ids = fields.One2many("master.liste.line", "liste_id", string="Candidats")

    admis_line_ids = fields.One2many(
        "master.liste.line", compute="_compute_split_lines", string="Liste des admis"
    )
    admis_alpha_ids = fields.One2many(
        "master.liste.line", compute="_compute_split_lines", string="Admis (alphabétique)"
    )
    admis_merite_ids = fields.One2many(
        "master.liste.line", compute="_compute_split_lines", string="Admis (mérite)"
    )
    attente_line_ids = fields.One2many(
        "master.liste.line", compute="_compute_split_lines", string="Liste d'attente"
    )
    exclu_line_ids = fields.One2many(
        "master.liste.line", compute="_compute_split_lines", string="Candidats non retenus"
    )
    rejete_line_ids = fields.One2many(
        "master.liste.line", compute="_compute_split_lines", string="Candidats rejetés"
    )

    nb_importes = fields.Integer(string="Candidats importés", compute="_compute_counts")
    nb_rejetes = fields.Integer(string="Rejetés détectés", compute="_compute_counts")
    nb_exclus = fields.Integer(string="Nombre d'exclus", compute="_compute_counts")
    nb_admis_reel = fields.Integer(string="Admis (réel)", compute="_compute_counts")
    nb_attente_reel = fields.Integer(string="Attente (réel)", compute="_compute_counts")

    @api.depends("filiere_id")
    def _compute_name(self):
        for record in self:
            filiere = record.filiere_id.nom_filiere_fr if record.filiere_id else ""
            record.name = f"Master Liste - {filiere}".strip(" -") or "Master Liste"

    @api.depends("line_ids.categorie", "line_ids.rejete")
    def _compute_counts(self):
        for record in self:
            record.nb_importes = len(record.line_ids)
            record.nb_rejetes = len(record.line_ids.filtered("rejete"))
            record.nb_exclus = len(record.line_ids.filtered(lambda l: l.categorie == "exclu"))
            record.nb_admis_reel = len(record.line_ids.filtered(lambda l: l.categorie == "admis"))
            record.nb_attente_reel = len(record.line_ids.filtered(lambda l: l.categorie == "attente"))

    @api.model
    def _default_annee_universitaire(self):
        """Année universitaire courante au format AAAA/AAAA.
        Septembre-décembre -> année N/N+1, sinon N-1/N."""
        today = fields.Date.today()
        year = today.year if today.month >= 9 else today.year - 1
        return f"{year}/{year + 1}"

    @api.depends("line_ids.categorie", "line_ids.rejete", "line_ids.rang_merite",
                 "line_ids.nom", "line_ids.prenom")
    def _compute_split_lines(self):
        alpha_key = lambda l: ((l.nom or "").lower(), (l.prenom or "").lower(), l.rang_merite)
        merit_key = lambda l: (l.rang_merite, (l.nom or "").lower(), (l.prenom or "").lower())
        for record in self:
            admis = record.line_ids.filtered(lambda l: l.categorie == "admis")
            attente = record.line_ids.filtered(lambda l: l.categorie == "attente")
            exclus = record.line_ids.filtered(lambda l: l.categorie == "exclu")
            rejetes = record.line_ids.filtered(lambda l: l.categorie == "rejete")
            record.admis_alpha_ids = admis.sorted(key=alpha_key)
            record.admis_merite_ids = admis.sorted(key=merit_key)
            record.admis_line_ids = admis.sorted(key=alpha_key)
            record.attente_line_ids = attente.sorted(key=merit_key)
            record.exclu_line_ids = exclus.sorted(key=merit_key)
            record.rejete_line_ids = rejetes.sorted(key=alpha_key)

    @api.constrains("nb_admis", "nb_attente")
    def _check_nb(self):
        for record in self:
            if record.nb_admis <= 0:
                raise ValidationError("Le nombre d'admis doit être supérieur à 0.")
            if record.nb_attente < 0:
                raise ValidationError("Le nombre de la liste d'attente doit être >= 0.")

    # ------------------------------------------------------------------
    # Actions du workflow
    # ------------------------------------------------------------------

    def action_importer(self):
        self.ensure_one()
        self._do_import()
        return self.action_filtrer_rejetes()

    def _do_import(self):
        self.ensure_one()
        if not self.fichier:
            raise UserError(_("Veuillez sélectionner le fichier de la liste initiale."))
        if not self.filiere_id:
            detected = self._detect_filiere_from_filename()
            if detected:
                self.filiere_id = detected
            else:
                raise UserError(_(
                    "Impossible de détecter le master depuis le nom du fichier '%s'.\n"
                    "Veuillez choisir le master manuellement ou renommer le fichier "
                    "avec le nom de la filière."
                ) % (self.nom_fichier or ""))

        file_data = base64.b64decode(self.fichier)
        if self.format_fichier == "xlsx":
            rows = self._read_rows_xlsx(file_data)
        else:
            rows = self._read_rows_csv(file_data)

        if not rows or len(rows) < 2:
            raise UserError(_("Le fichier doit contenir un en-tête et au moins une ligne de données."))

        headers, header_row_idx = self._detect_headers(rows)
        col_mapping = self._get_column_mapping(headers)
        if "nom" not in col_mapping and "prenom" not in col_mapping and "cne" not in col_mapping and "cin" not in col_mapping:
            raise UserError(_(
                "Impossible de détecter les colonnes dans ce fichier.\n"
                "Vérifiez qu'il contient au moins les colonnes Nom / Prénom / CNE / CIN."
            ))

        self.line_ids.unlink()

        Line = self.env["master.liste.line"]
        created = 0
        matched = 0
        for row in rows[header_row_idx + 1:]:
            values = self._extract_row_values(row, col_mapping)
            if not (values.get("nom") or values.get("prenom") or values.get("cne") or values.get("cin")):
                continue

            candidat = self._match_candidaliste(values)
            rejete, motif = self._detect_rejete(candidat)
            note_merite = values.get("note_dossier_2") or values.get("note_dossier_1")
            if not note_merite and candidat:
                note_merite = candidat.score_merite

            Line.create({
                **values,
                "liste_id": self.id,
                "candidaliste_id": candidat.id if candidat else False,
                "note_merite": note_merite or 0.0,
                "rejete": rejete,
                "rejete_motif": motif,
            })
            created += 1
            if candidat:
                matched += 1

        if not created:
            raise UserError(_("Aucun candidat détecté dans le fichier."))

        self.state = "importee"

    def action_filtrer_rejetes(self):
        """Ouvre le wizard de filtrage : liste totale par ordre de mérite
        où l'utilisateur coche les candidats à rejeter."""
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_("Importez d'abord la liste initiale."))
        wizard = self.env["master.liste.filtre.wizard"].create(
            {"liste_id": self.id}
        )
        return wizard._action_open()

    def action_generer(self):
        self.ensure_one()
        if not self.line_ids and self.fichier:
            self._do_import()
        if not self.line_ids:
            raise UserError(_("Importez d'abord la liste initiale."))
        self._assign_categories()
        self.state = "generee"
        return self._notify(
            _("Listes générées"),
            _("%d admis, %d en liste d'attente, %d exclus.")
            % (self.nb_admis_reel, self.nb_attente_reel, self.nb_exclus),
        )

    def action_detecter_rejetes(self):
        """Détecte les candidats rejetés (refusé / dossier incomplet) parmi
        admis et liste d'attente, puis les remplace par les candidats
        suivants par ordre de mérite afin de conserver le nombre d'admis."""
        self.ensure_one()
        if not self.line_ids and self.fichier:
            self._do_import()
        if not self.line_ids:
            raise UserError(_("Importez d'abord la liste initiale."))

        detected = 0
        for line in self.line_ids:
            rejete, motif = self._detect_rejete(line.candidaliste_id)
            if rejete and not line.rejete:
                line.write({"rejete": True, "rejete_motif": motif})
                detected += 1

        self._assign_categories()
        if self.state == "importee":
            self.state = "generee"

        return self._notify(
            _("Détection des rejetés"),
            _(
                "%d rejeté(s) détecté(s). Les candidats suivants par ordre de mérite "
                "les remplacent : %d admis, %d en liste d'attente."
            ) % (detected, self.nb_admis_reel, self.nb_attente_reel),
            notif_type="warning" if detected else "success",
        )

    def action_appliquer_rejets(self):
        """Regénère les catégories en tenant compte des rejetés signalés
        manuellement : ils passent en exclus et sont remplacés par les
        candidats suivants par ordre de mérite."""
        self.ensure_one()
        if not self.line_ids and self.fichier:
            self._do_import()
        if not self.line_ids:
            raise UserError(_("Importez d'abord la liste initiale."))
        self._assign_categories()
        if self.state == "importee":
            self.state = "generee"
        return self._notify(
            _("Remplacements appliqués"),
            _("%d admis, %d en liste d'attente, %d exclus.")
            % (self.nb_admis_reel, self.nb_attente_reel, self.nb_exclus),
        )

    def action_print(self):
        self.ensure_one()
        return self.env.ref("gestion_des_masters.action_report_master_liste").report_action(self)

    def action_print_merite(self):
        """Impression de la liste des admis par ordre de mérite
        (avec colonne Note du dossier)."""
        self.ensure_one()
        return (
            self.env.ref("gestion_des_masters.action_report_master_liste")
            .with_context(merit_lists=True)
            .report_action(self)
        )

    # ------------------------------------------------------------------
    # Logique métier
    # ------------------------------------------------------------------

    def _assign_categories(self):
        """Répartit les lignes : admis (nb_admis), attente (nb_attente),
        exclus (le reste + les rejetés). Rang de mérite = position par
        note de dossier décroissante parmi les non rejetés."""
        self.ensure_one()
        pool = self.line_ids.filtered(lambda l: not l.rejete).sorted(
            key=lambda l: (-(l.note_merite or 0.0), (l.nom or "").lower(), (l.prenom or "").lower(), l.id)
        )
        rejetes = self.line_ids.filtered("rejete")

        admis = pool[: self.nb_admis]
        attente = pool[self.nb_admis : self.nb_admis + self.nb_attente] if self.nb_attente else self.env["master.liste.line"]
        reste = pool[self.nb_admis + self.nb_attente :]

        rang = 0
        for line in admis:
            rang += 1
            line.write({"categorie": "admis", "rang_merite": rang})
        for line in attente:
            rang += 1
            line.write({"categorie": "attente", "rang_merite": rang})
        for line in reste:
            rang += 1
            line.write({"categorie": "exclu", "rang_merite": rang})
        for line in rejetes:
            line.write({"categorie": "rejete", "rang_merite": 0})

    def _detect_rejete(self, candidat):
        """Retourne (rejete, motif) selon l'état de la candidaliste liée."""
        if not candidat:
            return False, False
        if candidat.state == "refusé":
            motif = _("Refusé - %s") % _REFUS_LABELS.get(candidat.refus_type, candidat.refus_type or "")
            return True, motif
        if candidat.dossier_incomplet:
            return True, _("Dossier incomplet")
        return False, False

    def _match_candidaliste(self, values):
        """Rattache la ligne à un master.candidaliste existant (CNE > CIN > nom+prénom+filière)."""
        Candidaliste = self.env["master.candidaliste"]
        cne = (values.get("cne") or "").strip().upper()
        cin = (values.get("cin") or "").strip().upper()
        if cne:
            found = Candidaliste.search([("cne", "=", cne)], limit=1)
            if found:
                return found
        if cin:
            found = Candidaliste.search([("cin", "=", cin)], limit=1)
            if found:
                return found
        nom = (values.get("nom") or "").strip()
        prenom = (values.get("prenom") or "").strip()
        if nom and prenom:
            domain = [("nom", "=", nom), ("prenom", "=", prenom)]
            if self.filiere_id:
                domain.append(("filiere_id", "=", self.filiere_id.id))
            return Candidaliste.search(domain, limit=1)
        return Candidaliste

    def _notify(self, title, message, notif_type="success"):
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": title,
                "message": message,
                "type": notif_type,
                "sticky": False,
            },
        }

    # ------------------------------------------------------------------
    # Lecture du fichier (CSV / Excel)
    # ------------------------------------------------------------------

    @api.onchange("nom_fichier", "fichier")
    def _onchange_nom_fichier(self):
        if not self.nom_fichier:
            return
        lower = self.nom_fichier.lower()
        if lower.endswith(".xlsx"):
            self.format_fichier = "xlsx"
        elif lower.endswith((".csv", ".txt")) and self.format_fichier == "xlsx":
            self.format_fichier = "csv"
        detected = self._detect_filiere_from_filename()
        if detected:
            self.filiere_id = detected
        if not self.annee_universitaire:
            self.annee_universitaire = self._default_annee_universitaire()

    # ------------------------------------------------------------------
    # Détection intelligente du master depuis le nom du fichier
    # ------------------------------------------------------------------

    _FILENAME_STOPWORDS = {
        "liste", "listes", "admission", "admissions", "admis", "admise", "admises",
        "attente", "candidats", "candidat", "candidates", "candidate", "initiale",
        "initial", "initiales", "initiaux", "finale", "final", "finales", "finaux",
        "master", "masters", "filiere", "filieres", "option", "specialite",
        "des", "de", "du", "la", "le", "les", "et", "en", "aux", "au", "d", "l",
        "dossiers", "dossier", "resultats", "resultat", "csv", "xlsx", "xls",
        "fsjest", "import", "merite", "classement", "ordre", "retenus", "retenu",
        "pour", "par", "sur", "avec", "sans", "annee", "universitaire", "semestre",
    }

    def _norm_match(self, text):
        """Normalisation forte : minuscules, sans accents, alnum seulement."""
        text = unicodedata.normalize("NFKD", text or "")
        text = "".join(c for c in text if not unicodedata.combining(c))
        return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()

    def _detect_filiere_from_filename(self):
        """Retourne la master.filiere qui correspond le mieux au nom du
        fichier importé (matching par tokens FR + code filière + sous-chaîne)."""
        self.ensure_one()
        if not self.nom_fichier:
            return self.env["master.filiere"]

        base = re.sub(r"\.(csv|xlsx?|txt)$", "", self.nom_fichier, flags=re.I)
        norm_base = self._norm_match(base)
        compact_base = norm_base.replace(" ", "")
        tokens = {
            t for t in norm_base.split()
            if t not in self._FILENAME_STOPWORDS and len(t) > 1 and not t.isdigit()
        }
        if not tokens and not compact_base:
            return self.env["master.filiere"]

        Filiere = self.env["master.filiere"]
        best, best_score = Filiere, 0.0
        for fil in Filiere.search([]):
            fil_tokens = set()
            for label in (fil.code_filiere, fil.nom_filiere_fr):
                fil_tokens |= {
                    t for t in self._norm_match(label).split()
                    if t not in self._FILENAME_STOPWORDS and len(t) > 1
                }
            score = 0.0
            if fil_tokens:
                score = sum(1 for t in fil_tokens if t in tokens) / len(fil_tokens)
            # Bonus : le nom normalisé de la filière (ou du code) apparaît
            # tel quel dans le nom du fichier, ou l'inverse.
            for label in (fil.code_filiere, fil.nom_filiere_fr):
                compact_label = self._norm_match(label).replace(" ", "")
                if compact_label and (
                    compact_label in compact_base or compact_base in compact_label
                ):
                    score = max(score, 1.0)
            if score > best_score:
                best, best_score = fil, score
        return best if best_score >= 0.5 else Filiere

    def _read_rows_csv(self, file_data):
        try:
            try:
                content = file_data.decode("utf-8")
            except Exception:
                content = file_data.decode("latin-1")
        except Exception as e:
            raise UserError(_("Erreur de lecture du fichier: %s") % str(e))

        delimiter = ";" if self.format_fichier == "csv" else ","
        try:
            reader = csv.reader(StringIO(content), delimiter=delimiter)
            return list(reader)
        except Exception as e:
            raise UserError(_("Erreur de parsing CSV: %s") % str(e))

    def _read_rows_xlsx(self, file_data):
        try:
            import openpyxl
        except ImportError:
            raise UserError(_("La bibliothèque 'openpyxl' n'est pas installée."))
        try:
            wb = openpyxl.load_workbook(io.BytesIO(file_data), data_only=True, read_only=True)
            ws = wb.active
            rows = [list(row) for row in ws.iter_rows(values_only=True)]
            wb.close()
        except Exception as e:
            raise UserError(_("Erreur de lecture Excel (.xlsx): %s") % str(e))
        if not rows:
            raise UserError(_("Le fichier Excel est vide ou illisible."))
        return rows

    def _detect_headers(self, rows):
        for idx, row in enumerate(rows[:50]):
            non_empty = [c for c in row if c is not None and str(c).strip()]
            if len(non_empty) < 3:
                continue
            row_str = " ".join([str(c).lower() for c in row if c])
            row_str = self._normalize_text(row_str)
            keywords = sum(1 for x in ["nom", "prenom", "cne", "cin", "dossier", "note"] if x in row_str)
            if keywords >= 2:
                return [str(h).strip() if h is not None else "" for h in row], idx
        return [str(h).strip() if h is not None else "" for h in rows[0]], 0

    def _normalize_text(self, text):
        text = text.lower()
        for src, dst in [("é", "e"), ("è", "e"), ("ê", "e"), ("à", "a"), ("â", "a"),
                         ("ç", "c"), ("ô", "o"), ("ù", "u"), ("û", "u"), ("î", "i"), ("ï", "i")]:
            text = text.replace(src, dst)
        text = re.sub(r"[^a-z0-9 ]", " ", text)
        return " ".join(text.split())

    def _get_column_mapping(self, headers):
        mapping = {}
        note_count = 0
        for idx, header in enumerate(headers):
            h = self._normalize_text(header)
            h_compact = h.replace(" ", "")
            if not h:
                continue

            sem_m = re.search(r"(?:moy|sem|semestre|s)\s*\.?\s*([1-6])\b", h)
            if sem_m:
                mapping[f"moy_s{sem_m.group(1)}"] = idx
            elif "bac" in h:
                mapping["annee_bac"] = idx
            elif "parcours" in h or "type licence" in h or "diplome" in h:
                mapping["parcours"] = idx
            elif "filiere" in h or "specialite" in h:
                mapping["filiere_origine"] = idx
            elif "note" in h or "merite" in h:
                # 1ère colonne de note -> note_dossier_1, 2ème -> note_dossier_2
                note_count += 1
                mapping["note_dossier_2" if note_count > 1 else "note_dossier_1"] = idx
            elif any(x in h for x in ["n dossier", "num dossier", "numero dossier"]):
                mapping["num_dossier"] = idx
            elif h == "nom":
                mapping["nom"] = idx
            elif h_compact in ("prenom", "prnom"):
                mapping["prenom"] = idx
            elif h == "cne":
                mapping["cne"] = idx
            elif h == "cin":
                mapping["cin"] = idx
        return mapping

    def _extract_row_values(self, row, col_mapping):
        values = {}
        for field, col_idx in col_mapping.items():
            if col_idx >= len(row):
                continue
            raw_val = row[col_idx]
            if raw_val is None:
                continue
            value = str(raw_val).strip()
            if not value or value == "None":
                continue
            if field in ("note_dossier_1", "note_dossier_2") or field.startswith("moy_s"):
                try:
                    values[field] = float(value.replace(",", "."))
                except Exception:
                    values[field] = 0.0
            else:
                # Les années lues depuis Excel arrivent en "2020.0" -> "2020"
                if field == "annee_bac" and value.endswith(".0"):
                    value = value[:-2]
                values[field] = value
        return values


class MasterListeLine(models.Model):
    _name = "master.liste.line"
    _description = "Ligne de master liste"
    _order = "note_merite desc, nom, prenom, id"

    liste_id = fields.Many2one("master.liste", string="Liste", required=True, ondelete="cascade")
    candidaliste_id = fields.Many2one("master.candidaliste", string="Candidaliste", readonly=True)

    num_dossier = fields.Char(string="N° Dossier")
    nom = fields.Char(string="Nom")
    prenom = fields.Char(string="Prénom")
    cne = fields.Char(string="CNE")
    cin = fields.Char(string="CIN")

    note_dossier_1 = fields.Float(string="Note dossier 1")
    note_dossier_2 = fields.Float(string="Note dossier 2")
    note_merite = fields.Float(string="Note du dossier (mérite)")
    rang_merite = fields.Integer(string="Rang mérite", readonly=True)

    moy_s1 = fields.Float(string="Moy. S1")
    moy_s2 = fields.Float(string="Moy. S2")
    moy_s3 = fields.Float(string="Moy. S3")
    moy_s4 = fields.Float(string="Moy. S4")
    moy_s5 = fields.Float(string="Moy. S5")
    moy_s6 = fields.Float(string="Moy. S6")
    annee_bac = fields.Char(string="Ann. Obt. Bac")
    parcours = fields.Char(string="Parcours")
    filiere_origine = fields.Char(string="Filière")

    semestre_augmente = fields.Selection(
        [(f"s{i}", f"Semestre {i}") for i in range(1, 7)],
        string="Semestre note augmentée",
        help="Semestre où la note semble augmentée (vérification manuelle).",
    )
    specialite_non_acceptee = fields.Boolean(
        string="Spécialité non acceptée",
        help="La spécialité de la licence n'est pas acceptée par l'accréditation de ce master.",
    )

    rejete = fields.Boolean(string="Rejeté")
    rejete_motif = fields.Char(string="Motif du rejet")

    categorie = fields.Selection(
        [
            ("admis", "Admis"),
            ("attente", "Liste d'attente"),
            ("exclu", "Non retenu"),
            ("rejete", "Rejeté"),
        ],
        string="Catégorie",
        readonly=True,
    )


# ======================================================================
# Wizards de filtrage des rejetés (2 étapes)
# ======================================================================


class MasterListeFiltreWizard(models.TransientModel):
    """Étape 1 : liste totale par ordre de mérite — l'utilisateur coche
    les candidats à rejeter + signale note augmentée / spécialité refusée."""
    _name = "master.liste.filtre.wizard"
    _description = "Master liste - filtrage des rejetés (étape 1)"

    liste_id = fields.Many2one("master.liste", string="Liste", required=True)
    filiere_id = fields.Many2one(related="liste_id.filiere_id", string="Master")
    nb_total = fields.Integer(string="Total candidats", compute="_compute_counts")
    nb_a_rejeter = fields.Integer(string="À rejeter", compute="_compute_counts")

    line_ids = fields.One2many(
        "master.liste.filtre.wizard.line", "wizard_id", string="Candidats"
    )

    @api.depends("line_ids.a_rejeter")
    def _compute_counts(self):
        for wizard in self:
            wizard.nb_total = len(wizard.line_ids)
            wizard.nb_a_rejeter = len(wizard.line_ids.filtered("a_rejeter"))

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        liste_id = res.get("liste_id") or self.env.context.get("default_liste_id")
        if liste_id:
            lines = self.env["master.liste.line"].search(
                [("liste_id", "=", liste_id)],
                order="note_merite desc, nom, prenom, id",
            )
            res["line_ids"] = [
                (
                    0,
                    0,
                    {
                        "line_id": line.id,
                        "ordre": idx + 1,
                        "a_rejeter": line.rejete,
                        "motif_initial": line.rejete_motif,
                        "semestre_augmente": line.semestre_augmente,
                        "specialite_non_acceptee": line.specialite_non_acceptee,
                    },
                )
                for idx, line in enumerate(lines)
            ]
        return res

    def _action_open(self):
        return {
            "type": "ir.actions.act_window",
            "name": _("Filtrer les candidats — Étape 1 : sélection des rejetés"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
            "context": self.env.context,
        }

    def action_suivant(self):
        """Écrit les coches sur les lignes réelles puis ouvre l'étape 2
        (saisie des motifs)."""
        self.ensure_one()
        for wline in self.line_ids:
            wline.line_id.write({
                "rejete": wline.a_rejeter,
                "semestre_augmente": wline.semestre_augmente,
                "specialite_non_acceptee": wline.specialite_non_acceptee,
            })
        motif_wizard = self.env["master.liste.motif.wizard"].create(
            {"liste_id": self.liste_id.id}
        )
        return motif_wizard._action_open()


class MasterListeFiltreWizardLine(models.TransientModel):
    _name = "master.liste.filtre.wizard.line"
    _description = "Ligne du wizard de filtrage (étape 1)"

    wizard_id = fields.Many2one(
        "master.liste.filtre.wizard", required=True, ondelete="cascade"
    )
    line_id = fields.Many2one(
        "master.liste.line", string="Ligne", required=True, ondelete="cascade"
    )

    a_rejeter = fields.Boolean(string="Rejeté")
    motif_initial = fields.Char(string="Motif détecté", readonly=True)

    ordre = fields.Integer(string="Ordre", readonly=True)
    num_dossier = fields.Char(related="line_id.num_dossier", readonly=True)
    nom = fields.Char(related="line_id.nom", readonly=True)
    prenom = fields.Char(related="line_id.prenom", readonly=True)
    cne = fields.Char(related="line_id.cne", readonly=True)
    cin = fields.Char(related="line_id.cin", readonly=True)
    note_merite = fields.Float(
        related="line_id.note_merite", string="Note dossier", readonly=True
    )
    moy_s1 = fields.Float(related="line_id.moy_s1", string="Moy. S1", readonly=True)
    moy_s2 = fields.Float(related="line_id.moy_s2", string="Moy. S2", readonly=True)
    moy_s3 = fields.Float(related="line_id.moy_s3", string="Moy. S3", readonly=True)
    moy_s4 = fields.Float(related="line_id.moy_s4", string="Moy. S4", readonly=True)
    moy_s5 = fields.Float(related="line_id.moy_s5", string="Moy. S5", readonly=True)
    moy_s6 = fields.Float(related="line_id.moy_s6", string="Moy. S6", readonly=True)
    annee_bac = fields.Char(related="line_id.annee_bac", string="Ann. Bac", readonly=True)
    parcours = fields.Char(related="line_id.parcours", readonly=True)
    filiere_origine = fields.Char(
        related="line_id.filiere_origine", string="Filière", readonly=True
    )
    categorie = fields.Selection(related="line_id.categorie", readonly=True)

    semestre_augmente = fields.Selection(
        [(f"s{i}", f"S{i}") for i in range(1, 7)],
        string="Note augmentée",
        help="Semestre où la note semble augmentée.",
    )
    specialite_non_acceptee = fields.Boolean(string="Spécialité non acceptée")


class MasterListeMotifWizard(models.TransientModel):
    """Étape 2 : liste des candidats cochés — saisie du motif de rejet
    (liste recommandée ou texte libre)."""
    _name = "master.liste.motif.wizard"
    _description = "Master liste - motifs de rejet (étape 2)"

    liste_id = fields.Many2one("master.liste", string="Liste", required=True)
    line_ids = fields.One2many(
        "master.liste.motif.wizard.line", "wizard_id", string="Candidats rejetés"
    )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        liste_id = res.get("liste_id") or self.env.context.get("default_liste_id")
        if liste_id:
            lines = self.env["master.liste.line"].search(
                [("liste_id", "=", liste_id), ("rejete", "=", True)],
                order="note_merite desc, nom, prenom, id",
            )
            res["line_ids"] = [
                (
                    0,
                    0,
                    {
                        "line_id": line.id,
                        "ordre": idx + 1,
                        "motif_selection": "autre" if line.rejete_motif else False,
                        "motif_libre": line.rejete_motif or False,
                    },
                )
                for idx, line in enumerate(lines)
            ]
        return res

    def _action_open(self):
        return {
            "type": "ir.actions.act_window",
            "name": _("Filtrer les candidats — Étape 2 : motifs de rejet"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
            "context": self.env.context,
        }

    def action_valider(self):
        """Applique les motifs saisis, réattribue les catégories et ferme."""
        self.ensure_one()
        motif_labels = dict(REJET_MOTIFS)
        for wline in self.line_ids:
            motif = False
            if wline.motif_selection and wline.motif_selection != "autre":
                motif = motif_labels.get(wline.motif_selection)
            if not motif and wline.motif_libre:
                motif = wline.motif_libre
            wline.line_id.write({"rejete": True, "rejete_motif": motif or _("Rejeté")})
        self.liste_id._assign_categories()
        if self.liste_id.state == "importee":
            self.liste_id.state = "generee"
        return {
            "type": "ir.actions.act_window",
            "res_model": "master.liste",
            "res_id": self.liste_id.id,
            "view_mode": "form",
            "target": "current",
        }


class MasterListeMotifWizardLine(models.TransientModel):
    _name = "master.liste.motif.wizard.line"
    _description = "Ligne du wizard de motifs (étape 2)"

    wizard_id = fields.Many2one(
        "master.liste.motif.wizard", required=True, ondelete="cascade"
    )
    line_id = fields.Many2one(
        "master.liste.line", string="Ligne", required=True, ondelete="cascade"
    )

    ordre = fields.Integer(string="Ordre", readonly=True)
    nom = fields.Char(related="line_id.nom", readonly=True)
    prenom = fields.Char(related="line_id.prenom", readonly=True)
    cne = fields.Char(related="line_id.cne", readonly=True)
    note_merite = fields.Float(
        related="line_id.note_merite", string="Note dossier", readonly=True
    )
    motif_detecte = fields.Char(
        related="line_id.rejete_motif", string="Motif détecté", readonly=True
    )

    motif_selection = fields.Selection(
        REJET_MOTIFS, string="Motif (liste recommandée)"
    )
    motif_libre = fields.Char(string="Motif (saisie libre)")
