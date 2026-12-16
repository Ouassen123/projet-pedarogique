from odoo import api, fields, models
from odoo.exceptions import ValidationError


class MasterAffectation(models.Model):
    _name = "master.affectation"
    _description = "Affectation"
    _rec_name = "module_id"

    module_id = fields.Many2one("master.module", string="Module")
    enseignant_id = fields.Many2one("master.enseignant", string="Enseignant")
    element_module_id = fields.Many2one("master.element.module", string="Element module")
    document_accreditation_id = fields.Many2one("master.document.accreditation", string="Document accreditation")
    volume_horaire_attribue = fields.Integer(string="Volume horaire attribue")
    temps_regime = fields.Selection(
        [
            ("normal", "Temps normal"),
            ("amenage", "Temps aménagé"),
            ("les_deux", "Les deux"),
        ],
        string="Régime d'enseignement",
        default="normal",
    )

    document_ids = fields.One2many(
        "master.document.affectation", "affectation_id", string="Documents"
    )
    
    # Related fields pour affichage
    filiere_id = fields.Many2one(related="module_id.filiere_id", string="Filière", store=False, readonly=True)
    accreditation_id = fields.Many2one(related="module_id.accreditation_id", string="Accréditation", store=False, readonly=True)
    annee_id = fields.Many2one(related="module_id.annee_id", string="Année", store=False, readonly=True)

    @api.constrains("module_id", "element_module_id")
    def _check_element_in_module(self):
        for rec in self:
            if rec.module_id and rec.element_module_id:
                if rec.element_module_id not in rec.module_id.element_module_ids:
                    raise ValidationError(
                        "L'Élément choisi n'appartient pas à ce module."
                    )

    @api.constrains("module_id", "element_module_id")
    def _check_module_elements_rules(self):
        for rec in self:
            if not rec.module_id:
                continue

            module = rec.module_id
            affectations = module.affectation_ids

            if module.element_module_ids:
                if any(not a.element_module_id for a in affectations):
                    raise ValidationError(
                        "Ce module contient des Éléments. Chaque affectation doit obligatoirement préciser un Élément."
                    )

                seen = set()
                for a in affectations:
                    if a.element_module_id.id in seen:
                        raise ValidationError(
                            "Un Élément de module ne peut être affecté qu'à un seul enseignant pour ce module."
                        )
                    seen.add(a.element_module_id.id)
            else:
                if len(affectations) > 1:
                    raise ValidationError(
                        "Un module sans Éléments ne peut être enseigné que par un seul enseignant."
                    )

                if any(a.element_module_id for a in affectations):
                    raise ValidationError(
                        "Un module sans Éléments ne doit pas avoir d'Élément renseigné dans les affectations."
                    )

    @api.constrains("module_id", "volume_horaire_attribue")
    def _check_vh_not_exceed_global(self):
        for rec in self:
            if rec.module_id and rec.module_id.vh_global and rec.volume_horaire_attribue:
                total_vh = sum(a.volume_horaire_attribue or 0 for a in rec.module_id.affectation_ids)
                if total_vh > rec.module_id.vh_global:
                    raise ValidationError(
                        f"Le volume horaire total affecté ({total_vh}h) dépasse le VH global du module "
                        f"({rec.module_id.vh_global}h)."
                    )

    def _open_document_request(self, type_document, action_name, default_prefix=None):
        self.ensure_one()
        default_prefix = default_prefix or action_name
        default_nom = f"{default_prefix} - {self.module_id.display_name}" if self.module_id else default_prefix
        return {
            'type': 'ir.actions.act_window',
            'name': action_name,
            'res_model': 'master.document.affectation',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_type_document': type_document,
                'default_affectation_id': self.id,
                'default_nom_document': default_nom,
                'enseignant_passation_id': self.enseignant_id.id,
            },
        }

    def action_nouvelle_passation(self):
        return self._open_document_request('passation', 'Nouvelle passation', 'Passation')

    def action_nouvelle_resignation(self):
        return self._open_document_request('resignation', 'Demande de résignation')

    def action_nouvelle_renonciation(self):
        return self._open_document_request('renonciation', "Renonciation à l'enseignement")
