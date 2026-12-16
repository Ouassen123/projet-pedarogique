# -*- coding: utf-8 -*-
from datetime import date, timedelta
from urllib.parse import quote_plus

from odoo import fields, models, api


class MasterEmploiTempsWeekly(models.TransientModel):
    _name = "master.emploi.temps.weekly"
    _description = "Vue grille hebdomadaire"

    week_start = fields.Date(
        string="Début de semaine",
        required=True,
        default=lambda self: self._default_week_start(),
    )
    filiere_id = fields.Many2one("master.filiere", string="Filière")
    enseignant_id = fields.Many2one("master.enseignant", string="Enseignant")
    salle_id = fields.Many2one("master.salle", string="Salle")
    regime_filter = fields.Selection(
        [
            ("all", "Voir tous"),
            ("normal", "Temps normal"),
            ("amenage", "Temps aménagé"),
        ],
        string="Régime",
        default="all",
    )

    domaine_filter = fields.Selection(
        [("all", "Tous les domaines"), ("droit", "Droit"), ("economie", "Économie et gestion")],
        string="Domaine",
        default="all",
    )

    week_label = fields.Char(string="Semaine", compute="_compute_week_label")
    grid_data = fields.Html(string="Grille", compute="_compute_grid_data", sanitize=False)
    available_enseignant_ids = fields.Many2many(
        "master.enseignant",
        compute="_compute_available_enseignant_ids",
        string="Enseignants de la filière",
    )

    @api.depends("filiere_id")
    def _compute_available_enseignant_ids(self):
        """Enseignants ayant des séances dans la filière choisie (tous si aucune)."""
        ET = self.env["master.emploi.temps"]
        for rec in self:
            domain = [("filiere_id", "=", rec.filiere_id.id)] if rec.filiere_id else []
            rec.available_enseignant_ids = ET.search(domain).mapped("enseignant_id")

    @api.onchange("filiere_id")
    def _onchange_filiere_id(self):
        """Ne propose que les enseignants qui ont des séances dans la filière choisie."""
        if not self.filiere_id:
            return {"domain": {"enseignant_id": []}}
        teacher_ids = self.env["master.emploi.temps"].search(
            [("filiere_id", "=", self.filiere_id.id)]
        ).mapped("enseignant_id").ids
        if self.enseignant_id and self.enseignant_id.id not in teacher_ids:
            self.enseignant_id = False
        return {"domain": {"enseignant_id": [("id", "in", teacher_ids)]}}

    @api.onchange("domaine_filter")
    def _onchange_domaine_filter(self):
        """Limite la liste des filières au domaine choisi et enlève
        une filière sélectionnée qui n'appartient pas à ce domaine."""
        if self.domaine_filter in ("droit", "economie"):
            if self.filiere_id and self.filiere_id.domaine != self.domaine_filter:
                self.filiere_id = False
            return {"domain": {"filiere_id": [("domaine", "=", self.domaine_filter)]}}
        return {"domain": {"filiere_id": []}}

    @api.model
    def _default_week_start(self):
        today = date.today()
        return today - timedelta(days=today.weekday())

    @api.depends("week_start")
    def _compute_week_label(self):
        for rec in self:
            if rec.week_start:
                end = rec.week_start + timedelta(days=5)
                rec.week_label = f"{rec.week_start.strftime('%d/%m/%Y')} - {end.strftime('%d/%m/%Y')}"
            else:
                rec.week_label = ""

    def _get_sessions(self):
        self.ensure_one()
        domain = [
            ("date", ">=", self.week_start),
            ("date", "<=", self.week_start + timedelta(days=6)),
            ("state", "!=", "annule"),
        ]
        if self.filiere_id:
            domain.append(("filiere_id", "=", self.filiere_id.id))
        if self.enseignant_id:
            domain.append(("enseignant_id", "=", self.enseignant_id.id))
        if self.salle_id:
            domain.append(("salle_id", "=", self.salle_id.id))
        if self.regime_filter in ("normal", "amenage"):
            domain.append(("temps_regime", "=", self.regime_filter))
        if self.domaine_filter in ("droit", "economie"):
            domain.append(("filiere_id.domaine", "=", self.domaine_filter))
        return self.env["master.emploi.temps"].search(domain)

    def _build_form_url(self, session=None, date_value=None, heure_debut=None, heure_fin=None, day_label=None):
        self.ensure_one()
        action = self.env.ref("gestion_des_masters.action_master_emploi_temps", raise_if_not_found=False)
        action_id = action.id if action else ""
        if session:
            return f"/web#id={session.id}&model=master.emploi.temps&view_type=form&action={action_id}"
        context = {
            "default_weekly_context": True,
        }
        if date_value:
            context["default_date"] = date_value.isoformat()
        if heure_debut is not None:
            context["default_heure_debut"] = heure_debut
        if heure_fin is not None:
            context["default_heure_fin"] = heure_fin
        if self.filiere_id:
            context["default_filiere_id"] = self.filiere_id.id
        if self.enseignant_id:
            context["default_enseignant_id"] = self.enseignant_id.id
        if self.salle_id:
            context["default_salle_id"] = self.salle_id.id
        if self.regime_filter in ("normal", "amenage"):
            context["default_temps_regime"] = self.regime_filter
        if day_label:
            context["default_week_day_label"] = day_label
        return f"/web#action={action_id}&model=master.emploi.temps&view_type=form&context={quote_plus(str(context))}"

    @api.depends("week_start", "filiere_id", "enseignant_id", "salle_id", "regime_filter", "domaine_filter")
    def _compute_grid_data(self):
        days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"]
        time_slots = []
        for h in range(8, 22):
            time_slots.append((float(h), float(h + 1)))

        type_colors = {
            "cours": "#3b82f6",
            "td": "#22c55e",
            "tp": "#f59e0b",
            "evaluation": "#ef4444",
        }
        type_labels = {
            "cours": "Cours",
            "td": "TD",
            "tp": "TP",
            "evaluation": "Éval",
        }

        for rec in self:
            if not rec.week_start:
                rec.grid_data = ""
                continue

            sessions = rec._get_sessions()
            grid = {}
            for s in sessions:
                if s.date.weekday() > 5:
                    continue
                day_idx = s.date.weekday()
                start_h = int(s.heure_debut)
                end_h = int(s.heure_fin) + (1 if s.heure_fin % 1 > 0 else 0)
                for h in range(start_h, end_h):
                    if 8 <= h <= 21:
                        grid.setdefault((day_idx, float(h)), []).append(s)

            # occupations récurrentes des licences (mêmes créneaux chaque semaine)
            occ_grid = {}
            occ_domain = []
            if rec.salle_id:
                occ_domain.append(("salle_id", "=", rec.salle_id.id))
            for o in rec.env["master.salle.occupation"].sudo().search(occ_domain):
                day_idx = int(o.jour_semaine)
                start_h = int(o.heure_debut)
                end_h = int(o.heure_fin) + (1 if o.heure_fin % 1 > 0 else 0)
                for h in range(start_h, end_h):
                    if 8 <= h <= 21:
                        occ_grid.setdefault((day_idx, float(h)), []).append(o)

            html_parts = ['<table class="o_timetable_grid table table-bordered">']
            html_parts.append('<thead><tr><th style="min-width:80px;">Horaire</th>')
            for d in days:
                d_date = rec.week_start + timedelta(days=days.index(d))
                html_parts.append(
                    f'<th style="min-width:140px;">{d}<br/>'
                    f'<small class="text-muted">{d_date.strftime("%d/%m")}</small></th>'
                )
            html_parts.append('</tr></thead><tbody>')

            for slot_start, slot_end in time_slots:
                label = f"{int(slot_start):02d}:00 - {int(slot_end):02d}:00"
                html_parts.append(f'<tr><td class="o_timetable_slot"><strong>{label}</strong></td>')
                for day_idx in range(6):
                    current_date = rec.week_start + timedelta(days=day_idx)
                    cell_sessions = grid.get((day_idx, slot_start), [])
                    cell_occs = occ_grid.get((day_idx, slot_start), [])
                    if cell_sessions or cell_occs:
                        cells_html = []
                        for s in cell_sessions:
                            color = type_colors.get(s.type_seance, "#6b7280")
                            type_label = type_labels.get(s.type_seance, "")
                            teacher = f"{s.enseignant_prenom or ''} {s.enseignant_nom or ''}".strip()
                            room = f" - {s.salle_nom}" if s.salle_nom else ""
                            regime_badge = " <span style=\"font-weight:700;color:#b45309;\">★</span>" if s.temps_regime == "amenage" else ""
                            regime_style = "border:1px solid #d97706;background:#fff7ed;" if s.temps_regime == "amenage" else ""
                            if s.est_fixe:
                                regime_badge += " <span style=\"font-weight:700;color:#374151;\">🔒 fixe</span>"
                            if s.en_conflit:
                                regime_style = "border:2px solid #dc2626;"
                                regime_badge += " <span style=\"font-weight:700;color:#dc2626;\">⚠ conflit</span>"
                            link = rec._build_form_url(session=s)
                            cells_html.append(
                                f'<a href="{link}" style="text-decoration:none;color:inherit;">'
                                f'<div class="o_timetable_card" style="border-left:4px solid {color};{regime_style}'
                                f'background:{color}15;padding:4px 8px;margin:2px 0;border-radius:4px;cursor:pointer;">'
                                f'<div style="font-weight:600;font-size:12px;">{s.module_nom or ""}{regime_badge}</div>'
                                f'<div style="font-size:11px;color:#555;">{teacher}{room}</div>'
                                f'<div style="font-size:10px;color:{color};font-weight:600;">[{type_label}]</div>'
                                f'</div></a>'
                            )
                        for o in cell_occs:
                            occ_label = f"{o.programme or ''}{' (' + o.groupe + ')' if o.groupe else ''}"
                            occ_time = f"{int(o.heure_debut):02d}:{round((o.heure_debut % 1) * 60):02d}-{int(o.heure_fin):02d}:{round((o.heure_fin % 1) * 60):02d}"
                            cells_html.append(
                                f'<div class="o_timetable_card" style="border-left:4px solid #9ca3af;'
                                f'background:#f3f4f6;padding:4px 8px;margin:2px 0;border-radius:4px;opacity:0.85;">'
                                f'<div style="font-weight:600;font-size:11px;color:#4b5563;">Licence — {occ_label}</div>'
                                f'<div style="font-size:11px;color:#6b7280;">{o.professeur or ""} — {o.salle_id.nom or ""}</div>'
                                f'<div style="font-size:10px;color:#9ca3af;font-weight:600;">[{occ_time}]</div>'
                                f'</div>'
                            )
                        html_parts.append(f'<td>{"".join(cells_html)}</td>')
                    else:
                        create_link = rec._build_form_url(
                            date_value=current_date,
                            heure_debut=slot_start,
                            heure_fin=slot_end,
                            day_label=days[day_idx],
                        )
                        html_parts.append(
                            f'<td style="background:#f9fafb;vertical-align:top;min-width:150px;">'
                            f'<a href="{create_link}" style="display:block;min-height:54px;text-decoration:none;color:#6b7280;'
                            f'border:1px dashed #d1d5db;border-radius:6px;padding:8px;">'
                            f'<div style="font-size:11px;">+ Ajouter</div>'
                            f'</a></td>'
                        )
                html_parts.append('</tr>')
            html_parts.append('</tbody></table>')

            count = len(sessions)
            html_parts.append(
                f'<div class="alert alert-info mt-2"><strong>{count}</strong> séance(s) pour la semaine du {rec.week_label}</div>'
            )

            rec.grid_data = "".join(html_parts)

    def _weekly_pdf_header_data_uri(self):
        """En-tête officiel FSJPT (extrait d'un PDF du site) embarqué en base64,
        car wkhtmltopdf ne peut pas charger les chemins /web/... locaux."""
        import base64
        from odoo.tools.misc import file_path

        try:
            with open(file_path("gestion_des_masters/static/src/img/entete_emploi_ar.png"), "rb") as f:
                return "data:image/png;base64," + base64.b64encode(f.read()).decode()
        except OSError:
            return ""

    def _weekly_pdf_pages(self):
        """Stránky pre PDF vo formáte webu FSJPT («برنامج توزيع الحصص»):
        jedna strana = filière × semester × režim, riadky v arabčine."""
        self.ensure_one()
        days_ar = {0: "الإثنين", 1: "الثلاثاء", 2: "الأربعاء", 3: "الخميس", 4: "الجمعة", 5: "السبت", 6: "الأحد"}
        sem_ar = {"S1": "الأول", "S2": "الثاني", "S3": "الثالث", "S4": "الرابع"}

        def hhmm(v):
            h = int(v)
            return f"{h:02d}:{round((v - h) * 60):02d}"

        def room_ar(s):
            name = (s.salle_nom or "").strip()
            num = "".join(ch for ch in name if ch.isdigit())
            if "Siège" in name:
                return "المقر + الملحقة"
            if "Annexe" in name:
                return ("الملحقة " + num).strip()
            if s.salle_type == "amphi":
                return ("المدرج " + num).strip()
            return ("القاعة " + num).strip()

        buckets = {}
        for s in self._get_sessions():
            sem = s.semestre_id.code_semestre or ""
            regimes = ["normal", "amenage"] if s.temps_regime == "les_deux" else [s.temps_regime or "normal"]
            for reg in regimes:
                key = (s.filiere_id.id, sem, reg)
                buckets.setdefault(key, {"fil": s.filiere_id, "sem": sem, "reg": reg, "rows": []})["rows"].append(s)

        pages = []
        for key in sorted(buckets, key=lambda k: (k[0], k[1], 0 if k[2] == "normal" else 1)):
            b = buckets[key]
            fil = b["fil"]
            year = ""
            for s in b["rows"]:
                if s.annee_id:
                    year = s.annee_id.display_name
                    break
            if not year and self.week_start:
                y = self.week_start.year
                year = f"{y}/{y + 1}" if self.week_start.month >= 9 else f"{y - 1}/{y}"
            master = fil.nom_filiere_ar or fil.nom_filiere_fr or ""
            if b["reg"] == "amenage":
                master += " (زمن ميسّر)"
            resp = fil.responsable_id
            coordinator = f"{resp.prenom or ''} {resp.nom or ''}".strip() if resp else ""
            rows = [
                {
                    "module": s.module_id.nom_module_ar or s.module_nom or "",
                    "teacher": f"{s.enseignant_effectif_prenom or s.enseignant_prenom or ''} {s.enseignant_effectif_nom or s.enseignant_nom or ''}".strip(),
                    "day": days_ar.get(s.date.weekday(), ""),
                    "time": f"{hhmm(s.heure_debut)} - {hhmm(s.heure_fin)}",
                    "room": room_ar(s),
                }
                for s in sorted(b["rows"], key=lambda x: (x.date.weekday(), x.heure_debut))
            ]
            pages.append({
                "master": master,
                "semester": sem_ar.get(b["sem"], b["sem"]),
                "year": year,
                "coordinator": coordinator,
                "rows": rows,
            })
        return pages

    def action_print_pdf(self):
        self.ensure_one()
        action = self.env.ref("gestion_des_masters.action_report_emploi_weekly")
        return action.report_action(self)

    def action_deplacer_seance(self):
        """Ouvre l'assistant « Déplacer une séance » pour la semaine affichée."""
        self.ensure_one()
        wizard = self.env["master.emploi.temps.deplacer.wizard"].create({
            "week_start": self.week_start,
            "filiere_id": self.filiere_id.id,
        })
        return {
            "type": "ir.actions.act_window",
            "name": "Déplacer une séance",
            "res_model": "master.emploi.temps.deplacer.wizard",
            "res_id": wizard.id,
            "view_mode": "form",
            "target": "new",
        }

    def action_prev_week(self):
        self.ensure_one()
        self.week_start = self.week_start - timedelta(days=7)
        return self._reopen()

    def action_next_week(self):
        self.ensure_one()
        self.week_start = self.week_start + timedelta(days=7)
        return self._reopen()

    def action_today(self):
        self.ensure_one()
        today = date.today()
        self.week_start = today - timedelta(days=today.weekday())
        return self._reopen()

    def action_apply_filters(self):
        self.ensure_one()
        return self._reopen()

    def _reopen(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Planning hebdomadaire",
            "res_model": "master.emploi.temps.weekly",
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }
