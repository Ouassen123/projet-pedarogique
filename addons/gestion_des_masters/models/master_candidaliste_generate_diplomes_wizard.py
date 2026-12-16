from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MasterCandidalisteGenerateDiplomesLine(models.TransientModel):
    _name = "master.candidaliste.generate.diplomes.line"
    _description = "Ligne de génération des diplômes DCA"
    _order = "id desc"

    wizard_id = fields.Many2one(
        "master.candidaliste.generate.diplomes.wizard",
        string="Assistant",
        required=True,
        ondelete="cascade",
    )
    candidate_id = fields.Many2one("master.candidaliste", string="Candidat", required=True)
    diplome_id = fields.Many2one("formation.diplome", string="Diplôme créé / trouvé")
    state = fields.Selection(
        [
            ("created", "Créé"),
            ("existing", "Déjà existant"),
            ("ignored", "Ignoré"),
            ("error", "Erreur"),
        ],
        string="Résultat",
        required=True,
    )
    reason = fields.Char(string="Raison")
    recommendation = fields.Char(string="Action recommandée")
    candidate_name = fields.Char(related="candidate_id.name", string="Libellé", readonly=True)
    cne = fields.Char(related="candidate_id.cne", string="CNE", readonly=True)
    cin = fields.Char(related="candidate_id.cin", string="CIN", readonly=True)


class MasterCandidalisteGenerateDiplomesWizard(models.TransientModel):
    _name = "master.candidaliste.generate.diplomes.wizard"
    _description = "Génération massive des diplômes DCA"

    annee_id = fields.Many2one(
        "master.annee",
        string="Année universitaire",
        required=True,
        default=lambda self: self._default_annee_id(),
    )
    selected_count = fields.Integer(string="Sélectionnés", readonly=True)
    created_count = fields.Integer(string="Créés", readonly=True)
    existing_count = fields.Integer(string="Déjà existants", readonly=True)
    ignored_count = fields.Integer(string="Ignorés", readonly=True)
    error_count = fields.Integer(string="Erreurs", readonly=True)
    line_ids = fields.One2many(
        "master.candidaliste.generate.diplomes.line",
        "wizard_id",
        string="Détail",
        readonly=True,
    )

    @api.model
    def _default_annee_id(self):
        today = fields.Date.context_today(self)
        year = self.env["master.annee"].search([
            ("annee", "<=", today),
        ], order="annee desc", limit=1)
        if year:
            return year.id
        year = self.env["master.annee"].search([], order="annee desc", limit=1)
        return year.id if year else False

    def _get_target_annee_universitaire(self):
        self.ensure_one()
        if self.annee_id and self.annee_id.annee:
            year = self.annee_id.annee.year
            return f"{year}/{year + 1}"
        return self.env["formation.diplome"]._get_default_annee_universitaire()

    def _get_selected_candidates(self):
        self.ensure_one()
        ctx = self.env.context or {}
        active_ids = ctx.get("active_ids") or []
        active_domain = ctx.get("active_domain") or []

        if active_ids:
            return self.env["master.candidaliste"].browse(active_ids).exists()
        if active_domain:
            return self.env["master.candidaliste"].search(active_domain)
        return self.env["master.candidaliste"]

    def _build_existing_index(self, candidates, year_value):
        Diplome = self.env["formation.diplome"]
        existing = Diplome.search([
            ("etudiant_id", "in", candidates.ids),
            ("cycle", "=", "dca"),
            ("annee_universitaire", "=", year_value),
            ("filiere_id.cycle", "=", "dca"),
        ])
        index = {}
        for diplome in existing:
            key = (diplome.etudiant_id.id, diplome.filiere_id.id, diplome.cycle, diplome.annee_universitaire)
            index[key] = diplome
        return index

    def _candidate_identity_ok(self, candidate):
        missing = []
        if not candidate.nom:
            missing.append(_("nom"))
        if not candidate.prenom:
            missing.append(_("prénom"))
        if not candidate.cne and not candidate.cin:
            missing.append(_("CNE/CIN"))
        return missing

    def _candidate_error(self, candidate, reason, recommendation):
        return {
            "wizard_id": self.id,
            "candidate_id": candidate.id,
            "state": "error",
            "reason": reason,
            "recommendation": recommendation,
        }

    def _candidate_ignored(self, candidate, reason, recommendation):
        return {
            "wizard_id": self.id,
            "candidate_id": candidate.id,
            "state": "ignored",
            "reason": reason,
            "recommendation": recommendation,
        }

    def action_apply(self):
        self.ensure_one()
        candidates = self._get_selected_candidates()
        if not candidates:
            raise ValidationError(_("Sélectionnez au moins un candidat DCA."))

        year_value = self._get_target_annee_universitaire()
        existing_index = self._build_existing_index(candidates, year_value)
        today = fields.Date.context_today(self)

        line_vals = []
        created = existing = ignored = errors = 0

        # Process selected records one by one, but keep the batch alive using savepoints.
        for candidate in candidates.sorted(lambda r: ((r.nom or ""), (r.prenom or ""), r.id)):
            if not candidate.filiere_id:
                ignored += 1
                line_vals.append(self._candidate_ignored(
                    candidate,
                    _("Filière manquante"),
                    _("Renseigner la filière du candidat."),
                ))
                continue

            if candidate.filiere_id.cycle != "dca":
                ignored += 1
                line_vals.append(self._candidate_ignored(
                    candidate,
                    _("Filière non DCA"),
                    _("Retirer ce candidat de la génération DCA."),
                ))
                continue

            if candidate.state != "admis":
                ignored += 1
                line_vals.append(self._candidate_ignored(
                    candidate,
                    _("Candidat non admis"),
                    _("Passer le candidat à l'état Admis."),
                ))
                continue

            if not candidate.valide_diplome:
                ignored += 1
                line_vals.append(self._candidate_ignored(
                    candidate,
                    _("Diplôme non validé"),
                    _("Valider le diplôme du candidat."),
                ))
                continue

            if not candidate.dossier_complet:
                ignored += 1
                line_vals.append(self._candidate_ignored(
                    candidate,
                    _("Dossier incomplet"),
                    _("Compléter le dossier avant génération."),
                ))
                continue

            missing_identity = self._candidate_identity_ok(candidate)
            if missing_identity:
                ignored += 1
                line_vals.append(self._candidate_ignored(
                    candidate,
                    _("Informations obligatoires manquantes : %s") % ", ".join(missing_identity),
                    _("Compléter les informations d'identité obligatoires."),
                ))
                continue

            key = (candidate.id, candidate.filiere_id.id, "dca", year_value)
            existing_diplome = existing_index.get(key)
            if existing_diplome:
                existing += 1
                line_vals.append({
                    "wizard_id": self.id,
                    "candidate_id": candidate.id,
                    "diplome_id": existing_diplome.id,
                    "state": "existing",
                    "reason": _("Diplôme déjà existant"),
                    "recommendation": _("Ne rien créer ; utiliser le diplôme existant."),
                })
                continue

            try:
                with self.env.cr.savepoint():
                    create_vals = {
                        "etudiant_id": candidate.id,
                        "filiere_id": candidate.filiere_id.id,
                        "cycle": "dca",
                        "annee_universitaire": year_value,
                        "date_delivrance": today,
                        "filiere_ar": candidate.filiere_id.nom_filiere_ar or False,
                    }
                    if candidate.nom:
                        create_vals["nom_fr"] = candidate.nom
                    if candidate.prenom:
                        create_vals["prenom_fr"] = candidate.prenom
                    if "nom_ar" in candidate._fields and candidate.nom_ar:
                        create_vals["nom_ar"] = candidate.nom_ar
                    if "prenom_ar" in candidate._fields and candidate.prenom_ar:
                        create_vals["prenom_ar"] = candidate.prenom_ar
                    diplome = self.env["formation.diplome"].create(create_vals)
                existing_index[key] = diplome
                created += 1
                line_vals.append({
                    "wizard_id": self.id,
                    "candidate_id": candidate.id,
                    "diplome_id": diplome.id,
                    "state": "created",
                    "reason": _("Diplôme créé avec succès"),
                    "recommendation": _("Aucune action supplémentaire."),
                })
            except ValidationError as exc:
                errors += 1
                line_vals.append(self._candidate_error(
                    candidate,
                    str(exc),
                    _("Corriger les données du candidat puis relancer."),
                ))
            except Exception as exc:  # pragma: no cover - defensive
                errors += 1
                line_vals.append(self._candidate_error(
                    candidate,
                    str(exc),
                    _("Corriger l'erreur technique puis relancer."),
                ))

        self.write({
            "selected_count": len(candidates),
            "created_count": created,
            "existing_count": existing,
            "ignored_count": ignored,
            "error_count": errors,
            "line_ids": [(5, 0, 0)] + [(0, 0, vals) for vals in line_vals],
        })

        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "view_mode": "form",
            "res_id": self.id,
            "target": "new",
            "context": dict(self.env.context or {}),
        }
