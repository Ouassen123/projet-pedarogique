from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MasterDiplomeMassprintWizard(models.TransientModel):
    """Impression en masse des diplômes : l'utilisateur choisit lui-même
    les étudiants, génère/relie les diplômes, prévisualise et modifie
    chacun avant de lancer l'impression de la sélection."""
    _name = "master.diplome.massprint.wizard"
    _description = "Impression en masse des diplômes"

    cycle = fields.Selection(
        [
            ("dca", "DCA (Bac+3)"),
            ("dcess", "DCESS (Bac+5)"),
            ("master", "Master"),
        ],
        string="Cycle",
        default="dca",
        required=True,
    )
    annee_universitaire = fields.Char(
        string="Année universitaire",
        default=lambda self: self.env["formation.diplome"]._get_default_annee_universitaire(),
        required=True,
    )
    date_delivrance = fields.Date(
        string="Date de délivrance (le...)",
        default=fields.Date.context_today,
        required=True,
    )
    accreditation_numero = fields.Char(
        string="N° d'accréditation",
        default="302/25",
        help="Reporté sur tous les diplômes générés.",
    )
    date_conseil_universite = fields.Date(
        string="Conseil de l'université réuni le",
        default="2025-07-28",
        help="Reporté sur tous les diplômes générés.",
    )
    date_jury = fields.Date(
        string="PV du jury du",
        default="2026-09-30",
        help="Reporté sur tous les diplômes générés.",
    )
    mention = fields.Selection(
        [
            ("passable", "Passable / مقبول"),
            ("assez_bien", "Assez bien / مستحسن"),
            ("bien", "Bien / جيد"),
            ("tres_bien", "Très bien / جيد جدا"),
        ],
        string="Mention",
        help="Reportée sur tous les diplômes générés.",
    )
    lieu_signature = fields.Char(
        string="Fait à",
        default="Tanger",
        help="Traduit automatiquement en arabe sur le diplôme.",
    )

    filiere_helper_id = fields.Many2one(
        "master.filiere",
        string="Charger une filière",
        help="Choisir une filière puis cliquer sur 'Ajouter tous ses étudiants'.",
    )

    candidate_ids = fields.Many2many(
        "master.candidaliste",
        "master_diplome_massprint_candidat_rel",
        "wizard_id",
        "candidat_id",
        string="Étudiants sélectionnés",
    )

    line_ids = fields.One2many(
        "master.diplome.massprint.wizard.line",
        "wizard_id",
        string="Diplômes",
    )

    nb_selection = fields.Integer(string="Sélectionnés", compute="_compute_stats")
    nb_crees = fields.Integer(string="Créés", compute="_compute_stats")
    nb_existants = fields.Integer(string="Existants", compute="_compute_stats")
    nb_erreurs = fields.Integer(string="Erreurs", compute="_compute_stats")
    nb_a_imprimer = fields.Integer(string="À imprimer", compute="_compute_stats")

    @api.depends(
        "candidate_ids", "line_ids.statut", "line_ids.diplome_id", "line_ids.a_imprimer"
    )
    def _compute_stats(self):
        for wizard in self:
            wizard.nb_selection = len(wizard.candidate_ids)
            wizard.nb_crees = len(wizard.line_ids.filtered(lambda l: l.statut == "cree"))
            wizard.nb_existants = len(wizard.line_ids.filtered(lambda l: l.statut == "existant"))
            wizard.nb_erreurs = len(wizard.line_ids.filtered(lambda l: l.statut == "erreur"))
            wizard.nb_a_imprimer = len(
                wizard.line_ids.filtered(lambda l: l.a_imprimer and l.diplome_id)
            )

    def action_ajouter_filiere(self):
        """Ajoute tous les étudiants de la filière choisie à la sélection."""
        self.ensure_one()
        if not self.filiere_helper_id:
            raise ValidationError(_("Choisissez d'abord une filière."))
        candidats = self.env["master.candidaliste"].search(
            [("filiere_id", "=", self.filiere_helper_id.id)]
        )
        if not candidats:
            raise ValidationError(
                _("Aucun étudiant trouvé pour la filière '%s'.")
                % self.filiere_helper_id.display_name
            )
        self.candidate_ids = [(4, cid) for cid in candidats.ids]
        return self._reopen()

    def action_charger_cycle(self):
        """Charge automatiquement tous les étudiants du cycle choisi
        (ex. tous les DCA) sans passer par les filières."""
        self.ensure_one()
        candidats = self.env["master.candidaliste"].search(
            [("filiere_id.cycle", "=", self.cycle)]
        )
        if not candidats:
            raise ValidationError(
                _("Aucun étudiant trouvé pour le cycle '%s'.") % self.cycle
            )
        self.candidate_ids = [(6, 0, candidats.ids)]
        return self._reopen()

    def action_vider_selection(self):
        """Vide la sélection d'étudiants."""
        self.ensure_one()
        self.candidate_ids = [(5, 0, 0)]
        return self._reopen()

    # --------------------------------------------------------------
    # Génération / liaison des diplômes
    # --------------------------------------------------------------

    def action_generer(self):
        """Pour chaque étudiant choisi : retrouve le diplôme existant
        (étudiant + filière + cycle + année) ou le crée."""
        self.ensure_one()
        if not self.candidate_ids:
            raise ValidationError(
                _("Sélectionnez au moins un étudiant dans la liste.")
            )

        Diplome = self.env["formation.diplome"]
        existing = Diplome.search([
            ("etudiant_id", "in", self.candidate_ids.ids),
            ("cycle", "=", self.cycle),
            ("annee_universitaire", "=", self.annee_universitaire),
        ])
        index = {(d.etudiant_id.id, d.filiere_id.id): d for d in existing}

        # Valeurs communes saisies dans le wizard, reportées sur les diplômes
        common_vals = {}
        for fname in ("accreditation_numero", "date_conseil_universite",
                      "date_jury", "mention", "lieu_signature"):
            if self[fname]:
                common_vals[fname] = self[fname]
        if "lieu_signature" in common_vals:
            common_vals["lieu_signature_ar"] = Diplome._lieu_to_arabic(
                common_vals["lieu_signature"]
            )

        self.line_ids.unlink()
        line_vals = []
        for cand in self.candidate_ids.sorted(
            lambda c: ((c.nom or "").lower(), (c.prenom or "").lower(), c.id)
        ):
            if not cand.filiere_id:
                line_vals.append((0, 0, {
                    "candidate_id": cand.id,
                    "statut": "erreur",
                    "detail": _("Filière manquante sur le candidat."),
                }))
                continue
            if cand.filiere_id.cycle != self.cycle:
                line_vals.append((0, 0, {
                    "candidate_id": cand.id,
                    "statut": "erreur",
                    "detail": _(
                        "Filière '%s' de cycle %s (cycle choisi : %s)."
                    ) % (
                        cand.filiere_id.nom_filiere_fr or cand.filiere_id.display_name,
                        cand.filiere_id.cycle or "?",
                        self.cycle,
                    ),
                }))
                continue

            diplome = index.get((cand.id, cand.filiere_id.id))
            if diplome:
                statut, detail = "existant", _("Diplôme existant réutilisé.")
                if common_vals:
                    diplome.write(common_vals)
            else:
                try:
                    diplome = Diplome.create({
                        "etudiant_id": cand.id,
                        "filiere_id": cand.filiere_id.id,
                        "cycle": self.cycle,
                        "annee_universitaire": self.annee_universitaire,
                        "date_delivrance": self.date_delivrance,
                        **common_vals,
                    })
                    index[(cand.id, cand.filiere_id.id)] = diplome
                    statut, detail = "cree", _("Diplôme créé.")
                except Exception as exc:
                    line_vals.append((0, 0, {
                        "candidate_id": cand.id,
                        "statut": "erreur",
                        "detail": str(exc),
                    }))
                    continue

            line_vals.append((0, 0, {
                "candidate_id": cand.id,
                "diplome_id": diplome.id,
                "statut": statut,
                "detail": detail,
                "a_imprimer": True,
            }))

        self.write({"line_ids": line_vals})

        # Numérotation séquentielle des diplômes : 01/26, 02/26, ... (ordre alphabétique)
        # L'année du numéro = année de délivrance (ex. 2026 -> "26"), sinon 1re année du format AAAA/AAAA
        if self.date_delivrance:
            annee = "%02d" % (self.date_delivrance.year % 100)
        else:
            annee = (self.annee_universitaire or "").replace("/", " ").split()[0][-2:]
        seq = 1
        for line in self.line_ids.filtered(lambda l: l.diplome_id):
            line.diplome_id.numero = "%02d/%s" % (seq, annee)
            seq += 1
        return self._reopen()

    # --------------------------------------------------------------
    # Impression
    # --------------------------------------------------------------

    def action_imprimer_selection(self):
        """Imprime en masse tous les diplômes cochés 'À imprimer'."""
        self.ensure_one()
        diplomes = self.line_ids.filtered("a_imprimer").mapped("diplome_id")
        if not diplomes:
            raise ValidationError(
                _("Aucun diplôme coché à imprimer.")
            )
        return diplomes._print_diplomes_report(diplomes)

    def action_imprimer_selection_word(self):
        """Exporte en Word tous les diplômes cochés 'À imprimer'."""
        self.ensure_one()
        diplomes = self.line_ids.filtered("a_imprimer").mapped("diplome_id")
        if not diplomes:
            raise ValidationError(
                _("Aucun diplôme coché à imprimer.")
            )
        return self._export_word_document(diplomes._get_print_ordered_records())

    def _export_word_document(self, records):
        """Construit un document Word contenant les diplômes sélectionnés."""
        self.ensure_one()
        records = records.exists()._get_print_ordered_records()
        if not records:
            raise ValidationError(_("Aucun diplôme à exporter."))

        import base64
        from io import BytesIO
        from docx import Document
        from docx.enum.section import WD_ORIENT
        from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.shared import Cm, Pt, RGBColor

        def _image_bytes(data_uri):
            if not data_uri:
                return None
            if "," in data_uri:
                data_uri = data_uri.split(",", 1)[1]
            return base64.b64decode(data_uri)

        def _style_run(run, size=9, bold=False, italic=False, rtl=False):
            run.bold = bold
            run.italic = italic
            run.font.name = "Arial"
            run.font.size = Pt(size)

        def _new_p(cell, rtl=False):
            first = cell.paragraphs[0] if cell.paragraphs else None
            if first is not None and not first.runs and len(cell.paragraphs) == 1:
                p = first
            else:
                p = cell.add_paragraph()
            pf = p.paragraph_format
            pf.space_before = Pt(0)
            pf.space_after = Pt(4)
            pf.line_spacing = 1.0
            if rtl:
                pPr = p._p.get_or_add_pPr()
                bidi = OxmlElement("w:bidi")
                pPr.insert(0, bidi)
            return p

        def _paragraph(cell, text="", *, bold=False, italic=False, size=9, align=WD_ALIGN_PARAGRAPH.LEFT, rtl=False):
            p = _new_p(cell, rtl)
            if not rtl:
                p.alignment = align
            r = p.add_run(text)
            _style_run(r, size=size, bold=bold, italic=italic, rtl=rtl)
            return p

        def _label_value(cell, label, value, *, size=9, rtl=False):
            p = _new_p(cell, rtl)
            if not rtl:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r1 = p.add_run(label)
            _style_run(r1, size=size, bold=True, rtl=rtl)
            r2 = p.add_run(value or "")
            _style_run(r2, size=size, bold=False, rtl=rtl)
            return p

        def _cell_image(cell, data_uri, width_cm):
            if not data_uri:
                return
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run()
            r.add_picture(BytesIO(_image_bytes(data_uri)), width=Cm(width_cm))

        USABLE_CM = 26.3

        def _set_table_grid(table, widths_cm):
            total = float(sum(widths_cm)) or 1.0
            widths_cm = [w * USABLE_CM / total for w in widths_cm]
            table.autofit = False
            tblPr = table._tbl.tblPr
            for old in tblPr.findall(qn("w:tblLayout")) + tblPr.findall(qn("w:tblW")):
                tblPr.remove(old)
            layout = OxmlElement("w:tblLayout")
            layout.set(qn("w:type"), "fixed")
            tblPr.append(layout)
            tblW = OxmlElement("w:tblW")
            tblW.set(qn("w:type"), "dxa")
            tblW.set(qn("w:w"), str(int(USABLE_CM * 567)))
            tblPr.append(tblW)
            grid = table._tbl.tblGrid
            for gc, width in zip(grid.findall(qn("w:gridCol")), widths_cm):
                gc.set(qn("w:w"), str(int(width * 567)))
            for row in table.rows:
                for cell, width in zip(row.cells, widths_cm):
                    cell.width = Cm(width)
                    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

        def _field_dots(cell, label, value, *, size=9, rtl=False, end_cm=12.6):
            """Ligne 'Label : valeur' — les pointillés ont été supprimés du diplôme."""
            p = _new_p(cell, rtl)
            if not rtl:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r1 = p.add_run(label)
            _style_run(r1, size=size, bold=True, rtl=rtl)
            r2 = p.add_run(" " + (value or ""))
            _style_run(r2, size=size, bold=True, rtl=rtl)
            return p

        def _page_border(section, color="1F3864"):
            sectPr = section._sectPr
            pg = OxmlElement("w:pgBorders")
            pg.set(qn("w:offsetFrom"), "page")
            for edge in ("top", "left", "bottom", "right"):
                e = OxmlElement("w:" + edge)
                e.set(qn("w:val"), "single")
                e.set(qn("w:sz"), "16")
                e.set(qn("w:space"), "14")
                e.set(qn("w:color"), color)
                pg.append(e)
            sectPr.append(pg)

        def _table_borders(table, color="000000", sz="4"):
            tblPr = table._tbl.tblPr
            borders = OxmlElement("w:tblBorders")
            for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
                e = OxmlElement("w:" + edge)
                e.set(qn("w:val"), "single")
                e.set(qn("w:sz"), sz)
                e.set(qn("w:color"), color)
                borders.append(e)
            tblPr.append(borders)

        def _cell_shading(cell, fill):
            tcPr = cell._tc.get_or_add_tcPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), fill)
            tcPr.append(shd)

        def _row_height(row, cm, rule="atLeast"):
            trPr = row._tr.get_or_add_trPr()
            h = OxmlElement("w:trHeight")
            h.set(qn("w:val"), str(int(cm * 567)))
            h.set(qn("w:hRule"), rule)
            trPr.append(h)

        def _run_color(p, hex_color):
            for r in p.runs:
                r.font.color.rgb = RGBColor(
                    int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
                )

        def _page_background(data_uri):
            """Image plein page derrière le texte (cadre + filigrane du PDF)."""
            from lxml import etree
            img = _image_bytes(data_uri)
            if not img:
                return
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = Pt(1)
            run = p.add_run()
            pic = run.add_picture(BytesIO(img), width=Cm(29.7), height=Cm(21))
            inline = pic._inline
            ns = {
                "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
                "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
            }
            wp = ns["wp"]
            anchor = etree.SubElement(inline.getparent(), "{%s}anchor" % wp)
            for k, v in (("distT", "0"), ("distB", "0"), ("distL", "0"), ("distR", "0"),
                         ("simplePos", "0"), ("relativeHeight", "0"), ("behindDoc", "1"),
                         ("locked", "0"), ("layoutInCell", "1"), ("allowOverlap", "1")):
                anchor.set(k, v)
            sp = etree.SubElement(anchor, "{%s}simplePos" % wp); sp.set("x", "0"); sp.set("y", "0")
            for tag in ("positionH", "positionV"):
                pos = etree.SubElement(anchor, "{%s}%s" % (wp, tag)); pos.set("relativeFrom", "page")
                off = etree.SubElement(pos, "{%s}posOffset" % wp); off.text = "0"
            anchor.append(inline.find("{%s}extent" % wp))
            ee = etree.SubElement(anchor, "{%s}effectExtent" % wp)
            for k in ("l", "t", "r", "b"):
                ee.set(k, "0")
            etree.SubElement(anchor, "{%s}wrapNone" % wp)
            anchor.append(inline.find("{%s}docPr" % wp))
            anchor.append(inline.find("{%s}cNvGraphicFramePr" % wp))
            anchor.append(inline.find("{http://schemas.openxmlformats.org/drawingml/2006/main}graphic"))
            inline.getparent().remove(inline)

        doc = Document()
        section = doc.sections[0]
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = Cm(29.7)
        section.page_height = Cm(21)
        section.left_margin = section.right_margin = Cm(1.7)
        section.top_margin = section.bottom_margin = Cm(1.2)

        normal = doc.styles["Normal"]
        normal.font.name = "Arial"
        normal.font.size = Pt(9)
        normal.paragraph_format.space_before = Pt(0)
        normal.paragraph_format.space_after = Pt(2)
        normal.paragraph_format.line_spacing = 1.0

        for idx, o in enumerate(records):
            if idx:
                doc.add_page_break()

            # ===== Page 1 : recto =====
            _page_background(o._get_static_image("diplome_bg.png"))
            logos = doc.add_table(rows=1, cols=3)
            _set_table_grid(logos, [8.5, 9.8, 11.5])
            for cell, img, w in zip(
                logos.rows[0].cells,
                [o._get_static_image("sea.png"), o._get_static_image("ministere.png"), o._get_static_image("logo_fsegt_tanger.png")],
                [4.6, 3.0, 7.6],
            ):
                if img:
                    _cell_image(cell, img, w)

            header = doc.add_table(rows=1, cols=2)
            _set_table_grid(header, [22.0, 7.0])
            left, right = header.rows[0].cells
            _paragraph(left, "Université Abdelmalek ESSAADI", bold=True, italic=True, size=11, align=WD_ALIGN_PARAGRAPH.CENTER)
            _paragraph(left, "Faculté d'Économie et de Gestion de Tanger", bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
            _paragraph(right, "N° : %s : %s" % (
                "DCA" if o.cycle == "dca" else ("DCESS" if o.cycle == "dcess" else "MASTER"),
                o._get_numero_court(),
            ), bold=True, size=9, align=WD_ALIGN_PARAGRAPH.RIGHT)

            t = doc.add_table(rows=1, cols=2)
            _set_table_grid(t, [14.85, 14.85])
            fr, ar = t.rows[0].cells
            _paragraph(fr, "DIPLÔME D’UNIVERSITE", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.LEFT)
            _paragraph(ar, "دبلوم الجامعة", bold=True, size=15, align=WD_ALIGN_PARAGRAPH.RIGHT, rtl=True)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(
                "Diplôme du Cycle d’Approfondissement (DCA)" if o.cycle == "dca" else (
                    "Diplôme du Cycle des Etudes Supérieures Spécialisées (DCESS)" if o.cycle == "dcess" else "Diplôme"
                )
            )
            _style_run(r, size=10, bold=True)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(
                "دبلوم السلك المعمق" if o.cycle == "dca" else (
                    "دبلوم سلك الدراسات العليا المتخصصة" if o.cycle == "dcess" else "دبلوم"
                )
            )
            _style_run(r, size=11, bold=True, rtl=True)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run("Année universitaire %s" % (o.annee_universitaire or "........ / ........"))
            _style_run(r, size=10, bold=True, italic=True)

            info = doc.add_table(rows=1, cols=2)
            _set_table_grid(info, [14.85, 14.85])
            fr, ar = info.rows[0].cells
            _fr_p = lambda s, **kw: _paragraph(fr, s, size=9.5, align=WD_ALIGN_PARAGRAPH.LEFT, **kw)
            _ar_p = lambda s, **kw: _paragraph(ar, s, size=10.5, align=WD_ALIGN_PARAGRAPH.RIGHT, rtl=True, **kw)
            _fr_f = lambda l, v: _field_dots(fr, l, v, size=9.5)
            _ar_f = lambda l, v: _field_dots(ar, l, v, size=10.5, rtl=True)

            _fr_p("Vu la loi n° 59.24 relative à l'enseignement supérieur et à la recherche scientifique promulguée par le Dahir n° 1.26.04 du 22 Chaâbane 1447 (11 février 2026) et notamment l'article 81 ;")
            _fr_p("Vu l'accréditation du %s par le Conseil de l'Université réuni le %s sous l'accréditation n°%s ;" % (
                "Diplôme du Cycle d’Approfondissement (DCA)" if o.cycle == "dca" else (
                    "Diplôme du Cycle des Etudes Supérieures Spécialisées (DCESS)" if o.cycle == "dcess" else "Diplôme"
                ),
                o.date_conseil_universite.strftime("%d/%m/%Y") if o.date_conseil_universite else ".......................",
                o.accreditation_numero or ".......................",
            ))
            _fr_p("Vu le Procès-Verbal des délibérations du jury du %s du %s ;" % (
                "Diplôme du Cycle d’Approfondissement (DCA)" if o.cycle == "dca" else (
                    "Diplôme du Cycle des Etudes Supérieures Spécialisées (DCESS)" if o.cycle == "dcess" else "Diplôme"
                ),
                o.date_jury.strftime("%d/%m/%Y") if o.date_jury else ".......................",
            ))
            _fr_p("Le Président de l'Université Abdelmalek Essaâdi, atteste que :", bold=True)
            _fr_f("Prénom et Nom :", (" ".join([x for x in [o.prenom_fr, o.nom_fr] if x]) or " ".join([x for x in [o.etudiant_id.prenom, o.etudiant_id.nom] if x])).upper())
            _fr_f("Né (e) le :", "%s%s" % (
                o.etudiant_id.date_naissance.strftime("%d-%m-%Y") if o.etudiant_id.date_naissance else "",
                " à %s" % o.etudiant_id.lieu_naissance if o.etudiant_id.lieu_naissance else "",
            ))
            _fr_f("N° de Carte Nationale d'Identité :", o.etudiant_id.cin or "")
            _fr_p("A obtenu le %s" % (
                "Diplôme du Cycle d’Approfondissement (Bac+3)" if o.cycle == "dca" else (
                    "Diplôme du Cycle des Etudes Supérieures Spécialisées (Bac+5)" if o.cycle == "dcess" else "Diplôme"
                )
            ), bold=True)
            _fr_f("Filière :", o.filiere_fr or o.filiere_id.nom_filiere_fr or "")
            _fr_f("Mention :", o._get_mention_fr() or "")
            _fr_p("Fait à %s, le %s" % (
                o.lieu_signature or "...........",
                o.date_delivrance.strftime("%d/%m/%Y") if o.date_delivrance else "",
            ))

            _ar_p("بناء على القانون رقم 59.24 المتعلق بالتعليم العالي والبحث العلمي الصادر بتنفيذه الظهير الشريف رقم 1.26.04 بتاريخ 22 من شعبان 1447 (11 فبراير 2026) ولا سيما المادة 81 ؛")
            _ar_p("بناء على اعتماد %s بمجلس الجامعة المنعقد بتاريخ : %s تحت رقم الاعتماد : %s" % (
                "دبلوم السلك المعمق" if o.cycle == "dca" else (
                    "دبلوم سلك الدراسات العليا المتخصصة" if o.cycle == "dcess" else "دبلوم"
                ),
                o.date_conseil_universite.strftime("%Y/%m/%d") if o.date_conseil_universite else ".......................",
                o.accreditation_numero or ".......................",
            ))
            _ar_p("بناء على محضر مداولات لجنة %s بتاريخ : %s" % (
                "دبلوم السلك المعمق" if o.cycle == "dca" else (
                    "دبلوم سلك الدراسات العليا المتخصصة" if o.cycle == "dcess" else "دبلوم"
                ),
                o.date_jury.strftime("%Y/%m/%d") if o.date_jury else ".......................",
            ))
            _ar_p("يشهد رئيس جامعة عبد المالك السعدي أن:", bold=True)
            _ar_f("السيد (ة) :", " ".join([x for x in [o.prenom_ar, o.nom_ar] if x]) or " ".join([x for x in [o.etudiant_id.prenom, o.etudiant_id.nom] if x]))
            _ar_f("المزداد (ة) :", "%s%s" % (
                o.etudiant_id.date_naissance.strftime("%d/%m/%Y") if o.etudiant_id.date_naissance else "",
                " بـ %s" % (o.etudiant_id.lieu_naissance_ar or o._lieu_to_arabic(o.etudiant_id.lieu_naissance))
                if (o.etudiant_id.lieu_naissance or o.etudiant_id.lieu_naissance_ar) else "",
            ))
            _ar_f("رقم البطاقة الوطنية للتعريف :", o.etudiant_id.cin or "")
            _ar_p("أحرز(ت) %s" % (
                "دبلوم السلك المعمق" if o.cycle == "dca" else (
                    "دبلوم سلك الدراسات العليا المتخصصة" if o.cycle == "dcess" else "دبلوم"
                )
            ), bold=True)
            _ar_f("مسلك :", o.filiere_ar or o.filiere_id.nom_filiere_ar or "")
            _ar_f("بميزة :", o._get_mention_ar() or "")
            _ar_p("حرر بـ %s في : %s" % (
                o.lieu_signature_ar or o.lieu_signature or "...........",
                o.date_delivrance.strftime("%Y/%m/%d") if o.date_delivrance else "",
            ))

            spacer = doc.add_paragraph()
            spacer.paragraph_format.space_before = Pt(0)
            spacer.paragraph_format.space_after = Pt(0)
            spacer.paragraph_format.line_spacing = Pt(24)
            sig = doc.add_table(rows=1, cols=2)
            _set_table_grid(sig, [14.85, 14.85])
            sleft, sright = sig.rows[0].cells
            _paragraph(sleft, "Le Président de l'Université   رئيس الجامعة", bold=True, italic=True, size=9, align=WD_ALIGN_PARAGRAPH.LEFT)
            _paragraph(sright, "Le chef de l'Établissement   رئيس المؤسسة", bold=True, size=9, align=WD_ALIGN_PARAGRAPH.RIGHT)
            gap = doc.add_paragraph()
            gap.paragraph_format.space_before = Pt(0)
            gap.paragraph_format.space_after = Pt(0)
            gap.paragraph_format.line_spacing = Pt(26)
            note = doc.add_paragraph()
            note.paragraph_format.space_before = Pt(0)
            note.paragraph_format.space_after = Pt(0)
            pPr = note._p.get_or_add_pPr()
            pBdr = OxmlElement("w:pBdr")
            btop = OxmlElement("w:top")
            btop.set(qn("w:val"), "dashed")
            btop.set(qn("w:sz"), "4")
            btop.set(qn("w:space"), "2")
            btop.set(qn("w:color"), "aaaaaa")
            pBdr.append(btop)
            pPr.append(pBdr)
            _style_run(note.add_run("* Il n'est délivré qu'un exemplaire de ce diplôme. En cas de besoin, en faire des copies à certifier conformes à l'original."), size=7, italic=True)

            # ===== Page 2 : verso =====
            doc.add_page_break()
            _page_background(o._get_static_image("diplome_bg.png"))
            verso = o._get_verso_modules()

            head = doc.add_table(rows=1, cols=2)
            _set_table_grid(head, [19.3, 7.0])
            _table_borders(head, color="1a5276", sz="10")
            _row_height(head.rows[0], 2.6)
            hleft, hright = head.rows[0].cells
            hright.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            ph = _new_p(hleft)
            ph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            _style_run(ph.add_run("Type du Diplôme : "), size=12, bold=True)
            _style_run(ph.add_run(
                "DCA (Bac+3)" if o.cycle == "dca" else ("DCESS (Bac+5)" if o.cycle == "dcess" else "MASTER (Bac+5)"),
            ), size=12, bold=True)
            _paragraph(hright, "Cachet de l'Université", bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)

            intitule = doc.add_table(rows=1, cols=1)
            _set_table_grid(intitule, [26.3])
            _table_borders(intitule, color="1a5276", sz="10")
            _paragraph(intitule.rows[0].cells[0], "Intitulé de la formation : %s" % (
                o.filiere_fr or o.filiere_id.nom_filiere_fr or "",
            ), bold=True, size=11, align=WD_ALIGN_PARAGRAPH.LEFT)

            sep = doc.add_paragraph()
            sep.paragraph_format.space_before = Pt(0)
            sep.paragraph_format.space_after = Pt(0)
            sep.paragraph_format.line_spacing = Pt(14)

            mod = doc.add_table(rows=1, cols=2)
            _set_table_grid(mod, [21.9, 4.4])
            _table_borders(mod, color="1a5276", sz="10")
            hdr = mod.rows[0].cells
            for c in hdr:
                _cell_shading(c, "dce9f5")
            _run_color(_paragraph(hdr[0], "Modules dispensés", bold=True, size=11, align=WD_ALIGN_PARAGRAPH.CENTER), "12324e")
            _run_color(_paragraph(hdr[1], "Charge horaire (H)", bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER), "12324e")
            for module in verso["modules"]:
                row = mod.add_row().cells
                _paragraph(row[0], "%s : %s" % (module["label"], module["nom"]), bold=True, size=10, align=WD_ALIGN_PARAGRAPH.LEFT)
                _paragraph(row[1], str(module["vh"]), bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)
                for idx_el, el in enumerate(module["elements"], start=1):
                    row = mod.add_row().cells
                    pe = _paragraph(row[0], "Element %s : %s" % (idx_el, el.nom), size=10, align=WD_ALIGN_PARAGRAPH.LEFT)
                    pe.paragraph_format.left_indent = Cm(0.8)
                    _paragraph(row[1], str(module["element_vh"] or ""), size=10, align=WD_ALIGN_PARAGRAPH.CENTER)

            if verso["stages"]:
                sep2 = doc.add_paragraph()
                sep2.paragraph_format.space_before = Pt(0)
                sep2.paragraph_format.space_after = Pt(0)
                sep2.paragraph_format.line_spacing = Pt(14)
                stage = doc.add_table(rows=1, cols=2)
                _set_table_grid(stage, [21.9, 4.4])
                _table_borders(stage, color="1a5276", sz="10")
                shdr = stage.rows[0].cells
                for c in shdr:
                    _cell_shading(c, "dce9f5")
                _run_color(_paragraph(shdr[0], "Stage", bold=True, size=11, align=WD_ALIGN_PARAGRAPH.CENTER), "12324e")
                _run_color(_paragraph(shdr[1], "Durée (H)", bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER), "12324e")
                for module in verso["stages"]:
                    row = stage.add_row().cells
                    _paragraph(row[0], "%s %s" % (module["label_stage"], module["nom"]), bold=True, size=10, align=WD_ALIGN_PARAGRAPH.LEFT)
                    _paragraph(row[1], str(module["vh"]), bold=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER)

        out = BytesIO()
        doc.save(out)
        data = out.getvalue()
        fname = "Diplomes_%s_%s.docx" % (
            (self.cycle or "cycle").upper(),
            fields.Date.context_today(self).strftime("%Y%m%d"),
        )
        attachment = self.env["ir.attachment"].create({
            "name": fname,
            "datas": base64.b64encode(data),
            "type": "binary",
            "mimetype": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "res_model": self._name,
            "res_id": self.id,
        })
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content/%s?download=true" % attachment.id,
            "target": "self",
        }

    def _reopen(self):
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
            "context": dict(self.env.context or {}),
        }


class MasterDiplomeMassprintWizardLine(models.TransientModel):
    _name = "master.diplome.massprint.wizard.line"
    _description = "Ligne d'impression en masse des diplômes"

    wizard_id = fields.Many2one(
        "master.diplome.massprint.wizard", required=True, ondelete="cascade"
    )
    a_imprimer = fields.Boolean(string="À imprimer", default=True)

    candidate_id = fields.Many2one(
        "master.candidaliste", string="Étudiant", required=True
    )
    diplome_id = fields.Many2one("formation.diplome", string="Diplôme")

    statut = fields.Selection(
        [
            ("cree", "Créé"),
            ("existant", "Existant"),
            ("erreur", "Erreur"),
        ],
        string="Statut",
        readonly=True,
    )
    detail = fields.Char(string="Détail", readonly=True)

    nom = fields.Char(related="candidate_id.nom", readonly=True)
    prenom = fields.Char(related="candidate_id.prenom", readonly=True)
    cne = fields.Char(related="candidate_id.cne", readonly=True)
    numero = fields.Char(related="diplome_id.numero", string="N°", readonly=True)
    filiere = fields.Char(
        related="diplome_id.filiere_fr", string="Filière", readonly=True
    )
    diplome_state = fields.Selection(
        related="diplome_id.state", string="État", readonly=True
    )

    # --------------------------------------------------------------
    # Prévisualisation et modification avant impression
    # --------------------------------------------------------------

    def action_modifier(self):
        """Ouvre le diplôme dans sa fiche complète pour modification."""
        self.ensure_one()
        if not self.diplome_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "name": _("Modifier le diplôme"),
            "res_model": "formation.diplome",
            "res_id": self.diplome_id.id,
            "view_mode": "form",
            "target": "new",
            "flags": {"form": {"action_buttons": True}},
        }

    def action_apercu(self):
        """Aperçu PDF du diplôme sans le marquer comme imprimé."""
        self.ensure_one()
        if not self.diplome_id:
            return False
        return self.diplome_id.action_preview_diplome()
