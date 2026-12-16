# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    enable_record_rules = fields.Boolean(
        string="Activer les Record Rules par État",
        default=True,
        help="Si activé, les utilisateurs ne verront que les ordres de paiement correspondant à leur rôle et à l'état de l'ordre. "
             "Si désactivé, tous les utilisateurs verront tous les ordres de paiement (rétrocompatibilité)."
    )

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        param = self.env['ir.config_parameter'].sudo().get_param('ordre_paiement.enable_record_rules', 'True')
        res.update(
            enable_record_rules=param == 'True',
        )
        return res

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param(
            'ordre_paiement.enable_record_rules',
            self.enable_record_rules
        )
        # Activer/désactiver les record rules
        self._toggle_record_rules(self.enable_record_rules)

    def _toggle_record_rules(self, enable):
        """Active ou désactive les record rules en fonction du paramètre"""
        rule_ids = [
            self.env.ref('ordre_paiement.ordre_paiement_user_draft', raise_if_not_found=False),
            self.env.ref('ordre_paiement.ordre_paiement_comptable_draft_submitted', raise_if_not_found=False),
            self.env.ref('ordre_paiement.ordre_paiement_validator_submitted_approved', raise_if_not_found=False),
        ]
        for rule in rule_ids:
            if rule:
                rule.active = enable
