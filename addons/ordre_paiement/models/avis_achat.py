from odoo import models, fields, api
from odoo.exceptions import ValidationError



class AvisAchat(models.Model):
    _name = 'avis.achat'
    _description = "Avis d'achat"
    _rec_name = 'numero_avis'
    _order = 'date_avis desc, id desc'

    numero_avis = fields.Char(
        string="Avis d'achat N°",
        required=True
    )

    date_avis = fields.Date(
        string="Date Avis d'achat"
    )

    objet = fields.Text(
        string="Objet"
    )

    etat_avis = fields.Selection([
        ('infructueux', 'Infructueux'),
        ('annuler_avant_ouverture', 'Annuler avant ouverture'),
        ('annuler_apres_ouverture', 'Annuler après ouverture'),
        ('annuler_apres_attribution_bc', 'Annuler après attribution du BC'),
        ('bc_attribue', 'BC attribué'),
    ], string="État Avis d'achat")

    motif_annulation = fields.Text(
        string="Motif d'annulation"
    )

    budget_abreviation = fields.Selection([
        ('MDD', 'MDD'),
        ('PERS', 'PERS'),
    ], string="Budget")

    type_compte = fields.Selection([
        ('exploitation', "Compte d'exploitation"),
        ('fond_propre', "Fond propre"),
    ], string="Type de compte")

    compte_budget_code = fields.Char(
        string="Budget / Code compte",
        readonly=True
    )

    categorie_depense = fields.Selection([
        ('fournitures', 'Fournitures'),
        ('services', 'Services'),
        ('travaux', 'Travaux'),
        ('services_conventions', 'Services conventions'),
    ], string="Catégorie")

    nature_depense_id = fields.Many2one(
        'nature.depense',
        string="Nature",
        domain="[('categorie', '=', categorie_depense)]"
    )

    chapitre = fields.Char(string="Chapitre")
    article_code = fields.Char(string="Code Article")
    paragraphe_code = fields.Char(string="Code Paragraphe")
    rubrique_code = fields.Char(string="Code Ligne")
    intitule_rubrique = fields.Char(string="Intitulé Rubrique")

    date_ouverture = fields.Date(
        string="Date d'ouverture / Décision de nomination"
    )

    date_reception_fiche_technique = fields.Date(
        string="Date réception fiche technique"
    )

    date_lettre_confirmation = fields.Date(
        string="Date lettre de confirmation"
    )

    date_pv = fields.Date(
        string="Date PV"
    )

    fournisseur_id = fields.Many2one(
        'res.partner',
        string="Fournisseur"
    )

    montant = fields.Monetary(
        string="Montant",
        currency_field='currency_id'
    )

    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id
    )

    bc_numero = fields.Char(string="N° BC")
    date_bc = fields.Date(string="Date BC")

    date_livraison = fields.Date(string="Date de livraison")
    bl_numero = fields.Char(string="N° BL")
    date_br = fields.Date(string="Date BR")

    attestation_type = fields.Selection([
        ('br', 'BR'),
        ('attestation_service_fait', 'Attestation service fait'),
    ], string="Attestation")

    br_numero = fields.Char(string="N° BR")

    facture_numero = fields.Char(string="N° Facture")
    date_facture = fields.Date(string="Date Facture")
    date_reception_facture = fields.Date(string="Date réception facture")

    op_numero = fields.Char(string="N° OP")
    date_op = fields.Date(string="Date OP")

    lv_numero = fields.Char(string="N° LV")
    date_paiement = fields.Date(string="Date Paiement")
    date_decaissement = fields.Date(string="Date décaissement")

    devis_ids = fields.One2many(
        'avis.achat.devis',
        'avis_id',
        string="Devis / Concurrents"
    )

    annee_budgetaire = fields.Selection(
        selection=lambda self: [(str(year), str(year)) for year in range(2024, 2091)],
        string="Année budgétaire"
    )

    @api.onchange('type_compte')
    def _onchange_type_compte(self):
        for record in self:
            if record.type_compte == 'exploitation':
                record.compte_budget_code = '49011'
            elif record.type_compte == 'fond_propre':
                record.compte_budget_code = '7020288'
            else:
                record.compte_budget_code = False

    def _find_budget_rubrique(self):
        self.ensure_one()

        if not self.annee_budgetaire or not self.budget_abreviation or not self.article_code or not self.paragraphe_code or not self.rubrique_code:
            return False

        return self.env['budget.rubrique'].search([
            ('annee_budgetaire', '=', str(self.annee_budgetaire).strip()),
            ('budget_abreviation', '=', self.budget_abreviation),
            ('article_code', '=', str(self.article_code).strip()),
            ('paragraphe_code', '=', str(self.paragraphe_code).strip()),
            ('rubrique_code', '=', str(self.rubrique_code).strip()),
        ], limit=1)

    @api.onchange('annee_budgetaire', 'budget_abreviation', 'article_code', 'paragraphe_code', 'rubrique_code')
    def _onchange_budget_codes(self):
        for record in self:
            rubrique = record._find_budget_rubrique()

            if rubrique:
                record.chapitre = rubrique.chapitre_numero
                record.intitule_rubrique = rubrique.intitule_rubrique
            else:
                record.chapitre = False
                record.intitule_rubrique = False
    

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('numero_avis'):
                vals['numero_avis'] = vals['numero_avis'].strip().upper()
        return super().create(vals_list)


    def write(self, vals):
        if vals.get('numero_avis'):
            vals['numero_avis'] = vals['numero_avis'].strip().upper()
        return super().write(vals)


    @api.constrains('numero_avis')
    def _check_unique_numero_avis(self):
        for record in self:
            if record.numero_avis:
                duplicate = self.search([
                    ('numero_avis', '=', record.numero_avis.strip().upper()),
                    ('id', '!=', record.id)
                ], limit=1)

                if duplicate:
                    raise ValidationError("Ce numéro d'avis d'achat existe déjà.")

class AvisAchatDevis(models.Model):
    _name = 'avis.achat.devis'
    _description = "Devis Avis d'achat"

    avis_id = fields.Many2one(
        'avis.achat',
        string="Avis d'achat",
        required=True,
        ondelete='cascade'
    )

    concurrent_numero = fields.Integer(
        string="Concurrent N°"
    )

    date_envoi_invitation = fields.Date(
        string="Date envoi invitation"
    )

    date_acceptation = fields.Date(
        string="Date acceptation"
    )

    date_envoi_email_fiche = fields.Date(
        string="Date envoi email fiche technique"
    )

    motif_ecartement = fields.Text(
        string="Motif écartement"
    )