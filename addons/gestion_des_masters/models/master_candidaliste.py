from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

from .arabic_transliteration import transliterate_latin_name_to_arabic


_STATE_LABELS = {
    "candidat": "Candidat",
    "présélectionné": "Présélectionné",
    "sélectionné": "Sélectionné",
    "admis": "Admis",
    "attente": "Liste d'attente",
    "refusé": "Refusé",
}

_REFUS_LABELS = {
    "dossier": "Dossier incomplet",
    "ecrit": "Concours écrit",
    "oral": "Concours oral",
    "admin": "Décision administrative",
}


class MasterCandidaliste(models.Model):
    _name = "master.candidaliste"
    _description = "Candidaliste de master"
    _order = "num_dossier"
    _rec_name = "name"
    _inherit = ["mail.thread"]

    _uniq_cne = models.Constraint(
        "UNIQUE (cne)",
        "CNE déjà utilisé par un autre candidaliste.",
    )
    _uniq_cin = models.Constraint(
        "UNIQUE (cin)",
        "CIN déjà utilisé par un autre candidaliste.",
    )

    @api.constrains("nom", "prenom", "filiere_id")
    def _check_duplicate_candidate(self):
        for rec in self:
            if rec.nom and rec.prenom and rec.filiere_id:
                duplicates = self.search([
                    ("id", "!=", rec.id),
                    ("nom", "=", rec.nom),
                    ("prenom", "=", rec.prenom),
                    ("filiere_id", "=", rec.filiere_id.id),
                ], limit=1)
                if duplicates:
                    raise ValidationError(
                        f"Un candidat nommé '{rec.nom} {rec.prenom}' existe déjà dans cette filière."
                    )

    name = fields.Char(string="Libellé", compute="_compute_name", store=True)

    @api.depends("num_dossier", "nom", "prenom")
    def _compute_name(self):
        for record in self:
            pieces = []
            if record.num_dossier:
                pieces.append(record.num_dossier)
            full_name = " ".join([x for x in [record.nom, record.prenom] if x])
            if full_name:
                pieces.append(full_name)
            record.name = " - ".join(pieces) or str(record.id)

    def name_get(self):
        result = []
        for record in self:
            pieces = []
            if record.num_dossier:
                pieces.append(record.num_dossier)
            full_name = " ".join([x for x in [record.nom, record.prenom] if x])
            if full_name:
                pieces.append(full_name)
            name = " - ".join(pieces) or str(record.id)
            result.append((record.id, name))
        return result

    def _normalize_identity_vals(self, vals):
        if not vals:
            return vals
        vals = dict(vals)
        if "cne" in vals and isinstance(vals.get("cne"), str):
            vals["cne"] = vals["cne"].strip().upper() or False
        if "cin" in vals and isinstance(vals.get("cin"), str):
            vals["cin"] = vals["cin"].strip().upper() or False
        if "num_dossier" in vals and isinstance(vals.get("num_dossier"), str):
            vals["num_dossier"] = vals["num_dossier"].strip() or False
        return vals

    def _apply_arabic_name_defaults(self, vals, existing_record=None):
        if vals.get("nom") and not vals.get("nom_ar"):
            current_nom_ar = existing_record.nom_ar if existing_record and len(existing_record) == 1 else False
            if not current_nom_ar:
                vals["nom_ar"] = transliterate_latin_name_to_arabic(vals["nom"])
        if vals.get("prenom") and not vals.get("prenom_ar"):
            current_prenom_ar = existing_record.prenom_ar if existing_record and len(existing_record) == 1 else False
            if not current_prenom_ar:
                vals["prenom_ar"] = transliterate_latin_name_to_arabic(vals["prenom"])
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        normalized_vals_list = []
        for vals in vals_list:
            vals = self._normalize_identity_vals(vals)
            vals = self._apply_arabic_name_defaults(vals)
            normalized_vals_list.append(vals)
        vals_list = normalized_vals_list
        return super().create(vals_list)

    _NAME_TO_DIPLOME = {
        "nom": "nom_fr",
        "prenom": "prenom_fr",
        "nom_ar": "nom_ar",
        "prenom_ar": "prenom_ar",
    }

    def write(self, vals):
        vals = self._normalize_identity_vals(vals)
        vals = self._apply_arabic_name_defaults(vals, existing_record=self)
        return super().write(vals)

    @api.onchange("nom", "prenom")
    def _onchange_arabic_name_suggestion(self):
        for record in self:
            if record.nom and not record.nom_ar:
                record.nom_ar = transliterate_latin_name_to_arabic(record.nom)
            if record.prenom and not record.prenom_ar:
                record.prenom_ar = transliterate_latin_name_to_arabic(record.prenom)

    # Informations personnelles
    num_dossier = fields.Char(string="N° Dossier")
    nom = fields.Char(string="Nom")
    prenom = fields.Char(string="Prénom")
    nom_ar = fields.Char(string="Nom (arabe)")
    prenom_ar = fields.Char(string="Prénom (arabe)")
    cne = fields.Char(string="CNE")
    cin = fields.Char(string="CIN")
    date_naissance = fields.Date(string="Date de naissance")
    lieu_naissance = fields.Char(string="Lieu de naissance")
    lieu_naissance_ar = fields.Char(string="Lieu de naissance (arabe)")
    telephone = fields.Char(string="Téléphone")
    email = fields.Char(string="Email")
    sexe = fields.Selection([
        ("masculin", "Masculin"),
        ("feminin", "Féminin"),
    ], string="Sexe")
    
    # Diplômes
    diplome_bac2 = fields.Char(string="Diplôme Bac+2")
    diplome_bac3 = fields.Char(string="Diplôme Bac+3")
    annee_obtention_bac = fields.Char(string="Année obtention Bac")
    annee_obtention_licence = fields.Char(string="Année obtention Licence")
    serie_bac = fields.Char(string="Série bac")
    mention_bac = fields.Char(string="Mention bac")
    bac_obtention = fields.Char(string="Bac obtention")
    
    # Moyennes semestres
    moy_semestre_1 = fields.Float(string="Moy. S1")
    moy_semestre_2 = fields.Float(string="Moy. S2")
    moy_semestre_3 = fields.Float(string="Moy. S3")
    moy_semestre_4 = fields.Float(string="Moy. S4")
    moy_semestre_5 = fields.Float(string="Moy. S5")
    moy_semestre_6 = fields.Float(string="Moy. S6")
    
    # Filière et parcours
    filiere = fields.Char(string="Filière")
    parcours = fields.Char(string="Parcours")
    groupe_etude = fields.Char(string="Groupe / Section")
    
    # Autres informations
    situation_pro = fields.Char(string="Situation professionnelle")
    handicap = fields.Char(string="Handicap")
    
    # Notes et décision
    note_dossier_1 = fields.Float(string="Note dossier 1/125")
    note_dossier_2 = fields.Float(string="Note dossier 2/125")
    motif = fields.Text(string="Motif")
    refus_type = fields.Selection(
        [
            ("dossier", "Dossier incomplet"),
            ("ecrit", "Concours écrit"),
            ("oral", "Concours oral"),
            ("admin", "Décision administrative"),
        ],
        string="Motif de refus",
        tracking=True,
    )

    score_merite = fields.Float(string="Score mérite", compute="_compute_score_merite", store=True)

    @api.depends("note_dossier_2")
    def _compute_score_merite(self):
        for record in self:
            record.score_merite = record.note_dossier_2 or 0.0

    dossier_complet = fields.Boolean(string="Dossier complet", default=False, tracking=True)
    dossier_incomplet = fields.Boolean(
        string="Dossier incomplet",
        compute="_compute_dossier_incomplet",
        inverse="_inverse_dossier_incomplet",
        store=True,
    )
    dossier_motif_incomplet = fields.Text(string="Motif dossier incomplet")

    dossier_status = fields.Selection(
        [("ok", "Dossier complet"), ("ko", "Dossier incomplet")],
        string="Dossier",
        compute="_compute_dossier_status",
        store=True,
        index=True,
    )

    @api.depends("dossier_complet")
    def _compute_dossier_incomplet(self):
        for record in self:
            record.dossier_incomplet = not bool(record.dossier_complet)

    def _inverse_dossier_incomplet(self):
        for record in self:
            record.dossier_complet = not bool(record.dossier_incomplet)

    @api.depends("dossier_complet")
    def _compute_dossier_status(self):
        for record in self:
            record.dossier_status = "ok" if record.dossier_complet else "ko"
    
    # Document PDF
    pdf_file = fields.Binary(string="Dossier PDF", attachment=True)
    pdf_filename = fields.Char(string="Nom du PDF")
    
    # État
    state = fields.Selection([
        ("candidat", "Candidat"),
        ("présélectionné", "Présélectionné"),
        ("sélectionné", "Sélectionné"),
        ("admis", "Admis"),
        ("attente", "Liste d'attente"),
        ("refusé", "Refusé"),
    ], string="État", default="candidat", tracking=True)

    valide_diplome = fields.Boolean(string="Validée", default=False, tracking=True)

    valide_diplome_status = fields.Selection(
        [("valide", "Diplôme validé"), ("non_valide", "Diplôme non validé")],
        string="Validation",
        compute="_compute_valide_diplome_status",
        store=True,
        index=True,
    )
    
    # Relations
    filiere_id = fields.Many2one("master.filiere", string="Filière Master", tracking=True)
    diplome_ids = fields.One2many("formation.diplome", "etudiant_id", string="Diplômes")
    diplome_count = fields.Integer(string="Nombre de diplômes", compute="_compute_diplome_stats")
    dca_diplome_count = fields.Integer(string="Nombre de diplômes DCA", compute="_compute_diplome_stats")
    dca_diplome_id = fields.Many2one("formation.diplome", string="Diplôme DCA", compute="_compute_dca_diplome_info")
    has_dca_diplome = fields.Boolean(string="A un diplôme DCA", compute="_compute_dca_diplome_info", search="_search_has_dca_diplome")

    temps_regime = fields.Selection(
        [
            ("normal", "Temps normal"),
            ("amenage", "Temps aménagé"),
        ],
        string="Régime",
        default="normal",
    )
    # Temps aménagé = payant (service économique), temps normal = non payant
    est_payant = fields.Boolean(string="Payant", compute="_compute_est_payant", store=True)

    @api.depends("temps_regime")
    def _compute_est_payant(self):
        for record in self:
            record.est_payant = record.temps_regime == "amenage"

    @api.depends("valide_diplome")
    def _compute_valide_diplome_status(self):
        for record in self:
            record.valide_diplome_status = "valide" if record.valide_diplome else "non_valide"

    @api.depends("diplome_ids", "diplome_ids.cycle")
    def _compute_diplome_stats(self):
        for record in self:
            record.diplome_count = len(record.diplome_ids)
            record.dca_diplome_count = len(record.diplome_ids.filtered(lambda d: d.cycle == "dca"))

    @api.depends("diplome_ids", "diplome_ids.cycle", "diplome_ids.annee_universitaire", "diplome_ids.filiere_id")
    def _compute_dca_diplome_info(self):
        target_year = self.env["formation.diplome"]._get_default_annee_universitaire()
        for record in self:
            dca_diplomes = record.diplome_ids.filtered(
                lambda d: d.cycle == "dca" and d.annee_universitaire == target_year
            )
            record.dca_diplome_id = dca_diplomes[:1].id if dca_diplomes else False
            record.has_dca_diplome = bool(dca_diplomes)

    def _get_dca_year_value(self):
        return self.env.context.get("dca_generation_annee_universitaire") or self.env["formation.diplome"]._get_default_annee_universitaire()

    def _get_dca_diplome_for_year(self, annee_universitaire=None):
        self.ensure_one()
        year_value = annee_universitaire or self._get_dca_year_value()
        diplomes = self.diplome_ids.filtered(lambda d: d.cycle == "dca" and d.annee_universitaire == year_value)
        return diplomes[:1]

    def _search_has_dca_diplome(self, operator, value):
        if operator not in ("=", "!="):
            raise NotImplementedError(_("Opérateur non supporté pour le filtre diplôme DCA."))

        year_value = self.env.context.get("dca_generation_annee_universitaire") or self.env["formation.diplome"]._get_default_annee_universitaire()
        diplome_domain = [
            ("cycle", "=", "dca"),
            ("annee_universitaire", "=", year_value),
            ("filiere_id.cycle", "=", "dca"),
        ]
        dca_candidates = self.env["formation.diplome"].search(diplome_domain).mapped("etudiant_id").ids
        has_diplome = bool(value)
        if operator == "!=":
            has_diplome = not has_diplome
        return [("id", "in" if has_diplome else "not in", dca_candidates)]

    def action_open_generate_diplomes_dca_wizard(self):
        ctx = dict(self.env.context or {})
        ctx.update({
            "active_model": self._name,
            "active_ids": self.ids or ctx.get("active_ids") or [],
        })
        return {
            "type": "ir.actions.act_window",
            "res_model": "master.candidaliste.generate.diplomes.wizard",
            "view_mode": "form",
            "target": "new",
            "context": ctx,
        }

    _STATE_MAIL_TEMPLATES = {
        "présélectionné": "gestion_des_masters.mail_template_candidaliste_preselectionne",
        "sélectionné": "gestion_des_masters.mail_template_candidaliste_selectionne",
        "admis": "gestion_des_masters.mail_template_candidaliste_admis",
        "attente": "gestion_des_masters.mail_template_candidaliste_attente",
        "refusé": "gestion_des_masters.mail_template_candidaliste_refuse",
    }

    def _action_set_state(self, new_state):
        for record in self:
            if record.state != new_state:
                record.state = new_state
        return True

    def action_set_state_candidat(self):
        return self._action_set_state("candidat")

    def action_set_state_preselectionne(self):
        return self._action_set_state("présélectionné")

    def action_set_state_selectionne(self):
        return self._action_set_state("sélectionné")

    def action_set_state_admis(self):
        return self._action_set_state("admis")

    def action_set_state_attente(self):
        return self._action_set_state("attente")

    def action_set_state_refuse(self):
        ctx = dict(self.env.context or {})
        ctx.update({
            'active_model': self._name,
            'active_ids': self.ids,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'master.candidaliste.refus.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': ctx,
        }

    def action_toggle_valide_diplome(self):
        for record in self:
            record.valide_diplome = not bool(record.valide_diplome)
            if record.valide_diplome:
                record.message_post(body=_("Diplôme marqué comme <b>validé</b>"))
            else:
                record.message_post(body=_("Validation du diplôme <b>annulée</b>"))
        return True

    def action_toggle_dossier_complet(self):
        for record in self:
            new_value = not bool(record.dossier_complet)
            if not new_value:
                return record.action_open_dossier_incomplet_wizard()
            vals = {"dossier_complet": True, "dossier_motif_incomplet": False}
            record.write(vals)
            record.message_post(body=_("Dossier marqué comme <b>complet</b>"))
        return True

    def write(self, vals):
        old_states = {}
        if "state" in vals:
            for record in self:
                old_states[record.id] = record.state
        res = super().write(vals)
        if not self.env.context.get("skip_name_sync"):
            diplome_vals = {d: vals[c] for c, d in self._NAME_TO_DIPLOME.items() if c in vals}
            if diplome_vals:
                diplomes = self.env["formation.diplome"].sudo().search([("etudiant_id", "in", self.ids)])
                if diplomes:
                    diplomes.with_context(skip_name_sync=True).write(diplome_vals)
        if "state" in vals:
            new_state = vals["state"]
            for record in self:
                old_state = old_states.get(record.id, record.state)
                if old_state != new_state:
                    old_label = _STATE_LABELS.get(old_state, old_state)
                    new_label = _STATE_LABELS.get(new_state, new_state)
                    extra_note = ""
                    if new_state == "refusé":
                        refus_key = vals.get("refus_type") or record.refus_type
                        refus_label = _REFUS_LABELS.get(refus_key, refus_key)
                        if refus_label:
                            extra_note = _("<br/>Motif : <b>%s</b>") % refus_label
                    record.message_post(
                        body=_("Transition d'état : <b>%s</b> → <b>%s</b>%s") % (old_label, new_label, extra_note),
                    )
                    template_xmlid = self._STATE_MAIL_TEMPLATES.get(new_state)
                    if template_xmlid and record.email:
                        try:
                            template = self.env.ref(template_xmlid, raise_if_not_found=True)
                            template.send_mail(record.id, force_send=False)
                        except Exception:
                            pass
        return res

    @api.constrains("state", "refus_type", "filiere_id", "valide_diplome", "dossier_complet")
    def _check_workflow_requirements(self):
        for record in self:
            if record.state != "candidat" and not record.filiere_id:
                raise ValidationError("La filière est obligatoire pour cet état.")
            if record.state == "refusé" and not record.refus_type:
                raise ValidationError("Un motif de refus est obligatoire pour un candidat refusé.")
            if record.state == "admis":
                if not record.valide_diplome:
                    raise ValidationError("Le diplôme doit être validé pour passer à l'état Admis.")
                if not record.dossier_complet:
                    raise ValidationError("Le dossier doit être complet pour passer à l'état Admis.")

    def action_open_dossier_wizard(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": "master.candidaliste.dossier.wizard",
            "view_mode": "form",
            "target": "new",
            "context": dict(self.env.context or {}),
        }

    def action_open_dossier_incomplet_wizard(self):
        ctx = dict(self.env.context or {})
        ctx.update({"default_dossier_incomplet": True})
        return {
            "type": "ir.actions.act_window",
            "res_model": "master.candidaliste.dossier.wizard",
            "view_mode": "form",
            "target": "new",
            "context": ctx,
        }

    def action_mark_dossier_complet(self):
        ctx = self.env.context or {}
        records = self
        if not records:
            active_domain = ctx.get("active_domain")
            active_ids = ctx.get("active_ids") or []
            if active_domain:
                records = self.search(active_domain)
            elif active_ids:
                records = self.browse(active_ids).exists()

        if records:
            records.write({"dossier_complet": True, "dossier_motif_incomplet": False})
        return True

    def action_mark_all_dossier_complet(self):
        ctx = self.env.context or {}
        active_domain = ctx.get("active_domain")
        domain = active_domain or []
        records = self.search(domain)
        if records:
            records.write({"dossier_complet": True, "dossier_motif_incomplet": False})
        return True

    def action_open_top_ecrit_wizard(self):
        ctx = dict(self.env.context or {})
        ctx.update({"default_stage": "ecrit", "default_nb": 500})
        return {
            "type": "ir.actions.act_window",
            "res_model": "master.candidaliste.top.wizard",
            "view_mode": "form",
            "target": "new",
            "context": ctx,
        }

    def action_open_top_oral_wizard(self):
        ctx = dict(self.env.context or {})
        ctx.update({"default_stage": "oral"})
        return {
            "type": "ir.actions.act_window",
            "res_model": "master.candidaliste.top.wizard",
            "view_mode": "form",
            "target": "new",
            "context": ctx,
        }

    def action_open_admission_wizard(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": "master.candidaliste.admission.wizard",
            "view_mode": "form",
            "target": "new",
            "context": dict(self.env.context or {}),
        }

    def action_open_print_wizard(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": "master.candidaliste.print.wizard",
            "view_mode": "form",
            "target": "new",
            "context": dict(self.env.context or {}),
        }

    def _get_records_from_context(self):
        ctx = self.env.context or {}
        active_ids = ctx.get("active_ids") or []
        if active_ids:
            records = self.browse(active_ids).exists()
            if records:
                return records

        active_domain = ctx.get("active_domain")
        if active_domain:
            records = self.search(active_domain)
            if records:
                return records

        return self

    def _print_records_from_domain(self, domain, order):
        records = self.env["master.candidaliste"].search(domain, order=order)
        return records

    def _get_print_order(self, ordering):
        if ordering == "alpha":
            return "nom, prenom, num_dossier"
        return "score_merite desc, nom, prenom, num_dossier"

    def _get_active_domain(self):
        ctx = self.env.context or {}
        return list(ctx.get("active_domain") or [])

    def action_print_total_list(self):
        domain = self._get_active_domain()
        order = self._get_print_order("merite")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste").report_action(records)

    def action_print_total_list_alpha(self):
        domain = self._get_active_domain()
        order = self._get_print_order("alpha")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste").report_action(records)

    def action_print_preselection_list(self):
        domain = self._get_active_domain()
        domain.append(("state", "=", "présélectionné"))
        order = self._get_print_order("merite")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste_preselection").report_action(records)

    def action_print_preselection_list_alpha(self):
        domain = self._get_active_domain()
        domain.append(("state", "=", "présélectionné"))
        order = self._get_print_order("alpha")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste_preselection").report_action(records)

    def action_print_selection_list(self):
        domain = self._get_active_domain()
        domain.append(("state", "=", "sélectionné"))
        order = self._get_print_order("merite")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste_selection").report_action(records)

    def action_print_selection_list_alpha(self):
        domain = self._get_active_domain()
        domain.append(("state", "=", "sélectionné"))
        order = self._get_print_order("alpha")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste_selection").report_action(records)

    def action_print_admis_list(self):
        domain = self._get_active_domain()
        domain.append(("state", "=", "admis"))
        order = self._get_print_order("merite")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste_admis").report_action(records)

    def action_print_admis_list_alpha(self):
        domain = self._get_active_domain()
        domain.append(("state", "=", "admis"))
        order = self._get_print_order("alpha")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste_admis").report_action(records)

    def action_print_attente_list(self):
        domain = self._get_active_domain()
        domain.append(("state", "=", "attente"))
        order = self._get_print_order("merite")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste_attente").report_action(records)

    def action_print_attente_list_alpha(self):
        domain = self._get_active_domain()
        domain.append(("state", "=", "attente"))
        order = self._get_print_order("alpha")
        records = self._print_records_from_domain(domain, order)
        return self.env.ref("gestion_des_masters.action_report_candidaliste_attente").report_action(records)
