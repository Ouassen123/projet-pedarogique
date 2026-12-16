#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from odoo import fields, models, api, exceptions, _
from odoo.exceptions import UserError
import base64
import csv
import io
import logging
from io import StringIO
import re

_logger = logging.getLogger(__name__)

class MasterCandidalisteImport(models.TransientModel):
    _name = "master.candidaliste.import"
    _description = "Import Candidalistes depuis CSV/Excel"
    
    fichier = fields.Binary(string="Fichier", required=True)
    nom_fichier = fields.Char(string="Nom du fichier")
    filiere_id = fields.Many2one("master.filiere", string="Filière")
    format_fichier = fields.Selection([
        ('csv', 'CSV (séparateur ;)'),
        ('csv_comma', 'CSV (séparateur ,)'),
        ('xlsx', 'Excel (.xlsx)'),
    ], string="Format", default='csv', required=True)
    update_existing = fields.Boolean(string="Mettre à jour les candidats existants", default=False)
    update_state = fields.Boolean(string="Mettre à jour l'état d'admission", default=False)
    update_valide_diplome = fields.Boolean(string="Mettre à jour valide_diplome", default=False)
    update_dossier_complet = fields.Boolean(string="Mettre à jour dossier_complet", default=False)
    
    @api.onchange('fichier')
    def _onchange_fichier(self):
        if self.nom_fichier:
            lower = self.nom_fichier.lower()
            if lower.endswith('.xlsx'):
                self.format_fichier = 'xlsx'
            elif lower.endswith('.csv') or lower.endswith('.txt'):
                if self.format_fichier == 'xlsx':
                    self.format_fichier = 'csv'
            else:
                raise exceptions.Warning("Le fichier doit être au format CSV (.csv) ou Excel (.xlsx)")
    
    def action_importer(self):
        """Importer les candidats depuis le fichier CSV ou Excel"""
        self.ensure_one()

        if not self.fichier:
            raise UserError(_("Veuillez sélectionner un fichier."))
        
        file_data = base64.b64decode(self.fichier)
        ctx_cycle = (self.env.context or {}).get("default_cycle")

        if self.format_fichier == 'xlsx':
            rows = self._read_rows_xlsx(file_data)
        else:
            rows = self._read_rows_csv(file_data)
        
        if not rows or len(rows) < 2:
            raise UserError(_("Le fichier doit contenir au moins une ligne d'en-tête et une ligne de données."))

        headers, header_row_idx = self._detect_headers(rows)

        if ctx_cycle in ("dca", "dcess") and not self.filiere_id:
            detected = self._detect_filiere_from_rows(rows, ctx_cycle)
            if detected:
                self.filiere_id = self.env["master.filiere"].browse(detected)

        if ctx_cycle in ("dca", "dcess") and not self.filiere_id:
            raise UserError(_(
                "Veuillez sélectionner la Filière (DCA/DCESS) avant l'import. "
                "Sinon les candidats importés ne seront pas visibles dans la liste car elle filtre par filière."
            ))

        # Validate filière cycle if context requires DCA
        if ctx_cycle == "dca" and self.filiere_id and self.filiere_id.cycle != "dca":
            raise UserError(_(
                "La filière sélectionnée (%s) appartient au cycle '%s', pas 'dca'.\n"
                "Impossible d'importer des candidats DCA dans une filière non-DCA.",
                self.filiere_id.nom_filiere_fr, self.filiere_id.cycle,
            ))

        col_mapping = self._get_column_mapping(headers)

        if not col_mapping:
            raise UserError(_(
                "Impossible de détecter les colonnes dans ce fichier. "
                "Vérifiez que le fichier contient les colonnes Nom/Prénom/CIN/CNE."
            ))

        _logger.info("Mapping: %s", col_mapping)
        
        created = 0
        updated = 0
        ignored = 0
        errors_count = 0
        erreurs = []

        data_start_idx = header_row_idx + 1
        Candidaliste = self.env['master.candidaliste']

        for row_idx, row in enumerate(rows[data_start_idx:], start=data_start_idx + 1):
            try:
                values = self._extract_row_values(row, col_mapping)

                if not values.get('nom') and not values.get('prenom') and not values.get('cne') and not values.get('cin'):
                    continue

                # --- Detect existing candidate early (for ignore / update logic) ---
                cne_val = values.get('cne')
                cin_val = values.get('cin')
                if cne_val and cin_val:
                    domain = ['|', ('cne', '=', cne_val), ('cin', '=', cin_val)]
                elif cne_val:
                    domain = [('cne', '=', cne_val)]
                elif cin_val:
                    domain = [('cin', '=', cin_val)]
                else:
                    domain = [('nom', '=', values.get('nom', '')), ('prenom', '=', values.get('prenom', ''))]

                existing = Candidaliste.search(domain, limit=1) if domain else Candidaliste

                # --- Ignore existing without modification ---
                if existing and not self.update_existing:
                    ignored += 1
                    continue

                # --- Validate filière cycle for DCA context ---
                if ctx_cycle == "dca" and self.filiere_id:
                    if self.filiere_id.cycle != "dca":
                        errors_count += 1
                        erreurs.append(_(
                            "Ligne %d: La filière sélectionnée n'appartient pas au cycle DCA (cycle=%s).",
                            row_idx, self.filiere_id.cycle,
                        ))
                        continue

                # --- Validate state / valide_diplome / dossier_complet ---
                raw_state = values.pop('_raw_state', False)
                raw_valide_diplome = values.pop('_raw_valide_diplome', False)
                raw_dossier_complet = values.pop('_raw_dossier_complet', False)
                # annee_universitaire is detected but not stored on master.candidaliste
                values.pop('annee_universitaire', None)

                target_state = False
                if raw_state:
                    target_state = self._normalize_state_value(raw_state, row_idx, erreurs)
                    if target_state is None:
                        errors_count += 1
                        continue

                target_valide_diplome = self._normalize_bool_value(raw_valide_diplome) if raw_valide_diplome else None
                target_dossier_complet = self._normalize_bool_value(raw_dossier_complet) if raw_dossier_complet else None

                # If target_state is "admis", enforce constraints
                if target_state == "admis":
                    # For updates, combine new values with existing values when not updating the flag
                    if existing:
                        vd = target_valide_diplome if (self.update_valide_diplome and target_valide_diplome is not None) else existing.valide_diplome
                        dc = target_dossier_complet if (self.update_dossier_complet and target_dossier_complet is not None) else existing.dossier_complet
                    else:
                        vd = target_valide_diplome if target_valide_diplome is not None else False
                        dc = target_dossier_complet if target_dossier_complet is not None else False

                    if not vd or not dc:
                        nom_full = f"{values.get('nom', '')} {values.get('prenom', '')}".strip()
                        erreurs.append(_(
                            "Ligne %d — Candidat: %s\n"
                            "  État cible: admis\n"
                            "  valide_diplome=%s, dossier_complet=%s\n"
                            "  → IMPORT BLOQUÉ: un candidat admis doit avoir valide_diplome=True ET dossier_complet=True.",
                            row_idx, nom_full or "N/A",
                            "True" if vd else "False",
                            "True" if dc else "False",
                        ))
                        errors_count += 1
                        continue

                if existing:
                    # Build update vals based on options
                    update_vals = dict(values)
                    if not self.update_state:
                        update_vals.pop('state', None)
                    if target_state:
                        update_vals['state'] = target_state
                    if target_valide_diplome is not None and self.update_valide_diplome:
                        update_vals['valide_diplome'] = target_valide_diplome
                    if target_dossier_complet is not None and self.update_dossier_complet:
                        update_vals['dossier_complet'] = target_dossier_complet

                    existing.write(update_vals)
                    updated += 1
                else:
                    # Create new candidate
                    create_vals = dict(values)
                    create_vals['filiere_id'] = self.filiere_id.id if self.filiere_id else False

                    if target_state:
                        create_vals['state'] = target_state
                    if target_valide_diplome is not None:
                        create_vals['valide_diplome'] = target_valide_diplome
                    if target_dossier_complet is not None:
                        create_vals['dossier_complet'] = target_dossier_complet

                    Candidaliste.create(create_vals)
                    created += 1

            except Exception as e:
                errors_count += 1
                erreurs.append(_("Ligne %d: %s") % (row_idx, str(e)))

        # --- Build summary message ---
        message = _(
            "Import terminé.\n\n"
            "Créés : %d\n"
            "Mis à jour : %d\n"
            "Ignorés : %d\n"
            "Erreurs : %d"
        ) % (created, updated, ignored, errors_count)

        if erreurs:
            message += "\n\n" + _("Détail des erreurs :\n") + "\n".join(erreurs[:20])
            if len(erreurs) > 20:
                message += f"\n... et {len(erreurs) - 20} autre(s) erreur(s)."

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Import Candidalistes'),
                'message': message,
                'sticky': True,
                'type': 'success' if created > 0 and errors_count == 0 else ('warning' if errors_count > 0 else 'success'),
            }
        }
    
    def _get_column_mapping(self, headers):
        """Mapper les colonnes CSV vers les champs Odoo"""
        mapping = {}
        
        # Recherche flexible des colonnes
        for idx, header in enumerate(headers):
            h_original = header.lower().strip()
            
            # IMPORTANT: Détecter les notes AVANT de remplacer le point
            # Car "Note dossier . / 125" → le '.' remplace le numéro
            is_note_dossier = 'note' in h_original and 'dossier' in h_original
            if is_note_dossier:
                # Si c'est la première colonne "note dossier", c'est note 1
                # Si c'est la deuxième colonne "note dossier", c'est note 2
                if 'note_dossier_1' not in mapping:
                    mapping['note_dossier_1'] = idx
                else:
                    mapping['note_dossier_2'] = idx
                continue
            
            # Normaliser les caractères spéciaux pour le reste
            h = h_original.replace('é', 'e').replace('è', 'e').replace('ê', 'e')
            h = h.replace('à', 'a').replace('â', 'a')
            h = h.replace('ç', 'c').replace('ô', 'o').replace('ù', 'u')
            h = h.replace('û', 'u').replace('î', 'i').replace('ï', 'i')
            h = h.replace('°', ' ')
            h = re.sub(r"[^a-z0-9 ]", " ", h)
            h = ' '.join(h.split())  # Normaliser les espaces multiples
            h_compact = h.replace(' ', '')
            
            # N° Dossier (contient num/n° mais PAS "note")
            if any(x in h for x in ['n dossier', 'num dossier', 'numero dossier']) and 'note' not in h:
                mapping['num_dossier'] = idx
            elif h == 'nom':
                mapping['nom'] = idx
            elif h_compact in ['prenom', 'prnom']:
                mapping['prenom'] = idx
            elif any(x in h for x in ['nom ar', 'nom arabe', 'arabic nom']):
                mapping['nom_ar'] = idx
            elif any(x in h for x in ['prenom ar', 'prenom arabe', 'prenom arabe', 'arabic prenom']):
                mapping['prenom_ar'] = idx
            elif h == 'cne':
                mapping['cne'] = idx
            elif h == 'cin':
                mapping['cin'] = idx
            elif any(x in h for x in ['date naissance', 'date de naissance']):
                mapping['date_naissance'] = idx
            elif any(x in h for x in ['lieu naissance', 'lieu de naissance']):
                mapping['lieu_naissance'] = idx
            elif any(x in h for x in ['telephone', 'tel', 'téléphone']):
                mapping['telephone'] = idx
            elif any(x in h for x in ['email', 'mail', 'courriel']):
                mapping['email'] = idx
            elif any(x in h for x in ['moy sem 1', 'moyenne sem 1', 'moy 1', 'moy semestre 1']):
                mapping['moy_semestre_1'] = idx
            elif any(x in h for x in ['moy sem 2', 'moyenne sem 2', 'moy 2', 'moy semestre 2']):
                mapping['moy_semestre_2'] = idx
            elif any(x in h for x in ['moy sem 3', 'moyenne sem 3', 'moy 3', 'moy semestre 3']):
                mapping['moy_semestre_3'] = idx
            elif any(x in h for x in ['moy sem 4', 'moyenne sem 4', 'moy 4', 'moy semestre 4']):
                mapping['moy_semestre_4'] = idx
            elif any(x in h for x in ['moy sem 5', 'moyenne sem 5', 'moy 5', 'moy semestre 5']):
                mapping['moy_semestre_5'] = idx
            elif any(x in h for x in ['moy sem 6', 'moyenne sem 6', 'moy 6', 'moy semestre 6']):
                mapping['moy_semestre_6'] = idx
            elif any(x in h for x in ['diplome bac 2', 'diplome bac+2', 'bac 2', 'bac+2']):
                mapping['diplome_bac2'] = idx
            elif any(x in h for x in ['diplome bac 3', 'diplome bac+3', 'bac 3', 'bac+3']):
                mapping['diplome_bac3'] = idx
            elif any(x in h for x in ['ann obt bac', 'annee obtention bac', 'annee bac']):
                mapping['annee_obtention_bac'] = idx
            elif any(x in h for x in ['ann obt licence', 'annee obtention licence', 'annee licence']):
                mapping['annee_obtention_licence'] = idx
            elif any(x in h for x in ['serie bac', 'serie du bac']):
                mapping['serie_bac'] = idx
            elif any(x in h for x in ['mention bac', 'mention du bac']):
                mapping['mention_bac'] = idx
            elif 'filiere' in h or 'filière' in h:
                mapping['filiere'] = idx
            elif 'parcours' in h:
                mapping['parcours'] = idx
            elif 'sexe' in h or 'genre' in h:
                mapping['sexe'] = idx
            elif any(x in h for x in ['situation', 'situation pro', 'profession']):
                mapping['situation_pro'] = idx
            elif 'handicap' in h:
                mapping['handicap'] = idx
            elif h_compact in ['etat', 'statut', 'state', 'admission', 'admis'] or h in ['etat', 'statut', 'state', 'admission', 'admis']:
                mapping['_raw_state'] = idx
            elif any(x in h for x in ['valide diplome', 'diplome valide', 'valide_diplome', 'validation diplome']):
                mapping['_raw_valide_diplome'] = idx
            elif any(x in h for x in ['dossier complet', 'dossier incomplet', 'dossier_complet']):
                mapping['_raw_dossier_complet'] = idx
            elif 'annee universitaire' in h or 'annee_universitaire' in h_compact or 'annee univ' in h:
                mapping['annee_universitaire'] = idx
        
        return mapping
    
    def _extract_row_values(self, row, col_mapping):
        """Extraire les valeurs d'une ligne"""
        values = {}
        
        # Mapping simple des champs
        field_mapping = {
            'num_dossier': 'num_dossier',
            'nom': 'nom',
            'prenom': 'prenom',
            'nom_ar': 'nom_ar',
            'prenom_ar': 'prenom_ar',
            'cne': 'cne',
            'cin': 'cin',
            'lieu_naissance': 'lieu_naissance',
            'telephone': 'telephone',
            'email': 'email',
            'diplome_bac2': 'diplome_bac2',
            'diplome_bac3': 'diplome_bac3',
            'annee_obtention_bac': 'annee_obtention_bac',
            'annee_obtention_licence': 'annee_obtention_licence',
            'serie_bac': 'serie_bac',
            'mention_bac': 'mention_bac',
            'bac_obtention': 'bac_obtention',
            'filiere': 'filiere',
            'parcours': 'parcours',
            'situation_pro': 'situation_pro',
            'handicap': 'handicap',
        }
        
        for field, col_idx in col_mapping.items():
            if col_idx < len(row):
                raw_val = row[col_idx]
                if raw_val is None:
                    continue
                value = str(raw_val).strip() if not isinstance(raw_val, bool) else str(raw_val)
                if not value or value == 'None':
                    continue

                if field in field_mapping:
                    values[field_mapping[field]] = value
                elif field == 'date_naissance':
                    values['date_naissance'] = self._parse_date(value)
                elif field in ['moy_semestre_1', 'moy_semestre_2', 'moy_semestre_3',
                              'moy_semestre_4', 'moy_semestre_5', 'moy_semestre_6',
                              'note_dossier_1', 'note_dossier_2']:
                    try:
                        value = value.replace(',', '.')
                        values[field] = float(value) if value else 0.0
                    except:
                        values[field] = 0.0
                elif field == 'sexe':
                    val = value.lower()
                    if val in ['masculin', 'm', 'homme', 'masculine']:
                        values['sexe'] = 'masculin'
                    elif val in ['feminin', 'f', 'femme', 'feminine']:
                        values['sexe'] = 'feminin'
                elif field == '_raw_state':
                    values['_raw_state'] = value
                elif field == '_raw_valide_diplome':
                    values['_raw_valide_diplome'] = value
                elif field == '_raw_dossier_complet':
                    values['_raw_dossier_complet'] = value
                elif field == 'annee_universitaire':
                    values['annee_universitaire'] = value
        
        return values
    
    def _parse_date(self, value):
        """Parser une date"""
        if not value:
            return False

        from datetime import datetime
        formats = ['%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d.%m.%Y']

        for fmt in formats:
            try:
                return datetime.strptime(value.strip(), fmt).date()
            except Exception:
                continue

        return False

    def _detect_filiere_from_rows(self, rows, ctx_cycle):
        """Try to detect master.filiere from DU title lines in the provided CSV rows."""
        title = ""
        for row in rows[:30]:
            row_str = " ".join([str(c) for c in row if c]).lower()
            row_str = row_str.replace('é', 'e').replace('è', 'e').replace('ê', 'e')
            row_str = row_str.replace('à', 'a').replace('â', 'a')
            row_str = row_str.replace('ç', 'c').replace('ô', 'o').replace('ù', 'u')
            row_str = row_str.replace('û', 'u').replace('î', 'i').replace('ï', 'i')
            row_str = re.sub(r"[^a-z0-9:() ]", " ", row_str)
            row_str = " ".join(row_str.split())
            if "intitul" in row_str and ("dca" in row_str or "dcess" in row_str):
                title = row_str
                break

        if not title:
            return False

        acronym_match = re.search(r"\(([^)]+)\)", title)
        acronym = (acronym_match.group(1).strip() if acronym_match else "").upper()

        # Extract name after the first ':' (best effort)
        name_part = title.split(":", 1)[1].strip() if ":" in title else ""
        # Clean leading cycle label if present
        if name_part.lower().startswith("dca"):
            name_part = name_part[3:].lstrip(" :")
        if name_part.lower().startswith("dcess"):
            name_part = name_part[5:].lstrip(" :")

        domain = [("cycle", "=", ctx_cycle)]
        # Try acronym first if present
        if acronym:
            filiere = self.env["master.filiere"].search(domain + [("code_filiere", "ilike", acronym)], limit=1)
            if filiere:
                return filiere.id

        # Then try matching name part
        if name_part:
            filiere = self.env["master.filiere"].search(domain + [("nom_filiere_fr", "ilike", name_part[:40])], limit=1)
            if filiere:
                return filiere.id

        return False

    def _read_rows_csv(self, file_data):
        """Read CSV file and return list of rows (list of strings)."""
        try:
            try:
                content = file_data.decode('utf-8')
            except Exception:
                content = file_data.decode('latin-1')
        except Exception as e:
            raise UserError(_("Erreur de lecture du fichier: %s") % str(e))

        delimiter = ';' if self.format_fichier == 'csv' else ','
        try:
            csv_file = StringIO(content)
            reader = csv.reader(csv_file, delimiter=delimiter)
            rows = list(reader)
        except Exception as e:
            raise UserError(_("Erreur de parsing CSV: %s") % str(e))

        return rows

    def _read_rows_xlsx(self, file_data):
        """Read XLSX file and return list of rows (list of values)."""
        try:
            import openpyxl
        except ImportError:
            raise UserError(_(
                "La bibliothèque 'openpyxl' n'est pas installée.\n"
                "Installez-la avec: pip install openpyxl"
            ))
        try:
            wb = openpyxl.load_workbook(io.BytesIO(file_data), data_only=True, read_only=True)
            ws = wb.active
            rows = []
            for row in ws.iter_rows(values_only=True):
                rows.append(list(row))
            wb.close()
        except Exception as e:
            raise UserError(_("Erreur de lecture Excel (.xlsx): %s") % str(e))

        if not rows:
            raise UserError(_("Le fichier Excel est vide ou illisible."))

        return rows

    def _detect_headers(self, rows):
        """Detect the header row within the first 50 rows."""
        headers = None
        header_row_idx = 0

        for idx, row in enumerate(rows[:50]):
            non_empty_cols = [c for c in row if c is not None and str(c).strip()]
            if len(non_empty_cols) < 3:
                continue

            row_str = ' '.join([str(c).lower() for c in row if c])
            row_str = row_str.replace('é', 'e').replace('è', 'e').replace('ê', 'e')
            row_str = row_str.replace('à', 'a').replace('ç', 'c').replace('ô', 'o')
            row_str = row_str.replace('ù', 'u').replace('î', 'i').replace('ï', 'i')
            row_str = re.sub(r"[^a-z0-9 ]", " ", row_str)
            row_str = " ".join(row_str.split())

            keywords_found = sum(1 for x in ['nom', 'prenom', 'cne', 'cin', 'dossier'] if x in row_str)
            if keywords_found >= 2:
                headers = [str(h).strip() if h is not None else '' for h in row]
                header_row_idx = idx
                break

        if not headers:
            headers = [str(h).strip() if h is not None else '' for h in rows[0]]

        return headers, header_row_idx

    def _normalize_state_value(self, raw_value, row_idx, erreurs):
        """Normalize a state value from Excel/CSV to an Odoo state key.

        Returns the state key string, or None if the value is unrecognized.
        Appends an error to `erreurs` if the value is unknown.
        """
        if not raw_value:
            return False

        val = str(raw_value).strip().lower()
        val = val.replace('é', 'e').replace('è', 'e').replace('ê', 'e')
        val = re.sub(r"[^a-z0-9() ]", " ", val)
        val = " ".join(val.split())

        state_map = {
            'candidat': 'candidat',
            'candidate': 'candidat',
            'preselectionne': 'présélectionné',
            'preselection': 'présélectionné',
            'preselectionn': 'présélectionné',
            'selectionne': 'sélectionné',
            'selection': 'sélectionné',
            'selectionn': 'sélectionné',
            'admis': 'admis',
            'admi': 'admis',
            'admis e': 'admis',
            'admis(e)': 'admis',
            'admise': 'admis',
            'attente': 'attente',
            'liste attente': 'attente',
            'liste d attente': 'attente',
            'refuse': 'refusé',
            'refus': 'refusé',
            'refus e': 'refusé',
            'refus(e)': 'refusé',
            'rejete': 'refusé',
            'rejet': 'refusé',
        }

        result = state_map.get(val)
        if result:
            return result

        if 'admis' in val or 'admi' in val:
            return 'admis'

        erreurs.append(_(
            "Ligne %d: Valeur d'état non reconnue: '%s'. "
            "Valeurs acceptées: candidat, présélectionné, sélectionné, admis, attente, refusé.",
            row_idx, str(raw_value),
        ))
        return None

    def _normalize_bool_value(self, raw_value):
        """Normalize a boolean-like value from Excel/CSV to True/False.

        Returns True, False, or None if the value is not recognized.
        """
        if raw_value is None:
            return None

        if isinstance(raw_value, bool):
            return raw_value

        val = str(raw_value).strip().lower()
        if val in ('true', '1', 'oui', 'yes', 'o', 'vrai', 'ok', 'valide', 'validé', 'complet'):
            return True
        if val in ('false', '0', 'non', 'no', 'n', 'faux', 'incomplet', 'non valide', 'non validé'):
            return False

        return None
