import base64

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

from .arabic_transliteration import transliterate_latin_name_to_arabic, translate_filiere_to_arabic


class FormationDiplome(models.Model):
    _name = "formation.diplome"
    _description = "Diplôme"
    _order = "date_delivrance desc, id desc"
    _rec_name = "name"

    _uniq_diplome = models.Constraint(
        "UNIQUE (etudiant_id, filiere_id, cycle, annee_universitaire)",
        "Un diplôme existe déjà pour cet étudiant, cette filière, ce cycle et cette année universitaire.",
    )

    name = fields.Char(string="Titre", compute="_compute_name", store=True)

    cycle = fields.Selection(
        [
            ("master", "Master"),
            ("dca", "DCA (Bac+3)"),
            ("dcess", "DCESS (Bac+5)"),
        ],
        string="Cycle",
        default="dca",
        required=True,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Société",
        default=lambda self: self.env.company,
        required=True,
    )

    numero = fields.Char(string="N°", copy=False)

    filiere_id = fields.Many2one(
        "master.filiere",
        string="Filière",
        required=True,
    )

    etudiant_id = fields.Many2one(
        "master.candidaliste",
        string="Étudiant",
        required=True,
    )
    date_naissance = fields.Date(
        related="etudiant_id.date_naissance", string="Date de naissance", readonly=False,
    )
    lieu_naissance = fields.Char(
        related="etudiant_id.lieu_naissance", string="Lieu de naissance", readonly=False,
    )
    lieu_naissance_ar = fields.Char(
        related="etudiant_id.lieu_naissance_ar", string="Lieu de naissance (arabe)", readonly=False,
    )

    mention = fields.Selection(
        [
            ("passable", "Passable / مقبول"),
            ("assez_bien", "Assez bien / مستحسن"),
            ("bien", "Bien / جيد"),
            ("tres_bien", "Très bien / جيد جدا"),
        ],
        string="Mention",
    )
    annee_universitaire = fields.Char(string="Année universitaire", default=lambda self: self._get_default_annee_universitaire(), required=True)

    lieu_signature = fields.Char(string="Fait à", default="Tanger")
    lieu_signature_ar = fields.Char(string="Fait à (arabe)", default="طنجة")
    date_delivrance = fields.Date(string="Le", default=fields.Date.context_today, required=True)

    accreditation_numero = fields.Char(string="N° d'accréditation")
    date_conseil_universite = fields.Date(string="Date Conseil de l'Université")
    date_jury = fields.Date(string="Date jury")
    nom_fr = fields.Char(string="Nom (français)")
    prenom_fr = fields.Char(string="Prénom (français)")
    nom_ar = fields.Char(string="Nom (arabe)")
    prenom_ar = fields.Char(string="Prénom (arabe)")
    filiere_fr = fields.Char(string="Filière (français)")
    filiere_ar = fields.Char(string="Filière (arabe)")

    state = fields.Selection(
        [
            ("brouillon", "Brouillon"),
            ("imprime", "Imprimé"),
        ],
        string="État",
        default="brouillon",
    )

    style_theme = fields.Selection(
        [
            ("classic", "Classique"),
            ("premium_blue", "Premium Bleu et Or"),
            ("royal", "Royal"),
        ],
        string="Thème",
        default="premium_blue",
        required=True,
    )

    style_background = fields.Binary(string="Fond (optionnel)", attachment=True)
    style_background_filename = fields.Char(string="Nom du fond")

    preview_background = fields.Binary(string="Aperçu fond", compute="_compute_preview_background", attachment=False)

    def init(self):
        super().init()
        cr = self.env.cr
        cr.execute("SELECT to_regclass('public.formation_diplome')")
        if not cr.fetchone()[0]:
            return

        cr.execute(
            """
            UPDATE formation_diplome
               SET style_theme = 'premium_blue'
             WHERE style_theme = 'bleu_or'
            """
        )
        cr.execute(
            """
            UPDATE formation_diplome
               SET style_theme = 'classic'
             WHERE style_theme = 'simple'
            """
        )

    @api.model
    def _get_default_annee_universitaire(self):
        """Return the current academic year from configuration, with a date-based fallback."""
        today = fields.Date.context_today(self)
        configured_year = self.env["master.annee"].search([
            ("annee", "<=", today),
        ], order="annee desc", limit=1)
        if configured_year and configured_year.annee:
            year = configured_year.annee.year
            return f"{year}/{year + 1}"

        base_year = today.year if today.month >= 9 else today.year - 1
        return f"{base_year}/{base_year + 1}"

    @api.depends(
        "style_background",
        "cycle",
        "company_id",
        "company_id.diplome_background_master",
        "company_id.diplome_background_dca",
        "company_id.diplome_background_dcess",
    )
    def _compute_preview_background(self):
        for record in self:
            if record.style_background:
                record.preview_background = record.style_background
                continue

            bg = False
            if record.company_id:
                if record.cycle == "master":
                    bg = record.company_id.diplome_background_master
                elif record.cycle == "dca":
                    bg = record.company_id.diplome_background_dca
                elif record.cycle == "dcess":
                    bg = record.company_id.diplome_background_dcess

            record.preview_background = bg

    def _get_candidate_arabic_value(self, candidate, field_name):
        """Return the candidate Arabic value if present, otherwise propose a transliteration."""
        if not candidate:
            return False
        value = getattr(candidate, field_name, False) if field_name in candidate._fields else False
        if value:
            return value
        source_field = {
            "nom_ar": "nom",
            "prenom_ar": "prenom",
        }.get(field_name, field_name)
        latin_value = getattr(candidate, source_field, False)
        return transliterate_latin_name_to_arabic(latin_value) if latin_value else False

    def _apply_arabic_identity_defaults(self, vals):
        """Populate Arabic identity fields only when they are absent."""
        if not vals.get("etudiant_id"):
            return

        candidate = self.env["master.candidaliste"].browse(vals["etudiant_id"])
        if not vals.get("nom_fr") and candidate.nom:
            vals["nom_fr"] = candidate.nom
        if not vals.get("prenom_fr") and candidate.prenom:
            vals["prenom_fr"] = candidate.prenom
        if not vals.get("nom_ar"):
            candidate_nom_ar = self._get_candidate_arabic_value(candidate, "nom_ar")
            if candidate_nom_ar:
                vals["nom_ar"] = candidate_nom_ar
        if not vals.get("prenom_ar"):
            candidate_prenom_ar = self._get_candidate_arabic_value(candidate, "prenom_ar")
            if candidate_prenom_ar:
                vals["prenom_ar"] = candidate_prenom_ar
        if not vals.get("filiere_fr") and vals.get("filiere_id"):
            filiere = self.env["master.filiere"].browse(vals["filiere_id"])
            if filiere.nom_filiere_fr:
                vals["filiere_fr"] = filiere.nom_filiere_fr
        if not vals.get("filiere_ar") and vals.get("filiere_id"):
            filiere = self.env["master.filiere"].browse(vals["filiere_id"])
            if filiere.nom_filiere_ar:
                vals["filiere_ar"] = filiere.nom_filiere_ar
            elif filiere.nom_filiere_fr:
                vals["filiere_ar"] = translate_filiere_to_arabic(filiere.nom_filiere_fr)
        if not vals.get("lieu_signature_ar") and vals.get("lieu_signature"):
            vals["lieu_signature_ar"] = self._lieu_to_arabic(vals["lieu_signature"])

    @api.depends("cycle", "filiere_id", "etudiant_id", "nom_fr", "prenom_fr", "filiere_fr")
    def _compute_name(self):
        for record in self:
            pieces = []
            if record.cycle:
                pieces.append(dict(self._fields["cycle"].selection).get(record.cycle, record.cycle))
            if record.filiere_fr or record.filiere_id:
                pieces.append(record.filiere_fr or record.filiere_id.nom_filiere_fr or "")
            if record.nom_fr or record.prenom_fr or record.etudiant_id:
                full_name = " ".join([x for x in [record.prenom_fr, record.nom_fr] if x]).strip()
                if not full_name and record.etudiant_id:
                    full_name = " ".join([x for x in [record.etudiant_id.prenom, record.etudiant_id.nom] if x]).strip()
                if full_name:
                    pieces.append(full_name)
            record.name = " - ".join([x for x in pieces if x]) or str(record.id)

    @api.onchange("filiere_id")
    def _onchange_filiere_id(self):
        for record in self:
            if record.filiere_id and record.filiere_id.cycle:
                record.cycle = record.filiere_id.cycle

    @api.onchange("etudiant_id")
    def _onchange_etudiant_id(self):
        for record in self:
            if not record.etudiant_id:
                continue
            if record.etudiant_id.filiere_id:
                record.filiere_id = record.etudiant_id.filiere_id
                if not record.filiere_fr:
                    record.filiere_fr = record.etudiant_id.filiere_id.nom_filiere_fr
            if not record.nom_ar:
                record.nom_ar = self._get_candidate_arabic_value(record.etudiant_id, "nom_ar")
            if not record.prenom_ar:
                record.prenom_ar = self._get_candidate_arabic_value(record.etudiant_id, "prenom_ar")
            if not record.nom_fr and record.etudiant_id.nom:
                record.nom_fr = record.etudiant_id.nom
            if not record.prenom_fr and record.etudiant_id.prenom:
                record.prenom_fr = record.etudiant_id.prenom

    @api.onchange("filiere_id")
    def _onchange_filiere_ar(self):
        for record in self:
            if record.filiere_id:
                if not record.filiere_fr and record.filiere_id.nom_filiere_fr:
                    record.filiere_fr = record.filiere_id.nom_filiere_fr
                if not record.filiere_ar:
                    if record.filiere_id.nom_filiere_ar:
                        record.filiere_ar = record.filiere_id.nom_filiere_ar
                    elif record.filiere_id.nom_filiere_fr:
                        record.filiere_ar = translate_filiere_to_arabic(record.filiere_id.nom_filiere_fr)

    @api.onchange("lieu_signature")
    def _onchange_lieu_signature_ar(self):
        for record in self:
            if record.lieu_signature and not record.lieu_signature_ar:
                record.lieu_signature_ar = record._lieu_to_arabic(record.lieu_signature)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._normalize_diplome_vals(vals)
            self._apply_arabic_identity_defaults(vals)
            if not vals.get("numero"):
                seq_code = self._get_sequence_code(vals.get("cycle"))
                if seq_code:
                    vals["numero"] = self.env["ir.sequence"].next_by_code(seq_code) or "/"
        return super().create(vals_list)

    _NAME_TO_CANDIDATE = {
        "nom_fr": "nom",
        "prenom_fr": "prenom",
        "nom_ar": "nom_ar",
        "prenom_ar": "prenom_ar",
    }

    def write(self, vals):
        self._normalize_diplome_vals(vals)
        self._apply_arabic_identity_defaults(vals)
        res = super().write(vals)
        if not self.env.context.get("skip_name_sync"):
            cand_vals = {c: vals[d] for d, c in self._NAME_TO_CANDIDATE.items() if d in vals}
            if cand_vals:
                for rec in self.filtered("etudiant_id"):
                    rec.etudiant_id.sudo().write(cand_vals)
        return res

    def _normalize_diplome_vals(self, vals):
        """Autofill and validate diploma values before create/write."""
        # Autofill filiere_id from etudiant_id
        if vals.get("etudiant_id") and not vals.get("filiere_id"):
            etudiant = self.env["master.candidaliste"].browse(vals["etudiant_id"])
            if etudiant.filiere_id:
                vals["filiere_id"] = etudiant.filiere_id.id
        # Autofill cycle from filiere_id
        if vals.get("filiere_id") and not vals.get("cycle"):
            filiere = self.env["master.filiere"].browse(vals["filiere_id"])
            if filiere.cycle:
                vals["cycle"] = filiere.cycle
        # Autofill Arabic filiere name
        if not vals.get("filiere_ar") and vals.get("filiere_id"):
            filiere = self.env["master.filiere"].browse(vals["filiere_id"])
            if filiere.nom_filiere_ar:
                vals["filiere_ar"] = filiere.nom_filiere_ar
            elif filiere.nom_filiere_fr:
                vals["filiere_ar"] = translate_filiere_to_arabic(filiere.nom_filiere_fr)
        # Autofill Arabic name if the field exists on the candidate
        if not vals.get("nom_ar") and vals.get("etudiant_id") and "nom_ar" in self.env["master.candidaliste"]._fields:
            etudiant = self.env["master.candidaliste"].browse(vals["etudiant_id"])
            if etudiant.nom_ar:
                vals["nom_ar"] = etudiant.nom_ar
        if not vals.get("prenom_ar") and vals.get("etudiant_id") and "prenom_ar" in self.env["master.candidaliste"]._fields:
            etudiant = self.env["master.candidaliste"].browse(vals["etudiant_id"])
            if etudiant.prenom_ar:
                vals["prenom_ar"] = etudiant.prenom_ar
        # Coherence checks on provided values
        etudiant_id = vals.get("etudiant_id")
        filiere_id = vals.get("filiere_id")
        cycle = vals.get("cycle")
        if etudiant_id and filiere_id:
            etudiant = self.env["master.candidaliste"].browse(etudiant_id)
            if etudiant.filiere_id and etudiant.filiere_id.id != filiere_id:
                raise ValidationError(_(
                    "La filière du diplôme ne correspond pas à la filière du candidat (%s).",
                    etudiant.filiere_id.nom_filiere_fr or etudiant.filiere_id.name,
                ))
        if filiere_id and cycle:
            filiere = self.env["master.filiere"].browse(filiere_id)
            if filiere.cycle and filiere.cycle != cycle:
                raise ValidationError(_(
                    "Le cycle du diplôme (%s) ne correspond pas au cycle de la filière (%s).",
                    cycle, filiere.cycle,
                ))
        # Duplicate check before SQL constraint (for create)
        if not self.ids and etudiant_id and filiere_id and cycle and vals.get("annee_universitaire"):
            existing = self.find_existing_diplome(etudiant_id, filiere_id, cycle, vals["annee_universitaire"])
            if existing:
                raise ValidationError(_(
                    "Un diplôme existe déjà pour cet étudiant, cette filière, ce cycle et cette année universitaire."
                ))

    @api.constrains("etudiant_id", "filiere_id", "cycle")
    def _check_diplome_coherence(self):
        for record in self:
            if record.etudiant_id and record.etudiant_id.filiere_id and record.filiere_id:
                if record.etudiant_id.filiere_id.id != record.filiere_id.id:
                    raise ValidationError(_(
                        "La filière du diplôme (%s) ne correspond pas à la filière du candidat (%s).",
                        record.filiere_id.nom_filiere_fr or record.filiere_id.name,
                        record.etudiant_id.filiere_id.nom_filiere_fr or record.etudiant_id.filiere_id.name,
                    ))
            if record.filiere_id and record.cycle:
                if record.filiere_id.cycle != record.cycle:
                    raise ValidationError(_(
                        "Le cycle du diplôme (%s) ne correspond pas au cycle de la filière (%s).",
                        record.cycle, record.filiere_id.cycle,
                    ))

    @api.model
    def find_existing_diplome(self, etudiant_id, filiere_id, cycle, annee_universitaire):
        """Find a diploma matching the given keys (for future mass generation)."""
        return self.search([
            ("etudiant_id", "=", etudiant_id),
            ("filiere_id", "=", filiere_id),
            ("cycle", "=", cycle),
            ("annee_universitaire", "=", annee_universitaire),
        ], limit=1)

    def _get_sequence_code(self, cycle):
        if cycle == "dca":
            return "formation.diplome.dca"
        if cycle == "dcess":
            return "formation.diplome.dcess"
        if cycle == "master":
            return "formation.diplome.master"
        return None

    def _get_print_ordered_records(self):
        """Return diplomas in a deterministic order for PDF generation."""
        return self.exists().sorted(key=lambda record: ((record.numero or ""), record.id))

    def _print_diplomes_report(self, records):
        records = records._get_print_ordered_records()
        if not records:
            return False
        records.write({"state": "imprime"})
        return self.env.ref("gestion_des_masters.action_report_diplome").report_action(records)

    def action_print_diplome(self):
        return self._print_diplomes_report(self)

    def action_preview_diplome(self):
        """Aperçu PDF : rend le rapport sans marquer le diplôme comme imprimé."""
        records = self.exists()._get_print_ordered_records()
        if not records:
            return False
        return self.env.ref("gestion_des_masters.action_report_diplome").report_action(records)

    def action_print_diplome_word(self):
        """Exporte les diplômes sélectionnés dans un seul document Word (modifiable)."""
        records = self.exists()
        if not records:
            return False
        wizard = self.env["master.diplome.massprint.wizard"].create({"cycle": records[0].cycle or "dca"})
        return wizard._export_word_document(records)

    def action_print_diplomes_dca(self):
        records = self.exists()
        non_dca = records.filtered(lambda diploma: diploma.cycle != "dca")
        if non_dca:
            raise ValidationError(_("L'action 'Imprimer les diplômes DCA' est réservée aux diplômes du cycle DCA."))
        return self._print_diplomes_report(records)

    def _get_static_image(self, filename):
        """Load static image as data URI for PDF reports."""
        import base64
        import os
        addon_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        img_path = os.path.join(addon_path, "static", "src", "img", filename)
        if os.path.exists(img_path):
            with open(img_path, "rb") as f:
                return "data:image/png;base64," + base64.b64encode(f.read()).decode("utf-8")
        return ""

    _LIEUX_ARABE = {
        "tanger": "طنجة",
        "tetouan": "تطوان",
        "tétouan": "تطوان",
        "rabat": "الرباط",
        "casablanca": "الدار البيضاء",
        "casa": "الدار البيضاء",
        "fes": "فاس",
        "fès": "فاس",
        "marrakech": "مراكش",
        "agadir": "أكادير",
        "meknes": "مكناس",
        "meknès": "مكناس",
        "oujda": "وجدة",
        "laayoune": "العيون",
        "kenitra": "القنيطرة",
        "kénitra": "القنيطرة",
        "al hoceima": "الحسيمة",
        "nador": "الناظور",
    }

    @api.model
    def _lieu_to_arabic(self, lieu):
        """Traduction FR->AR du lieu de signature (noms de villes connus)."""
        key = (lieu or "").strip().lower()
        if key in self._LIEUX_ARABE:
            return self._LIEUX_ARABE[key]
        return transliterate_latin_name_to_arabic(lieu) if lieu else False

    def _get_company_logo(self):
        """Logo de l'etablissement (parametres societe) ou logo statique."""
        self.ensure_one()
        logo = self.company_id.logo
        if logo:
            raw = base64.b64decode(logo)
            # wkhtmltopdf ne rend pas le WebP : conversion en PNG si besoin.
            # Odoo restreint les formats PIL — l'import du plugin re-enregistre WEBP.
            if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
                from PIL import Image, WebPImagePlugin  # noqa: F401
                import io
                buf = io.BytesIO()
                Image.open(io.BytesIO(raw)).save(buf, "PNG")
                raw = buf.getvalue()
            mime = "image/png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
            return "data:" + mime + ";base64," + base64.b64encode(raw).decode("ascii")
        return self._get_static_image("logo tetoin.png")

    def _get_numero_court(self):
        """N° court pour l'en-tête : 'DCA/2026/0440' -> '0440/2026'."""
        self.ensure_one()
        parts = (self.numero or "").split("/")
        if len(parts) >= 3:
            return "/".join([parts[-1], parts[-2]])
        return self.numero or "............"

    def _get_verso_modules(self):
        """Modules de la filière pour la page verso (annexe) du diplôme."""
        self.ensure_one()
        modules = self.env["master.module"].search(
            [("filiere_id", "=", self.filiere_id.id), ("nom_module", "!=", False)],
            order="code_module, id",
        )
        element_model = self.env["master.element.module"]
        regular, stages = [], []
        for index, module in enumerate(modules, start=1):
            elements = element_model.search([("module_ids", "in", module.id)], order="id")
            is_stage = any(k in (module.nom_module or "").lower() for k in ("stage", "pfe", "mémoire", "memoire"))
            vh = 300 if is_stage else (module.vh_global or sum(
                filter(None, [module.vh_cours, module.vh_td, module.vh_tp])
            ) or 80)
            data = {
                "label": "Module %s" % index,
                "label_stage": "(M%s)" % index,
                "nom": module.nom_module,
                "vh": vh,
                "elements": elements,
                "element_vh": int(round(vh / len(elements))) if elements else False,
            }
            (stages if is_stage else regular).append(data)
        return {"modules": regular, "stages": stages}

    def _get_mention_fr(self):
        """Extract French part from mention selection."""
        if not self.mention:
            return ""
        selection_dict = dict(self._fields["mention"].selection)
        full_label = selection_dict.get(self.mention, "")
        if "/" in full_label:
            return full_label.split("/")[0].strip()
        return full_label

    def _get_mention_ar(self):
        """Extract Arabic part from mention selection."""
        if not self.mention:
            return ""
        selection_dict = dict(self._fields["mention"].selection)
        full_label = selection_dict.get(self.mention, "")
        if "/" in full_label:
            return full_label.split("/")[1].strip()
        return full_label
