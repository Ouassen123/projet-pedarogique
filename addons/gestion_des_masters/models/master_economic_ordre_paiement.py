from odoo import _, api, fields, models
from odoo.exceptions import UserError


class OrdrePaiementMaster(models.Model):
    _inherit = "ordre.paiement"

    master_payment_id = fields.Many2one(
        "master.economic.payment",
        string="Paiement enseignant (Masters)",
        ondelete="set null",
        copy=False,
        index=True,
    )

    def action_mark_paid(self):
        res = super().action_mark_paid()
        payments = self.mapped("master_payment_id").filtered(lambda p: p.state != "paid")
        if payments:
            payments.write({"state": "paid"})
        return res


class MasterEconomicPaymentOP(models.Model):
    _inherit = "master.economic.payment"

    ordre_paiement_id = fields.Many2one("ordre.paiement", string="Ordre de paiement", copy=False, readonly=True)
    ordre_paiement_state = fields.Selection(related="ordre_paiement_id.state", string="État OP", readonly=True)

    def _get_or_create_beneficiaire(self):
        self.ensure_one()
        ens = self.enseignant_id
        name = " ".join(x for x in [ens.prenom, ens.nom] if x).strip() or ens.display_name
        Partner = self.env["res.partner"]
        partner = Partner.search([("name", "=", name)], limit=1)
        if not partner:
            partner = Partner.create({
                "name": name,
                "email": ens.email or False,
                "phone": ens.telephone or False,
            })
        return partner

    def action_create_ordre_paiement(self):
        self.ensure_one()
        if self.state not in ("validated", "paid"):
            raise UserError(_("Validez d'abord le paiement avant de créer l'ordre de paiement."))
        if self.ordre_paiement_id:
            return self.action_open_ordre_paiement()
        if self.total_montant <= 0:
            raise UserError(_("Le montant total est nul : aucune séance payante réalisée sur la période."))
        year = str(self.date_fin.year)
        op = self.env["ordre.paiement"].create({
            "master_payment_id": self.id,
            "beneficiaire_id": self._get_or_create_beneficiaire().id,
            "exercice_origine": year,
            "exercice_budgetaire": year,
            "type_compte": "exploitation",
            "budget_abreviation": "MDD",
            "categorie_depense": "services",
            "objet_prestation": _(
                "Heures d'enseignement Master (temps aménagé) du %(d1)s au %(d2)s - %(h).2f h",
                d1=self.date_debut, d2=self.date_fin, h=self.total_heures,
            ),
            "reference_engagement": self.name,
            "montant_chiffre": self.total_montant,
        })
        self.ordre_paiement_id = op
        return self.action_open_ordre_paiement()

    def action_open_ordre_paiement(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Ordre de paiement"),
            "res_model": "ordre.paiement",
            "res_id": self.ordre_paiement_id.id,
            "view_mode": "form",
        }
