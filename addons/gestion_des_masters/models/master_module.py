from odoo import fields, models, api
from odoo.exceptions import ValidationError

from . import master_module_import


class MasterModule(models.Model):
    _name = "master.module"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Module de master"
    _rec_name = "nom_module"

    code_module = fields.Char(string="Code module")
    nom_module = fields.Char(string="Nom module")
    nom_module_ar = fields.Char(string="Nom module AR")
    credits = fields.Integer(string="Credits")
    vh_cours = fields.Integer(string="VH cours")
    vh_td = fields.Integer(string="VH TD")
    vh_tp = fields.Integer(string="VH TP")
    vh_evaluation = fields.Integer(string="VH evaluation")
    vh_global = fields.Integer(string="VH global")
    filiere_id = fields.Many2one("master.filiere", string="Filiere")
    semestre_id = fields.Many2one("master.semestre", string="Semestre")
    accreditation_id = fields.Many2one("master.accreditation", string="Accreditation")
    annee_id = fields.Many2one("master.annee", related="accreditation_id.annee_id", string="Annee", store=True)
    nature_ids = fields.Many2many("master.nature", string="Natures")
    element_module_ids = fields.Many2many(
        "master.element.module",
        "master_element_module_master_module_rel",
        "master_module_id",
        "master_element_module_id",
        string="Éléments de module",
    )
    affectation_ids = fields.One2many("master.affectation", "module_id", string="Enseignants")
    
    # Responsable du module - calculé automatiquement si un seul enseignant
    responsable_id = fields.Many2one("master.enseignant", string="Responsable du module", 
                                     compute="_compute_responsable", store=True, readonly=False)
    nb_enseignants = fields.Integer(string="Nombre d'enseignants", compute="_compute_nb_enseignants", store=True)
    
    # Statistiques
    total_vh_attribue = fields.Integer(string="VH attribuée", compute="_compute_total_vh_attribue", store=True)
    vh_realise = fields.Float(string="VH réalisée", compute="_compute_vh_realise", store=True)
    taux_realisation_vh = fields.Float(string="Taux réalisation VH (%)", compute="_compute_vh_realise", store=True)
    seances_count = fields.Integer(string="Séances", compute="_compute_seances_count")
    
    @api.depends('affectation_ids', 'affectation_ids.enseignant_id')
    def _compute_nb_enseignants(self):
        for module in self:
            module.nb_enseignants = len(module.affectation_ids)
    
    @api.depends('affectation_ids', 'affectation_ids.volume_horaire_attribue')
    def _compute_total_vh_attribue(self):
        for module in self:
            module.total_vh_attribue = sum(a.volume_horaire_attribue for a in module.affectation_ids)
    
    @api.depends('filiere_id', 'filiere_id.emploi_temps_ids')
    def _compute_vh_realise(self):
        EmploiTemps = self.env['master.emploi.temps']
        for module in self:
            seances = EmploiTemps.search([
                ('module_id', '=', module.id),
                ('state', '=', 'realise'),
            ])
            module.vh_realise = sum(s.duree for s in seances)
            if module.vh_global and module.vh_global > 0:
                module.taux_realisation_vh = round((module.vh_realise / module.vh_global) * 100, 1)
            else:
                module.taux_realisation_vh = 0.0
    
    @api.depends('filiere_id', 'filiere_id.emploi_temps_ids')
    def _compute_seances_count(self):
        EmploiTemps = self.env['master.emploi.temps']
        for module in self:
            module.seances_count = EmploiTemps.search_count([('module_id', '=', module.id)])
    
    @api.depends('affectation_ids', 'affectation_ids.enseignant_id', 'nb_enseignants')
    def _compute_responsable(self):
        for module in self:
            if module.nb_enseignants == 1 and module.affectation_ids:
                # Si un seul enseignant, il devient automatiquement responsable
                module.responsable_id = module.affectation_ids[0].enseignant_id
            elif module.nb_enseignants == 0:
                module.responsable_id = False
            # Sinon, le responsable est manuellement assigné (pas de changement automatique)

    @api.constrains("element_module_ids", "affectation_ids")
    def _check_affectations_vs_elements(self):
        for module in self:
            if module.element_module_ids:
                if any(not a.element_module_id for a in module.affectation_ids):
                    raise ValidationError(
                        "Ce module contient des Éléments. Chaque affectation doit obligatoirement préciser un Élément."
                    )

                seen = set()
                for a in module.affectation_ids:
                    if a.element_module_id.id in seen:
                        raise ValidationError(
                            "Un Élément de module ne peut être affecté qu'à un seul enseignant pour ce module."
                        )
                    seen.add(a.element_module_id.id)
            else:
                if len(module.affectation_ids) > 1:
                    raise ValidationError(
                        "Un module sans Éléments ne peut être enseigné que par un seul enseignant."
                    )
                if any(a.element_module_id for a in module.affectation_ids):
                    raise ValidationError(
                        "Un module sans Éléments ne doit pas avoir d'Élément renseigné dans les affectations."
                    )
