#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import date

from odoo import fields, models, api
from odoo.exceptions import UserError
from odoo.fields import Domain


class MasterDashboard(models.Model):
    _name = "master.dashboard"
    _description = "Dashboard Gestion des Masters"
    _rec_name = "name"

    name = fields.Char(string="Nom", default="Dashboard Gestion des Masters")

    filter_annee_id = fields.Many2one(
        "master.annee",
        string="Année universitaire",
        default=lambda self: self._default_filter_annee(),
    )
    filter_filiere_id = fields.Many2one("master.filiere", string="Filière")
    filter_departement_id = fields.Many2one("master.departement", string="Département")

    scope_label = fields.Char(string="Périmètre", compute="_compute_scope_label")
    annee_courante_label = fields.Char(string="Année courante", compute="_compute_annee_courante_label")

    @api.depends("filter_annee_id")
    def _compute_annee_courante_label(self):
        for record in self:
            record.annee_courante_label = record.filter_annee_id.display_name if record.filter_annee_id else "2025/2026"

    @api.model
    def _default_filter_annee(self):
        return self.env["master.annee"].search(
            [("annee", "=", date(2025, 9, 1))],
            limit=1,
        )

    @api.model
    def get_current_year_label(self):
        annee = self.env["master.annee"].search(
            [("annee", "=", date(2025, 9, 1))],
            limit=1,
        )
        if annee:
            return annee.display_name
        return "2025/2026"
    
    # Statistiques globales
    total_filieres = fields.Integer(string="Total Filières", compute="_compute_stats")
    total_accreditations = fields.Integer(string="Total Accréditations", compute="_compute_stats")
    total_modules = fields.Integer(string="Total Modules", compute="_compute_stats")
    total_enseignants = fields.Integer(string="Total Enseignants", compute="_compute_stats")
    total_documents = fields.Integer(string="Total Documents", compute="_compute_stats")

    # Candidalistes
    total_candidalistes = fields.Integer(string="Total Candidalistes", compute="_compute_stats")
    total_candidalistes_valides = fields.Integer(string="Candidalistes Validés", compute="_compute_stats")
    total_candidalistes_normal = fields.Integer(string="Temps normal", compute="_compute_stats")
    total_candidalistes_amenage = fields.Integer(string="Temps aménagé", compute="_compute_stats")

    top_candidaliste_ids = fields.Many2many(
        'master.candidaliste',
        string='Top 10 mérite',
        compute='_compute_top_candidalistes',
    )

    candidalistes_state_candidat = fields.Integer(string="Candidats", compute="_compute_stats")
    candidalistes_state_preselectionne = fields.Integer(string="Présélectionnés", compute="_compute_stats")
    candidalistes_state_selectionne = fields.Integer(string="Sélectionnés", compute="_compute_stats")
    candidalistes_state_admis = fields.Integer(string="Admis", compute="_compute_stats")
    candidalistes_state_attente = fields.Integer(string="Liste d'attente", compute="_compute_stats")
    candidalistes_state_refuse = fields.Integer(string="Refusés", compute="_compute_stats")

    candidalistes_master = fields.Integer(string="Candidalistes Master", compute="_compute_stats")
    candidalistes_dca = fields.Integer(string="Candidalistes DCA", compute="_compute_stats")
    candidalistes_dcess = fields.Integer(string="Candidalistes DCESS", compute="_compute_stats")

    # Affectations & passations
    total_affectations = fields.Integer(string="Total Affectations", compute="_compute_stats")
    total_passations = fields.Integer(string="Total Passations", compute="_compute_stats")
    total_seances_economiques_2022_2024 = fields.Integer(
        string="Séances économiques 2022-2024",
        compute="_compute_stats",
    )
    total_conflits_economiques_2022_2024 = fields.Integer(
        string="Conflits économiques 2022-2024",
        compute="_compute_stats",
    )

    # Gestion économique
    total_paiements = fields.Integer(string="Total paiements", compute="_compute_stats")
    total_paiements_valides = fields.Integer(string="Paiements validés", compute="_compute_stats")
    total_paiements_payes = fields.Integer(string="Paiements payés", compute="_compute_stats")
    total_montant_paye = fields.Float(string="Montant total payé", compute="_compute_stats")
    total_heures_payees = fields.Float(string="Heures payées", compute="_compute_stats")
    total_replacements = fields.Integer(string="Total remplacements", compute="_compute_stats")
    total_replacements_en_cours = fields.Integer(string="Remplacements en cours", compute="_compute_stats")
    total_replacements_valides = fields.Integer(string="Remplacements validés", compute="_compute_stats")
    total_conflits_economiques = fields.Integer(string="Conflits économiques", compute="_compute_stats")
    total_conflits_economiques_resolus = fields.Integer(string="Conflits résolus", compute="_compute_stats")

    alert_modules_sans_affectation = fields.Integer(string="Modules sans affectation", compute="_compute_stats")
    alert_affectations_sans_documents = fields.Integer(string="Affectations sans documents", compute="_compute_stats")
    alert_passations_incompletes = fields.Integer(string="Passations incomplètes", compute="_compute_stats")
    alert_candidalistes_non_valides = fields.Integer(string="Candidalistes non validés", compute="_compute_stats")

    alert_candidalistes_dossier_incomplet = fields.Integer(
        string="Candidalistes - dossier incomplet",
        compute="_compute_stats",
    )
    alert_candidalistes_filiere_manquante = fields.Integer(
        string="Candidalistes - filière manquante",
        compute="_compute_stats",
    )
    alert_candidalistes_doublons_cne = fields.Integer(
        string="Candidalistes - doublons CNE",
        compute="_compute_stats",
    )
    alert_candidalistes_doublons_cin = fields.Integer(
        string="Candidalistes - doublons CIN",
        compute="_compute_stats",
    )
    alert_candidalistes_doublons_identite = fields.Integer(
        string="Candidalistes - doublons identité",
        compute="_compute_stats",
    )
    
    # Accréditations par état
    accr_brouillon = fields.Integer(string="Accréditions Brouillon", compute="_compute_stats")
    accr_validee = fields.Integer(string="Accréditions Validées", compute="_compute_stats")
    accr_accreditee = fields.Integer(string="Accréditions Accréditées", compute="_compute_stats")
    accr_renouvelee = fields.Integer(string="Accréditions Renouvelées", compute="_compute_stats")
    
    # Filières par état
    fil_brouillon = fields.Integer(string="Filières Brouillon", compute="_compute_stats")
    fil_validee = fields.Integer(string="Filières Validées", compute="_compute_stats")
    fil_accreditee = fields.Integer(string="Filières Accréditées", compute="_compute_stats")
    fil_renouvelee = fields.Integer(string="Filières Renouvelées", compute="_compute_stats")
    
    # Heures d'enseignement
    total_heures = fields.Integer(string="Total Heures Enseignement", compute="_compute_stats")

    total_diplomes = fields.Integer(string="Diplômes", compute="_compute_stats")
    total_diplomes_imprimes = fields.Integer(string="Diplômes imprimés", compute="_compute_stats")
    total_diplomes_imprimes_master = fields.Integer(string="Diplômes imprimés (Master)", compute="_compute_stats")
    total_diplomes_imprimes_dca = fields.Integer(string="Diplômes imprimés (DCA)", compute="_compute_stats")
    total_diplomes_imprimes_dcess = fields.Integer(string="Diplômes imprimés (DCESS)", compute="_compute_stats")

    # Emploi du temps & Salles
    total_seances = fields.Integer(string="Total séances", compute="_compute_stats")
    seances_planifiees = fields.Integer(string="Séances planifiées", compute="_compute_stats")
    seances_realisees = fields.Integer(string="Séances réalisées", compute="_compute_stats")
    seances_annulees = fields.Integer(string="Séances annulées", compute="_compute_stats")
    total_heures_seances = fields.Float(string="Heures de cours planifiées", compute="_compute_stats")
    total_salles = fields.Integer(string="Total salles", compute="_compute_stats")
    salles_actives = fields.Integer(string="Salles actives", compute="_compute_stats")
    salles_occupees_moyenne = fields.Float(string="Taux occupation moyen (%)", compute="_compute_stats")

    # Nouvelles alertes & stats
    alert_accreditations_a_renouveler = fields.Integer(string="Accréditations à renouveler", compute="_compute_stats")
    alert_modules_sans_enseignant = fields.Integer(string="Modules sans enseignant", compute="_compute_stats")
    alert_candidats_admis_non_valides = fields.Integer(string="Admis non validés", compute="_compute_stats")
    total_vh_modules = fields.Integer(string="VH totale modules", compute="_compute_stats")
    total_vh_realise = fields.Float(string="VH réalisée", compute="_compute_stats")
    taux_realisation_global = fields.Float(string="Taux réalisation global (%)", compute="_compute_stats")

    last_diplome_ids = fields.Many2many(
        "formation.diplome",
        string="Derniers diplômes imprimés",
        compute="_compute_last_diplomes",
    )
    
    # Progression workflow
    workflow_step = fields.Integer(string="Étape Workflow", default=1)
    workflow_message = fields.Char(string="Message Workflow", compute="_compute_workflow_message")
    
    @api.depends('filter_annee_id', 'filter_filiere_id', 'filter_departement_id')
    def _compute_stats(self):
        for record in self:
            has_filter = bool(record.filter_annee_id or record.filter_filiere_id or record.filter_departement_id)

            filiere_domain = record._domain_filieres()
            accr_domain = record._domain_accreditations()
            module_domain = record._domain_modules()
            candidaliste_domain = record._domain_candidalistes()
            affectation_domain = record._domain_affectations()
            passation_domain = record._domain_passations()

            Filiere = record.env['master.filiere']
            Accreditation = record.env['master.accreditation']
            Module = record.env['master.module']
            Candidaliste = record.env['master.candidaliste']
            Affectation = record.env['master.affectation']
            DocAffectation = record.env['master.document.affectation']

            # Totaux
            record.total_filieres = Filiere.search_count(filiere_domain)
            record.total_accreditations = Accreditation.search_count(accr_domain)
            record.total_modules = Module.search_count(module_domain)

            if not has_filter:
                record.total_enseignants = record.env['master.enseignant'].search_count([])
            else:
                teachers = Affectation.read_group(affectation_domain, ['enseignant_id'], ['enseignant_id'])
                record.total_enseignants = len(teachers)

            record.total_documents = record._compute_total_documents(has_filter, accr_domain, affectation_domain)

            # Candidalistes
            record.total_candidalistes = Candidaliste.search_count(candidaliste_domain)
            record.total_candidalistes_valides = Candidaliste.search_count(candidaliste_domain + [('valide_diplome', '=', True)])
            record.total_candidalistes_normal = Candidaliste.search_count(candidaliste_domain + [('temps_regime', '=', 'normal')])
            record.total_candidalistes_amenage = Candidaliste.search_count(candidaliste_domain + [('temps_regime', '=', 'amenage')])

            record.candidalistes_state_candidat = Candidaliste.search_count(candidaliste_domain + [('state', '=', 'candidat')])
            record.candidalistes_state_preselectionne = Candidaliste.search_count(candidaliste_domain + [('state', '=', 'présélectionné')])
            record.candidalistes_state_selectionne = Candidaliste.search_count(candidaliste_domain + [('state', '=', 'sélectionné')])
            record.candidalistes_state_admis = Candidaliste.search_count(candidaliste_domain + [('state', '=', 'admis')])
            record.candidalistes_state_attente = Candidaliste.search_count(candidaliste_domain + [('state', '=', 'attente')])
            record.candidalistes_state_refuse = Candidaliste.search_count(candidaliste_domain + [('state', '=', 'refusé')])

            record.candidalistes_master = Candidaliste.search_count(candidaliste_domain + [('filiere_id.cycle', '=', 'master')])
            record.candidalistes_dca = Candidaliste.search_count(candidaliste_domain + [('filiere_id.cycle', '=', 'dca')])
            record.candidalistes_dcess = Candidaliste.search_count(candidaliste_domain + [('filiere_id.cycle', '=', 'dcess')])

            # Affectations & passations
            record.total_affectations = Affectation.search_count(affectation_domain)
            record.total_passations = DocAffectation.search_count(passation_domain)

            record.alert_modules_sans_affectation = Module.search_count(module_domain + [('affectation_ids', '=', False)])
            record.alert_affectations_sans_documents = Affectation.search_count(affectation_domain + [('document_ids', '=', False)])
            record.alert_passations_incompletes = record.env['master.document.affectation'].search_count(
                record._domain_passations(include_only_complete=False) + [('enseignant_to_id', '=', False)]
            )
            record.alert_candidalistes_non_valides = Candidaliste.search_count(candidaliste_domain + [('valide_diplome', '=', False)])

            record.alert_candidalistes_dossier_incomplet = Candidaliste.search_count(
                candidaliste_domain + [('dossier_incomplet', '=', True)]
            )
            record.alert_candidalistes_filiere_manquante = Candidaliste.search_count(
                candidaliste_domain + [('filiere_id', '=', False)]
            )
            record.alert_candidalistes_doublons_cne = record._count_duplicate_records(
                'master.candidaliste',
                candidaliste_domain,
                'cne',
            )
            record.alert_candidalistes_doublons_cin = record._count_duplicate_records(
                'master.candidaliste',
                candidaliste_domain,
                'cin',
            )

            record.alert_candidalistes_doublons_identite = record._count_duplicate_identity(
                candidaliste_domain,
            )

            # Accréditations par état
            record.accr_brouillon = Accreditation.search_count(accr_domain + [('state', '=', 'brouillon')])
            record.accr_validee = Accreditation.search_count(accr_domain + [('state', '=', 'validee')])
            record.accr_accreditee = Accreditation.search_count(accr_domain + [('state', '=', 'accreditee')])
            record.accr_renouvelee = Accreditation.search_count(accr_domain + [('state', '=', 'renouvelee')])

            # Filières par état
            record.fil_brouillon = Filiere.search_count(filiere_domain + [('state', '=', 'brouillon')])
            record.fil_validee = Filiere.search_count(filiere_domain + [('state', '=', 'validee')])
            record.fil_accreditee = Filiere.search_count(filiere_domain + [('state', '=', 'accreditee')])
            record.fil_renouvelee = Filiere.search_count(filiere_domain + [('state', '=', 'renouvelee')])

            # Heures totales
            hours = Affectation.read_group(affectation_domain, ['volume_horaire_attribue:sum'], [])
            record.total_heures = (hours[0].get('volume_horaire_attribue_sum') or 0) if hours else 0

            diplome_domain = record._domain_diplomes()
            Diplome = record.env['formation.diplome']
            record.total_diplomes = Diplome.search_count(diplome_domain)
            record.total_diplomes_imprimes = Diplome.search_count(diplome_domain + [('state', '=', 'imprime')])
            record.total_diplomes_imprimes_master = Diplome.search_count(
                diplome_domain + [('state', '=', 'imprime'), ('cycle', '=', 'master')]
            )
            record.total_diplomes_imprimes_dca = Diplome.search_count(
                diplome_domain + [('state', '=', 'imprime'), ('cycle', '=', 'dca')]
            )
            record.total_diplomes_imprimes_dcess = Diplome.search_count(
                diplome_domain + [('state', '=', 'imprime'), ('cycle', '=', 'dcess')]
            )

            # Emploi du temps & Salles
            EmploiTemps = record.env['master.emploi.temps']
            Salle = record.env['master.salle']
            seance_domain = record._domain_seances()

            record.total_seances = EmploiTemps.search_count(seance_domain)
            record.seances_planifiees = EmploiTemps.search_count(seance_domain + [('state', '=', 'planifie')])
            record.seances_realisees = EmploiTemps.search_count(seance_domain + [('state', '=', 'realise')])
            record.seances_annulees = EmploiTemps.search_count(seance_domain + [('state', '=', 'annule')])

            seances = EmploiTemps.search(seance_domain + [('state', '!=', 'annule')])
            record.total_heures_seances = sum(s.duree for s in seances)

            salle_domain = []
            record.total_salles = Salle.search_count(salle_domain)
            record.salles_actives = Salle.search_count(salle_domain + [('active', '=', True)])

            if record.total_salles > 0 and seances:
                occupied_salles = len(set(s.salle_id.id for s in seances if s.salle_id))
                record.salles_occupees_moyenne = round((occupied_salles / record.total_salles) * 100, 1)
            else:
                record.salles_occupees_moyenne = 0.0

            # Nouvelles alertes & stats
            record.alert_accreditations_a_renouveler = Accreditation.search_count(
                accr_domain + [('state', 'in', ['brouillon', 'validee'])]
            )
            record.alert_modules_sans_enseignant = Module.search_count(
                module_domain + [('affectation_ids', '=', False)]
            )
            record.alert_candidats_admis_non_valides = Candidaliste.search_count(
                candidaliste_domain + [('state', '=', 'admis'), ('valide_diplome', '=', False)]
            )

            vh_data = Module.read_group(module_domain, ['vh_global:sum'], [])
            record.total_vh_modules = (vh_data[0].get('vh_global_sum') or 0) if vh_data else 0

            seances_realisees = EmploiTemps.search(seance_domain + [('state', '=', 'realise')])
            record.total_vh_realise = sum(s.duree for s in seances_realisees)

            if record.total_vh_modules > 0:
                record.taux_realisation_global = round((record.total_vh_realise / record.total_vh_modules) * 100, 1)
            else:
                record.taux_realisation_global = 0.0

            record.total_seances_economiques_2022_2024 = EmploiTemps.search_count(
                record._domain_economique_2022_2024_sessions()
            )
            record.total_conflits_economiques_2022_2024 = record.env['master.document.affectation'].search_count(
                record._domain_economique_2022_2024_conflicts()
            )

            # Gestion économique
            Payment = record.env['master.economic.payment']
            Replacement = record.env['master.economic.replacement']
            Conflict = record.env['master.economic.conflict']

            record.total_paiements = Payment.search_count([])
            record.total_paiements_valides = Payment.search_count([('state', '=', 'validated')])
            record.total_paiements_payes = Payment.search_count([('state', '=', 'paid')])
            paid_payments = Payment.search([('state', '=', 'paid')])
            record.total_montant_paye = sum(p.total_montant for p in paid_payments)
            record.total_heures_payees = sum(p.total_heures for p in paid_payments)

            record.total_replacements = Replacement.search_count([])
            record.total_replacements_en_cours = Replacement.search_count([('state', 'in', ['coordinator', 'dean', 'replacement'])])
            record.total_replacements_valides = Replacement.search_count([('state', '=', 'validated')])

            record.total_conflits_economiques = Conflict.search_count([])
            record.total_conflits_economiques_resolus = Conflict.search_count([('state', '=', 'resolved')])

    @api.depends('filter_annee_id', 'filter_filiere_id', 'filter_departement_id')
    def _compute_last_diplomes(self):
        Diplome = self.env['formation.diplome']
        for record in self:
            domain = record._domain_diplomes() + [('state', '=', 'imprime')]
            record.last_diplome_ids = [(6, 0, Diplome.search(domain, order='date_delivrance desc, id desc', limit=8).ids)]

    @api.depends('filter_annee_id', 'filter_filiere_id', 'filter_departement_id')
    def _compute_top_candidalistes(self):
        Candidaliste = self.env['master.candidaliste']
        for record in self:
            domain = record._domain_candidalistes()
            top_ids = Candidaliste.search(
                domain,
                order='score_merite desc, nom asc, prenom asc, id asc',
                limit=10,
            ).ids
            record.top_candidaliste_ids = [(6, 0, top_ids)]

    def _domain_diplomes(self):
        domain = []
        if self.filter_filiere_id:
            domain.append(('filiere_id', '=', self.filter_filiere_id.id))
        elif self.filter_departement_id:
            domain.append(('filiere_id.departement_id', '=', self.filter_departement_id.id))
        if self.filter_annee_id and self.filter_annee_id.annee:
            year = self.filter_annee_id.annee.year
            variants = [f"{year}/{year + 1}", f"{year}-{year + 1}"]
            domain.append(('annee_universitaire', 'in', variants))
        return domain

    def _domain_seances(self):
        self.ensure_one()
        domain = []
        if self.filter_filiere_id:
            domain.append(('filiere_id', '=', self.filter_filiere_id.id))
        elif self.filter_departement_id:
            domain.append(('departement_id', '=', self.filter_departement_id.id))
        if self.filter_annee_id:
            domain.append(('annee_id', '=', self.filter_annee_id.id))
        return domain

    def _domain_economique_2022_2024_sessions(self):
        self.ensure_one()
        departement_ids = self.env['master.departement'].search([('nom', 'ilike', 'econom')]).ids
        domain = [
            ('state', '!=', 'annule'),
            ('date', '>=', date(2022, 1, 1)),
            ('date', '<=', date(2024, 12, 31)),
        ]
        if departement_ids:
            domain.append(('departement_id', 'in', departement_ids))
        else:
            domain.append(('departement_id', '!=', False))
        return domain

    def _domain_economique_2022_2024_conflicts(self):
        self.ensure_one()
        departement_ids = self.env['master.departement'].search([('nom', 'ilike', 'econom')]).ids
        domain = [
            ('type_document', 'in', ['passation', 'resignation', 'renonciation']),
            ('date_creation', '>=', date(2022, 1, 1)),
            ('date_creation', '<=', date(2024, 12, 31)),
        ]
        if departement_ids:
            domain.append(('module_id.filiere_id.departement_id', 'in', departement_ids))
        else:
            domain.append(('module_id.filiere_id.departement_id', '!=', False))
        return domain

    def _domain_economique_scope(self):
        self.ensure_one()
        departement_ids = self.env['master.departement'].search([('nom', 'ilike', 'econom')]).ids
        if not departement_ids:
            return [('id', '=', 0)]
        return [('departement_id', 'in', departement_ids)]

    def _get_economic_department(self):
        self.ensure_one()
        department = self.env['master.departement'].search([('nom', 'ilike', 'econom')], limit=1)
        if department:
            return department
        return self.filter_departement_id

    def action_voir_diplomes(self):
        self.ensure_one()
        kanban_view_id = self.env.ref('gestion_des_masters.view_formation_diplome_kanban').id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Diplômes',
            'res_model': 'formation.diplome',
            'view_mode': 'kanban,list,form',
            'views': [(kanban_view_id, 'kanban'), (False, 'list'), (False, 'form')],
            'target': 'current',
            'domain': self._domain_diplomes(),
            'context': dict(self.env.context or {}),
        }

    def action_voir_diplomes_imprimes(self):
        self.ensure_one()
        kanban_view_id = self.env.ref('gestion_des_masters.view_formation_diplome_kanban').id
        domain = self._domain_diplomes() + [('state', '=', 'imprime')]
        return {
            'type': 'ir.actions.act_window',
            'name': 'Diplômes imprimés',
            'res_model': 'formation.diplome',
            'view_mode': 'kanban,list,form',
            'views': [(kanban_view_id, 'kanban'), (False, 'list'), (False, 'form')],
            'target': 'current',
            'domain': domain,
            'context': dict(self.env.context or {}),
        }

    def action_voir_diplomes_imprimes_master(self):
        self.ensure_one()
        kanban_view_id = self.env.ref('gestion_des_masters.view_formation_diplome_kanban').id
        domain = self._domain_diplomes() + [('state', '=', 'imprime'), ('cycle', '=', 'master')]
        return {
            'type': 'ir.actions.act_window',
            'name': 'Diplômes imprimés (Master)',
            'res_model': 'formation.diplome',
            'view_mode': 'kanban,list,form',
            'views': [(kanban_view_id, 'kanban'), (False, 'list'), (False, 'form')],
            'target': 'current',
            'domain': domain,
            'context': dict(self.env.context or {}, default_cycle='master'),
        }

    def action_voir_diplomes_imprimes_dca(self):
        self.ensure_one()
        kanban_view_id = self.env.ref('gestion_des_masters.view_formation_diplome_kanban').id
        domain = self._domain_diplomes() + [('state', '=', 'imprime'), ('cycle', '=', 'dca')]
        return {
            'type': 'ir.actions.act_window',
            'name': 'Diplômes imprimés (DCA)',
            'res_model': 'formation.diplome',
            'view_mode': 'kanban,list,form',
            'views': [(kanban_view_id, 'kanban'), (False, 'list'), (False, 'form')],
            'target': 'current',
            'domain': domain,
            'context': dict(self.env.context or {}, default_cycle='dca'),
        }

    def action_voir_diplomes_imprimes_dcess(self):
        self.ensure_one()
        kanban_view_id = self.env.ref('gestion_des_masters.view_formation_diplome_kanban').id
        domain = self._domain_diplomes() + [('state', '=', 'imprime'), ('cycle', '=', 'dcess')]
        return {
            'type': 'ir.actions.act_window',
            'name': 'Diplômes imprimés (DCESS)',
            'res_model': 'formation.diplome',
            'view_mode': 'kanban,list,form',
            'views': [(kanban_view_id, 'kanban'), (False, 'list'), (False, 'form')],
            'target': 'current',
            'domain': domain,
            'context': dict(self.env.context or {}, default_cycle='dcess'),
        }

    @api.depends('filter_annee_id', 'filter_filiere_id', 'filter_departement_id')
    def _compute_scope_label(self):
        for record in self:
            parts = []
            if record.filter_departement_id:
                parts.append(f"Département : {record.filter_departement_id.display_name}")
            if record.filter_annee_id:
                parts.append(f"Année : {record.filter_annee_id.display_name}")
            if record.filter_filiere_id:
                parts.append(f"Filière : {record.filter_filiere_id.display_name}")
            record.scope_label = " | ".join(parts) if parts else "Tous"

    def action_quick_modules_scope(self):
        self.ensure_one()
        return self.action_voir_modules()

    def action_quick_candidalistes_scope(self):
        self.ensure_one()
        return self.action_voir_candidalistes()

    def action_quick_passations_scope(self):
        self.ensure_one()
        return self.action_voir_passations()

    def action_quick_conflits_scope(self):
        self.ensure_one()
        return self.action_voir_conflits()

    def action_quick_economie_scope(self):
        self.ensure_one()
        return self.action_voir_conflits_economiques_2022_2024()

    @api.onchange('filter_filiere_id')
    def _onchange_filter_filiere_id(self):
        for record in self:
            if record.filter_filiere_id and record.filter_filiere_id.accreditation_id and record.filter_filiere_id.accreditation_id.annee_id:
                record.filter_annee_id = record.filter_filiere_id.accreditation_id.annee_id

    @api.onchange('filter_departement_id')
    def _onchange_filter_departement_id(self):
        for record in self:
            if record.filter_filiere_id and record.filter_filiere_id.departement_id != record.filter_departement_id:
                record.filter_filiere_id = False

    @api.onchange('filter_annee_id')
    def _onchange_filter_annee_id(self):
        for record in self:
            if (
                record.filter_filiere_id
                and record.filter_annee_id
                and record.filter_filiere_id.accreditation_id
                and record.filter_filiere_id.accreditation_id.annee_id
                and record.filter_filiere_id.accreditation_id.annee_id != record.filter_annee_id
            ):
                record.filter_filiere_id = False

    def action_reset_filters(self):
        self.ensure_one()
        self.write({'filter_annee_id': False, 'filter_filiere_id': False, 'filter_departement_id': False})
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'master.dashboard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'current',
        }

    def _get_filtered_filiere_ids(self):
        self.ensure_one()
        if self.filter_filiere_id:
            return [self.filter_filiere_id.id]
        domain = []
        if self.filter_departement_id:
            domain.append(('departement_id', '=', self.filter_departement_id.id))
        if self.filter_annee_id:
            domain.append(('accreditation_id.annee_id', '=', self.filter_annee_id.id))
        if not domain:
            return []
        return self.env['master.filiere'].search(domain).ids

    def _domain_filieres(self):
        self.ensure_one()
        if not (self.filter_annee_id or self.filter_filiere_id or self.filter_departement_id):
            return []
        filiere_ids = self._get_filtered_filiere_ids()
        if not filiere_ids:
            return [('id', '=', 0)]
        return [('id', 'in', filiere_ids)]

    def _domain_accreditations(self):
        self.ensure_one()
        if self.filter_filiere_id:
            return [('filiere_id', '=', self.filter_filiere_id.id)]
        filiere_ids = self._get_filtered_filiere_ids()
        if filiere_ids:
            return [('filiere_id', 'in', filiere_ids)]
        if self.filter_annee_id:
            return [('annee_id', '=', self.filter_annee_id.id)]
        return []

    def _domain_modules(self):
        self.ensure_one()
        if self.filter_filiere_id:
            return [('filiere_id', '=', self.filter_filiere_id.id)]
        filiere_ids = self._get_filtered_filiere_ids()
        if filiere_ids:
            return [('filiere_id', 'in', filiere_ids)]
        if self.filter_annee_id:
            return [('annee_id', '=', self.filter_annee_id.id)]
        return []

    def _domain_candidalistes(self):
        self.ensure_one()
        if self.filter_filiere_id:
            return [('filiere_id', '=', self.filter_filiere_id.id)]
        filiere_ids = self._get_filtered_filiere_ids()
        if filiere_ids:
            return [('filiere_id', 'in', filiere_ids)]
        if self.filter_annee_id:
            return [('filiere_id', 'in', self.env['master.filiere'].search([('accreditation_id.annee_id', '=', self.filter_annee_id.id)]).ids)]
        return []

    def _domain_affectations(self):
        self.ensure_one()
        filiere_ids = self._get_filtered_filiere_ids()
        if filiere_ids:
            return [('module_id.filiere_id', 'in', filiere_ids)]
        return []

    def _domain_passations(self, include_only_complete=True):
        self.ensure_one()
        domain = [('type_document', '=', 'passation')]
        if include_only_complete:
            domain.append(('enseignant_to_id', '!=', False))
        filiere_ids = self._get_filtered_filiere_ids()
        if filiere_ids:
            domain.append(('module_id.filiere_id', 'in', filiere_ids))
        return domain

    def _domain_conflicts(self):
        self.ensure_one()
        domain = [('type_document', 'in', ['passation', 'resignation', 'renonciation'])]
        filiere_ids = self._get_filtered_filiere_ids()
        if filiere_ids:
            domain.append(('module_id.filiere_id', 'in', filiere_ids))
        return domain

    def _domain_autre_documents(self):
        self.ensure_one()
        filiere_ids = self._get_filtered_filiere_ids()
        if filiere_ids:
            return [('filiere_id', 'in', filiere_ids)]
        domain = []
        if self.filter_departement_id:
            domain.append(('filiere_id.departement_id', '=', self.filter_departement_id.id))
        if self.filter_annee_id:
            domain.append(('accreditation_id.annee_id', '=', self.filter_annee_id.id))
        return domain

    def _count_duplicate_records(self, model_name, base_domain, field_name):
        Model = self.env[model_name]
        groups = Model.read_group(
            list(base_domain or []) + [(field_name, '!=', False)],
            [field_name],
            [field_name],
        )
        return sum(g.get('__count', 0) for g in groups if (g.get('__count', 0) or 0) > 1)

    def _get_duplicate_values(self, model_name, base_domain, field_name):
        Model = self.env[model_name]
        groups = Model.read_group(
            list(base_domain or []) + [(field_name, '!=', False)],
            [field_name],
            [field_name],
        )
        return [g.get(field_name) for g in groups if (g.get('__count', 0) or 0) > 1 and g.get(field_name)]

    def _count_duplicate_identity(self, candidaliste_domain):
        Candidaliste = self.env['master.candidaliste']
        groups = Candidaliste.read_group(
            list(candidaliste_domain or [])
            + [
                ('nom', '!=', False),
                ('prenom', '!=', False),
                ('date_naissance', '!=', False),
            ],
            ['nom', 'prenom', 'date_naissance'],
            ['nom', 'prenom', 'date_naissance'],
        )
        return sum((g.get('__count', 0) or 0) for g in groups if (g.get('__count', 0) or 0) > 1)

    def _get_duplicate_identity_groups(self, candidaliste_domain):
        Candidaliste = self.env['master.candidaliste']
        groups = Candidaliste.read_group(
            list(candidaliste_domain or [])
            + [
                ('nom', '!=', False),
                ('prenom', '!=', False),
                ('date_naissance', '!=', False),
            ],
            ['nom', 'prenom', 'date_naissance'],
            ['nom', 'prenom', 'date_naissance'],
        )
        return [
            (g.get('nom'), g.get('prenom'), g.get('date_naissance'))
            for g in groups
            if (g.get('__count', 0) or 0) > 1
        ]

    def _action_voir_candidalistes(self, name, domain=None, context=None):
        self.ensure_one()
        kanban_view_id = self.env.ref('gestion_des_masters.view_master_candidaliste_kanban').id
        search_view_id = self.env.ref('gestion_des_masters.view_master_candidaliste_search').id
        ctx = dict(self.env.context or {})
        if not (context and 'search_default_group_by_state' in context) and 'search_default_group_by_state' not in ctx:
            ctx['search_default_group_by_state'] = 1
        if context:
            ctx.update(context)
        dom = domain if domain is not None else self._domain_candidalistes()
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': 'master.candidaliste',
            'view_mode': 'kanban,list,form',
            'views': [(kanban_view_id, 'kanban'), (False, 'list'), (False, 'form')],
            'target': 'current',
            'domain': dom,
            'context': ctx,
            'search_view_id': search_view_id,
        }

    def _compute_total_documents(self, has_filter, accr_domain, affectation_domain):
        Attachment = self.env['ir.attachment']

        if not has_filter:
            return Attachment.search_count([
                ('type', '=', 'binary'),
                ('res_field', '=', 'fichier'),
                ('res_model', 'in', [
                    'master.document.accreditation',
                    'master.document.enseignant',
                    'master.document.affectation',
                    'master.autre.document',
                ]),
            ])

        Accreditation = self.env['master.accreditation']
        Affectation = self.env['master.affectation']

        accr_ids = Accreditation.search(accr_domain).ids
        affectation_ids = Affectation.search(affectation_domain).ids

        teacher_groups = Affectation.read_group(affectation_domain, ['enseignant_id'], ['enseignant_id'])
        teacher_ids = [g['enseignant_id'][0] for g in teacher_groups if g.get('enseignant_id')]

        acc_doc_ids = self.env['master.document.accreditation'].search([
            ('accreditation_id', 'in', accr_ids)
        ]).ids if accr_ids else []
        aff_doc_ids = self.env['master.document.affectation'].search([
            ('affectation_id', 'in', affectation_ids)
        ]).ids if affectation_ids else []
        ens_doc_ids = self.env['master.document.enseignant'].search([
            ('enseignant_id', 'in', teacher_ids)
        ]).ids if teacher_ids else []

        autre_domain = self._domain_autre_documents()
        autre_doc_ids = self.env['master.autre.document'].search(autre_domain).ids if autre_domain else []

        total = 0
        if acc_doc_ids:
            total += Attachment.search_count([
                ('type', '=', 'binary'),
                ('res_field', '=', 'fichier'),
                ('res_model', '=', 'master.document.accreditation'),
                ('res_id', 'in', acc_doc_ids),
            ])
        if ens_doc_ids:
            total += Attachment.search_count([
                ('type', '=', 'binary'),
                ('res_field', '=', 'fichier'),
                ('res_model', '=', 'master.document.enseignant'),
                ('res_id', 'in', ens_doc_ids),
            ])
        if aff_doc_ids:
            total += Attachment.search_count([
                ('type', '=', 'binary'),
                ('res_field', '=', 'fichier'),
                ('res_model', '=', 'master.document.affectation'),
                ('res_id', 'in', aff_doc_ids),
            ])
        if autre_doc_ids:
            total += Attachment.search_count([
                ('type', '=', 'binary'),
                ('res_field', '=', 'fichier'),
                ('res_model', '=', 'master.autre.document'),
                ('res_id', 'in', autre_doc_ids),
            ])

        return total
    
    @api.depends('workflow_step')
    def _compute_workflow_message(self):
        messages = {
            1: "📝 Étape 1/5: Créez une filière",
            2: "📋 Étape 2/5: Ajoutez une accréditation",
            3: "📚 Étape 3/5: Créez les modules",
            4: "👨‍🏫 Étape 4/5: Ajoutez les enseignants",
            5: "📄 Étape 5/5: Uploadez les documents",
        }

        for record in self:
            record.workflow_message = messages.get(record.workflow_step, "✅ Processus complet!")
    
    def action_workflow_step(self):
        self.ensure_one()
        actions = {
            1: self.action_creer_filiere,
            2: self.action_creer_accreditation,
            3: self.action_creer_module,
            4: self.action_creer_enseignant,
            5: self.action_ajouter_document,
        }
        return actions.get(self.workflow_step, self.action_creer_filiere)()

    def action_next_step(self):
        self.ensure_one()
        if self.workflow_step < 5:
            self.workflow_step += 1
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'master.dashboard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'current',
        }
    
    def action_prev_step(self):
        self.ensure_one()
        if self.workflow_step > 1:
            self.workflow_step -= 1
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'master.dashboard',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'current',
        }
    
    def action_creer_filiere(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouvelle Filière',
            'res_model': 'master.filiere',
            'view_mode': 'form',
            'target': 'current',
        }
    
    def action_creer_accreditation(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouvelle Accréditation',
            'res_model': 'master.accreditation',
            'view_mode': 'form',
            'target': 'current',
            'context': {'default_annee_id': self.filter_annee_id.id} if self.filter_annee_id else {},
        }
    
    def action_creer_module(self):
        self.ensure_one()
        context = {}
        if self.filter_filiere_id:
            context['default_filiere_id'] = self.filter_filiere_id.id
            if self.filter_filiere_id.accreditation_id:
                context['default_accreditation_id'] = self.filter_filiere_id.accreditation_id.id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouveau Module',
            'res_model': 'master.module',
            'view_mode': 'form',
            'target': 'current',
            'context': context,
        }
    
    def action_creer_enseignant(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouvel Enseignant',
            'res_model': 'master.enseignant',
            'view_mode': 'form',
            'target': 'current',
        }
    
    def action_ajouter_document(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nouveau Document',
            'res_model': 'master.document.accreditation',
            'view_mode': 'form',
            'target': 'current',
            'context': {'default_annee_id': self.filter_annee_id.id} if self.filter_annee_id else {},
        }
    
    def action_voir_filieres(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Filières',
            'res_model': 'master.filiere',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_filieres(),
        }
    
    def action_voir_accreditations(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Accréditations',
            'res_model': 'master.accreditation',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_accreditations(),
        }

    def action_voir_accreditations_brouillon(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Accréditations (Brouillon)',
            'res_model': 'master.accreditation',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_accreditations() + [('state', '=', 'brouillon')],
        }

    def action_voir_accreditations_validees(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Accréditations (Validées)',
            'res_model': 'master.accreditation',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_accreditations() + [('state', '=', 'validee')],
        }

    def action_voir_accreditations_accreditees(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Accréditations (Accréditées)',
            'res_model': 'master.accreditation',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_accreditations() + [('state', '=', 'accreditee')],
        }

    def action_voir_accreditations_renouvelees(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Accréditations (Renouvelées)',
            'res_model': 'master.accreditation',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_accreditations() + [('state', '=', 'renouvelee')],
        }

    def action_voir_filieres_brouillon(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Filières (Brouillon)',
            'res_model': 'master.filiere',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_filieres() + [('state', '=', 'brouillon')],
        }

    def action_voir_filieres_validees(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Filières (Validées)',
            'res_model': 'master.filiere',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_filieres() + [('state', '=', 'validee')],
        }

    def action_voir_filieres_accreditees(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Filières (Accréditées)',
            'res_model': 'master.filiere',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_filieres() + [('state', '=', 'accreditee')],
        }

    def action_voir_filieres_renouvelees(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Filières (Renouvelées)',
            'res_model': 'master.filiere',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_filieres() + [('state', '=', 'renouvelee')],
        }

    def action_voir_modules(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Modules',
            'res_model': 'master.module',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_modules(),
        }

    def action_voir_enseignants(self):
        self.ensure_one()
        if not (self.filter_annee_id or self.filter_filiere_id or self.filter_departement_id):
            domain = []
        else:
            affectation_domain = self._domain_affectations()
            teacher_ids = self.env['master.affectation'].search(affectation_domain).mapped('enseignant_id').ids
            domain = [('id', 'in', teacher_ids)] if teacher_ids else [('id', '=', 0)]
        return {
            'type': 'ir.actions.act_window',
            'name': 'Enseignants',
            'res_model': 'master.enseignant',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': domain,
        }

    def action_voir_documents(self):
        self.ensure_one()

        base_domain = [
            ('type', '=', 'binary'),
            ('res_field', '=', 'fichier'),
        ]

        if not (self.filter_annee_id or self.filter_filiere_id or self.filter_departement_id):
            domain = base_domain + [
                ('res_model', 'in', [
                    'master.document.accreditation',
                    'master.document.enseignant',
                    'master.document.affectation',
                    'master.autre.document',
                ]),
            ]
        else:
            accr_domain = self._domain_accreditations()
            affectation_domain = self._domain_affectations()

            Accreditation = self.env['master.accreditation']
            Affectation = self.env['master.affectation']

            accr_ids = Accreditation.search(accr_domain).ids
            affectation_ids = Affectation.search(affectation_domain).ids

            teacher_groups = Affectation.read_group(affectation_domain, ['enseignant_id'], ['enseignant_id'])
            teacher_ids = [g['enseignant_id'][0] for g in teacher_groups if g.get('enseignant_id')]

            acc_doc_ids = self.env['master.document.accreditation'].search([
                ('accreditation_id', 'in', accr_ids)
            ]).ids if accr_ids else []
            aff_doc_ids = self.env['master.document.affectation'].search([
                ('affectation_id', 'in', affectation_ids)
            ]).ids if affectation_ids else []
            ens_doc_ids = self.env['master.document.enseignant'].search([
                ('enseignant_id', 'in', teacher_ids)
            ]).ids if teacher_ids else []

            autre_domain = self._domain_autre_documents()
            autre_doc_ids = self.env['master.autre.document'].search(autre_domain).ids if autre_domain else []

            clauses = []
            if acc_doc_ids:
                clauses.append([('res_model', '=', 'master.document.accreditation'), ('res_id', 'in', acc_doc_ids)])
            if ens_doc_ids:
                clauses.append([('res_model', '=', 'master.document.enseignant'), ('res_id', 'in', ens_doc_ids)])
            if aff_doc_ids:
                clauses.append([('res_model', '=', 'master.document.affectation'), ('res_id', 'in', aff_doc_ids)])
            if autre_doc_ids:
                clauses.append([('res_model', '=', 'master.autre.document'), ('res_id', 'in', autre_doc_ids)])

            if not clauses:
                domain = base_domain + [('id', '=', 0)]
            else:
                domain = base_domain + list(Domain.OR(clauses))

        return {
            'type': 'ir.actions.act_window',
            'name': 'Documents (Tous)',
            'res_model': 'ir.attachment',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': domain,
            'context': {'group_by': ['res_model']},
        }

    def action_voir_heures(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Heures d\'enseignement',
            'res_model': 'master.affectation',
            'view_mode': 'pivot,list,form',
            'target': 'current',
            'domain': self._domain_affectations(),
            'context': {
                'group_by': ['enseignant_id'],
                'search_default_group_by_enseignant_id': 1,
            },
        }

    def action_voir_candidalistes(self):
        self.ensure_one()
        return self._action_voir_candidalistes('Candidalistes')

    def action_voir_candidalistes_valides(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes (Validés)',
            domain=self._domain_candidalistes() + [('valide_diplome', '=', True)],
            context={'search_default_valide_diplome': 1},
        )

    def action_voir_candidalistes_amenage(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes (Temps aménagé)',
            domain=self._domain_candidalistes() + [('temps_regime', '=', 'amenage')],
            context={'search_default_temps_amenage': 1},
        )

    def action_voir_candidalistes_normal(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes (Temps normal)',
            domain=self._domain_candidalistes() + [('temps_regime', '=', 'normal')],
            context={'search_default_temps_normal': 1},
        )

    def action_voir_candidalistes_dca_dcess(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes (DCA / DCESS)',
            domain=self._domain_candidalistes() + [('filiere_id.cycle', 'in', ['dca', 'dcess'])],
        )

    def action_voir_candidalistes_master(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes (Master)',
            domain=self._domain_candidalistes() + [('filiere_id.cycle', '=', 'master')],
            context={'default_cycle': 'master'},
        )

    def action_voir_candidalistes_dca(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes (DCA)',
            domain=self._domain_candidalistes() + [('filiere_id.cycle', '=', 'dca')],
            context={'default_cycle': 'dca'},
        )

    def action_voir_candidalistes_dcess(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes (DCESS)',
            domain=self._domain_candidalistes() + [('filiere_id.cycle', '=', 'dcess')],
            context={'default_cycle': 'dcess'},
        )

    def action_voir_passations(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Documents de passation',
            'res_model': 'master.document.affectation',
            'view_mode': 'pivot,graph,list,form',
            'target': 'current',
            'domain': self._domain_passations(),
            'context': {'group_by': ['module_id'], 'search_default_group_by_module_id': 1},
        }

    def action_voir_conflits(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Conflits & Remplacements',
            'res_model': 'master.document.affectation',
            'view_mode': 'pivot,graph,list,form',
            'target': 'current',
            'domain': self._domain_conflicts(),
            'context': {'group_by': ['module_id', 'type_document'], 'search_default_group_by_module_id': 1},
        }

    def action_voir_conflits_economiques_2022_2024(self):
        self.ensure_one()
        department = self._get_economic_department()
        domain = self._domain_economique_2022_2024_conflicts()
        if department:
            domain = [('module_id.filiere_id.departement_id', '=', department.id)] + domain
        return {
            'type': 'ir.actions.act_window',
            'name': 'Conflits économiques 2022-2024',
            'res_model': 'master.document.affectation',
            'view_mode': 'pivot,graph,list,form',
            'target': 'current',
            'domain': domain,
            'context': {'group_by': ['module_id', 'date_creation'], 'search_default_group_by_module_id': 1},
        }

    def action_voir_seances_economiques_2022_2024(self):
        self.ensure_one()
        department = self._get_economic_department()
        domain = self._domain_economique_2022_2024_sessions()
        if department:
            domain = [('departement_id', '=', department.id)] + domain
        return {
            'type': 'ir.actions.act_window',
            'name': 'Séances économiques 2022-2024',
            'res_model': 'master.emploi.temps',
            'view_mode': 'calendar,list,form,pivot,graph',
            'target': 'current',
            'domain': domain,
            'context': {'group_by': ['module_id', 'enseignant_id'], 'search_default_group_by_module_id': 1},
        }

    def action_voir_affectations(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Affectations',
            'res_model': 'master.affectation',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_affectations(),
        }

    def action_voir_modules_sans_affectation(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Modules sans affectation',
            'res_model': 'master.module',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_modules() + [('affectation_ids', '=', False)],
            'context': {'group_by': ['filiere_id']},
        }

    def action_voir_affectations_sans_documents(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Affectations sans documents',
            'res_model': 'master.affectation',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_affectations() + [('document_ids', '=', False)],
            'context': {'group_by': ['module_id']},
        }

    def action_voir_passations_incompletes(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Passations incomplètes',
            'res_model': 'master.document.affectation',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': self._domain_passations(include_only_complete=False) + [('enseignant_to_id', '=', False)],
            'context': {'group_by': ['module_id']},
        }

    def action_voir_candidalistes_non_valides(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes non validés',
            domain=self._domain_candidalistes() + [('valide_diplome', '=', False)],
            context={'search_default_non_valide_diplome': 1},
        )

    def action_voir_candidalistes_state_candidat(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes - Candidats',
            domain=self._domain_candidalistes() + [('state', '=', 'candidat')],
        )

    def action_voir_candidalistes_state_preselectionne(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes - Présélectionnés',
            domain=self._domain_candidalistes() + [('state', '=', 'présélectionné')],
        )

    def action_voir_candidalistes_state_selectionne(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes - Sélectionnés',
            domain=self._domain_candidalistes() + [('state', '=', 'sélectionné')],
        )

    def action_voir_candidalistes_state_admis(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes - Admis',
            domain=self._domain_candidalistes() + [('state', '=', 'admis')],
        )

    def action_voir_candidalistes_state_attente(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            "Candidalistes - Liste d'attente",
            domain=self._domain_candidalistes() + [('state', '=', 'attente')],
        )

    def action_voir_candidalistes_state_refuse(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes - Refusés',
            domain=self._domain_candidalistes() + [('state', '=', 'refusé')],
        )

    def action_voir_candidalistes_top_merite(self):
        self.ensure_one()
        Candidaliste = self.env['master.candidaliste']
        domain = self._domain_candidalistes()
        records = Candidaliste.search(domain, order='score_merite desc, nom asc, prenom asc, id asc', limit=20)

        kanban_view_id = self.env.ref('gestion_des_masters.view_master_candidaliste_kanban').id
        search_view_id = self.env.ref('gestion_des_masters.view_master_candidaliste_search').id

        ctx = dict(self.env.context or {})
        ctx.update({'default_order': 'score_merite desc, nom asc, prenom asc, id asc'})

        return {
            'type': 'ir.actions.act_window',
            'name': 'Top 20 Candidalistes (mérite)',
            'res_model': 'master.candidaliste',
            'view_mode': 'list,kanban,form',
            'views': [(False, 'list'), (kanban_view_id, 'kanban'), (False, 'form')],
            'target': 'current',
            'domain': [('id', 'in', records.ids)] if records else [('id', '=', 0)],
            'context': ctx,
            'search_view_id': search_view_id,
        }

    def action_voir_candidalistes_dossier_incomplet(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes - dossier incomplet',
            domain=self._domain_candidalistes() + [('dossier_incomplet', '=', True)],
            context={'search_default_dossier_incomplet': 1},
        )

    def action_voir_candidalistes_filiere_manquante(self):
        self.ensure_one()
        return self._action_voir_candidalistes(
            'Candidalistes - filière manquante',
            domain=self._domain_candidalistes() + [('filiere_id', '=', False)],
            context={'search_default_filiere_manquante': 1},
        )

    def action_voir_candidalistes_doublons_cne(self):
        self.ensure_one()
        dup_values = self._get_duplicate_values('master.candidaliste', self._domain_candidalistes(), 'cne')
        domain = self._domain_candidalistes() + [('cne', 'in', dup_values)] if dup_values else [('id', '=', 0)]
        return self._action_voir_candidalistes('Candidalistes - doublons CNE', domain=domain)

    def action_voir_candidalistes_doublons_cin(self):
        self.ensure_one()
        dup_values = self._get_duplicate_values('master.candidaliste', self._domain_candidalistes(), 'cin')
        domain = self._domain_candidalistes() + [('cin', 'in', dup_values)] if dup_values else [('id', '=', 0)]
        return self._action_voir_candidalistes('Candidalistes - doublons CIN', domain=domain)

    def action_voir_candidalistes_doublons_identite(self):
        self.ensure_one()
        base_domain = self._domain_candidalistes()
        groups = self._get_duplicate_identity_groups(base_domain)

        if not groups:
            domain = [('id', '=', 0)]
        else:
            clauses = []
            for nom, prenom, date_naissance in groups:
                if not (nom and prenom and date_naissance):
                    continue
                clauses.append([
                    ('nom', '=', nom),
                    ('prenom', '=', prenom),
                    ('date_naissance', '=', date_naissance),
                ])
            domain = base_domain + list(Domain.OR(clauses)) if clauses else [('id', '=', 0)]

        return self._action_voir_candidalistes('Candidalistes - doublons identité', domain=domain)
    
    def action_voir_seances(self):
        self.ensure_one()
        domain = self._domain_seances()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Emploi du temps',
            'res_model': 'master.emploi.temps',
            'view_mode': 'calendar,list,form,pivot,graph',
            'target': 'current',
            'domain': domain,
        }

    def action_voir_seances_planifiees(self):
        self.ensure_one()
        domain = self._domain_seances() + [('state', '=', 'planifie')]
        return {
            'type': 'ir.actions.act_window',
            'name': 'Séances planifiées',
            'res_model': 'master.emploi.temps',
            'view_mode': 'calendar,list,form',
            'target': 'current',
            'domain': domain,
        }

    def action_voir_seances_realisees(self):
        self.ensure_one()
        domain = self._domain_seances() + [('state', '=', 'realise')]
        return {
            'type': 'ir.actions.act_window',
            'name': 'Séances réalisées',
            'res_model': 'master.emploi.temps',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': domain,
        }

    def action_voir_salles(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Salles',
            'res_model': 'master.salle',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def action_open_weekly_view(self):
        self.ensure_one()
        weekly = self.env['master.emploi.temps.weekly'].create({})
        if self.filter_filiere_id:
            weekly.filiere_id = self.filter_filiere_id.id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Planning hebdomadaire',
            'res_model': 'master.emploi.temps.weekly',
            'res_id': weekly.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_open_salle_availability(self):
        self.ensure_one()
        wizard = self.env['master.salle.availability.wizard'].create({})
        return {
            'type': 'ir.actions.act_window',
            'name': 'Disponibilité des salles',
            'res_model': 'master.salle.availability.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_open_recurring_wizard(self):
        self.ensure_one()
        ctx = {}
        if self.filter_filiere_id:
            ctx['default_filiere_id'] = self.filter_filiere_id.id
        return {
            'type': 'ir.actions.act_window',
            'name': 'Séances récurrentes',
            'res_model': 'master.emploi.temps.recurring.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': ctx,
        }

    def action_voir_dashboard(self):
        dashboard = self.search([], limit=1)
        if not dashboard:
            dashboard = self.create({})
        return {
            'type': 'ir.actions.act_window',
            'name': 'Dashboard',
            'res_model': 'master.dashboard',
            'view_mode': 'form',
            'res_id': dashboard.id,
            'target': 'current',
        }

    def action_voir_paiements(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Paiements enseignants',
            'res_model': 'master.economic.payment',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def action_voir_paiements_payes(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Paiements payés',
            'res_model': 'master.economic.payment',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': [('state', '=', 'paid')],
        }

    def action_voir_replacements_economiques(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Remplacements',
            'res_model': 'master.economic.replacement',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def action_voir_replacements_en_cours(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Remplacements en cours',
            'res_model': 'master.economic.replacement',
            'view_mode': 'list,form',
            'target': 'current',
            'domain': [('state', 'in', ['coordinator', 'dean', 'replacement'])],
        }

    def action_voir_conflits_economiques_dashboard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Conflits économiques',
            'res_model': 'master.economic.conflict',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def name_get(self):
        result = []
        for record in self:
            result.append((record.id, record.name or "Dashboard Gestion des Masters"))
        return result
