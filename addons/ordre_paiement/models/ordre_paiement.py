from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError



class OrdrePaiement(models.Model):
    _name = 'ordre.paiement'
    _inherit = ['mail.thread']
    _description = 'Ordre de Paiement'
    _rec_name = 'numero_op'
    _order = 'date_op desc, id desc'

    def _get_year_selection(self):
        return [(str(year), str(year)) for year in range(2024, 2091)]
    
    avis_achat_id = fields.Many2one(
        'avis.achat',
        string="Avis d'achat"
    )
    convention_id = fields.Many2one(
        'convention.engagement',
        string="Convention"
    )
    marche_id = fields.Many2one(
        'marche.engagement',
        string="Marché"
    )
    marche_echeance_id = fields.Many2one(
        'marche.echeance',
        string="Échéance du Marché"
    )

    # =========================
    # 1) Informations générales
    # =========================
    numero_op = fields.Char(
        string="N° OP",
        required=False,
        copy=False
    )

    date_op = fields.Date(
        string="Date OP",
        default=fields.Date.today,
        required=False
    )

    exercice_origine = fields.Selection(
        selection=_get_year_selection,
        string="Exercice d'origine",
        required=True
    )

    exercice_budgetaire = fields.Selection(
        selection=_get_year_selection,
        string="Exercice budgétaire",
        required=True
    )

    type_compte = fields.Selection([
        ('exploitation', "Compte d'exploitation"),
        ('fond_propre', "Fond propre"),
    ], string="Type de compte", required=True)
    
    compte_bancaire = fields.Char(
        string="Compte bancaire",
        compute="_compute_compte_bancaire",
        store=True,
        readonly=True
    )

    # =========================
    # 2) Classification budgétaire
    # =========================
    
    budget_type = fields.Char(
        string="Budget principal",
        default="Fonctionnement"
    )

    budget_modificatif = fields.Selection([
        ('modf_01', 'Budget Modf N°01'),
        ('modf_02', 'Budget Modf N°02'),
        ('modf_03', 'Budget Modf N°03'),
        ('modf_04', 'Budget initial'),
    ], string="Budget modificatif")

    budget_affichage = fields.Char(
        string="Budget de",
        compute="_compute_budget_affichage",
        store=True
    )

    budget_rubrique_id = fields.Many2one(
        'budget.rubrique',
        string="Rubrique budgétaire"
    )

    article_code = fields.Char(string="Code Article")
    paragraphe_code = fields.Char(string="Code Paragraphe")
    rubrique_code = fields.Char(string="Code Ligne")
    # budget_abreviation = fields.Char(string="Abréviation budget", readonly=True)
    budget_abreviation = fields.Selection([
        ('MDD', 'MDD'),
        ('PERS', 'PERS'),
    ], string="Budget", required=True)

    chapitre = fields.Char(string="Chapitre N°", readonly=True)
    article = fields.Char(string="Article", readonly=True)
    paragraphe = fields.Char(string="Paragraphe", readonly=True)
    intitule_rubrique = fields.Char(string="Intitulé rubrique", readonly=True)
    code_cgnc_principal = fields.Char(string="Code CGNC", readonly=True)

    programme_emploi = fields.Char(string="Programme d’Emploi")
    denomination = fields.Char(string="Dénomination")
    duree = fields.Char(string="Durée")

    # =========================
    # 3) Bénéficiaire
    # =========================
    beneficiaire_id = fields.Many2one(
        'res.partner',
        string="Bénéficiaire",
        required=True
    )

    # =========================
    # 4) Dépense
    # =========================
    categorie_depense = fields.Selection([
        ('fournitures', 'Fournitures'),
        ('services', 'Services'),
        ('travaux', 'Travaux'),
        ('services_conventions', 'Services conventions'),
    ], string="Catégorie de dépense")

    nature_depense_id = fields.Many2one(
        'nature.depense',
        string="Nature de dépense",
        domain="[('categorie', '=', categorie_depense)]"
    )

    objet_prestation = fields.Text(
        string="Objet prestation"
    )

    reference_engagement = fields.Char(
        string="Référence d'engagement"
    )

    

    # =========================
    # Pièces justificatives affichées dans l'OP
    # =========================

    piece_op = fields.Boolean(string="OP")
    piece_ov = fields.Boolean(string="OV")

    avis_achat_numero = fields.Char(string="Avis d'achat N°")

    piece_decision_nomination = fields.Boolean(string="Décision de Nomination")
    piece_pv_ouverture = fields.Boolean(string="PV d'ouverture")
    piece_lettre_confirmation = fields.Boolean(string="Lettre Confirmation")

    bc_numero = fields.Char(string="BC N°")
    facture_numero = fields.Char(string="Facture N°")
    bi_numero = fields.Char(string="BI")

    attestation_type = fields.Selection([
        ('service_fait', 'Attestation du service fait'),
        ('br', 'BR'),
    ], string="Attestation")

    piece_jeton_signature = fields.Boolean(string="Jeton de signature")
    piece_decharge = fields.Boolean(string="Décharge")
    pieces_autres = fields.Text(string="Autres pièces justificatives")



    # =========================
    # 5) Montants
    # =========================
    currency_id = fields.Many2one(
        'res.currency',
        string="Devise",
        default=lambda self: self.env.company.currency_id
    )

    montant_chiffre = fields.Monetary(
        string="Montant en chiffre",
        currency_field='currency_id',
        required=True
    )

    appliquer_retenue_source = fields.Boolean(
        string="Appliquer retenue à la source",
        compute="_compute_retenue_source",
        store=True
    )

    montant_ht = fields.Monetary(
        string="Montant HT",
        compute="_compute_retenue_source",
        store=True,
        currency_field='currency_id'
    )

    tva_10 = fields.Monetary(
        string="TVA 10%",
        compute="_compute_retenue_source",
        store=True,
        currency_field='currency_id'
    )

    ras_75 = fields.Monetary(
        string="RAS 75%",
        compute="_compute_retenue_source",
        store=True,
        currency_field='currency_id'
    )

    tva_25 = fields.Monetary(
        string="TVA 25%",
        compute="_compute_retenue_source",
        store=True,
        currency_field='currency_id'
    )

    montant_a_payer = fields.Monetary(
        string="Montant à payer",
        compute="_compute_retenue_source",
        store=True,
        currency_field='currency_id'
    )


    montant_lettres = fields.Char(
        string="Arrété le présent ordre de paiement à la somme de : ",
        compute="_compute_montant_lettres",
        store=True
    )

    # =========================
    # 6) Contrôle budgétaire
    # =========================
    rap = fields.Monetary(
        string="Crédit Neuf",
        currency_field='currency_id'
    )

    depenses_anterieures = fields.Monetary(
        string="Dépenses antérieures",
        currency_field='currency_id',
        default=0.0
    )

    imputation_actuelle = fields.Monetary(
        string="Imputation actuelle",
        compute="_compute_totaux",
        store=True,
        currency_field='currency_id'
    )

    disponible = fields.Monetary(
        string="Disponible",
        compute="_compute_disponible",
        store=True,
        currency_field='currency_id'
    )

    total_debit = fields.Monetary(
        string="Total Débit",
        compute="_compute_totaux",
        store=True,
        currency_field='currency_id'
    )

    total_credit = fields.Monetary(
        string="Total Crédit",
        compute="_compute_totaux",
        store=True,
        currency_field='currency_id'
    )

    equilibre_comptable = fields.Boolean(
        string="Équilibre comptable",
        compute="_compute_equilibre_comptable",
        store=True
    )

    # =========================
    # 7) Relations
    # =========================
    ligne_ids = fields.One2many(
        'ordre.paiement.ligne',
        'ordre_id',
        string="Imputation comptable"
    )

    document_ids = fields.One2many(
        'ordre.paiement.document',
        'ordre_id',
        string="Pièces justificatives"
    )

    # =========================
    # 8) Références paiement
    # =========================
    cheque_numero = fields.Char(string="Chèque N°")
    cheque_date = fields.Date(string="Date chèque")

    ov_numero = fields.Char(string="OV N°")
    ov_date = fields.Date(string="Date OV")

    pvr_numero = fields.Char(string="PVR N°")
    pvr_date = fields.Date(string="Date PVR")

    date_paiement = fields.Date(
        string="Date de paiement",
        compute="_compute_date_paiement",
        store=True,
        readonly=False,
        help="Date de paiement effectif de l'OP (PC-18)"
    )

    @api.depends('cheque_date', 'ov_date', 'pvr_date')
    def _compute_date_paiement(self):
        for record in self:
            if not record.date_paiement:
                record.date_paiement = record.cheque_date or record.ov_date or record.pvr_date or False

    # =========================
    # 9) Workflow
    # =========================
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('submitted', 'Soumis'),
        ('approved_1', 'Validé Sous-ordonnateur'),
        ('approved_2', 'Validé Fondé de Pouvoir'),
        ('paid', 'Payé'),
        ('cancel', 'Annulé'),
    ], string="État", default='draft', tracking=True)

    sous_ordonnateur_id = fields.Many2one(
        'res.users',
        string="Sous-ordonnateur"
    )

    fonde_pouvoir_id = fields.Many2one(
        'res.users',
        string="Fondé de pouvoir"
    )

    date_validation_1 = fields.Datetime(string="Date validation 1", readonly=True)
    date_validation_2 = fields.Datetime(string="Date validation 2", readonly=True)

    # =========================
    # Méthodes automatiques
    # =========================

    def _find_budget_rubrique(self, record):
        base_domain = [
            ('annee_budgetaire', '=', str(record.exercice_budgetaire).strip()),
            ('article_code', '=', str(record.article_code).strip()),
            ('paragraphe_code', '=', str(record.paragraphe_code).strip()),
            ('rubrique_code', '=', str(record.rubrique_code).strip()),
        ]

        if record.budget_abreviation:
            return self.env['budget.rubrique'].search(
                base_domain + [('budget_abreviation', '=', record.budget_abreviation)],
                limit=1
            )

        rubriques = self.env['budget.rubrique'].search(base_domain)

        if len(rubriques) == 1:
            return rubriques[0]

        if len(rubriques) > 1:
            raise UserError(
                "Ce code existe dans MDD et PERS. Veuillez choisir le Budget : MDD ou PERS."
            )

        return False

    def _fill_budget_from_codes(self):
        for record in self:
            if record.exercice_budgetaire and record.article_code and record.paragraphe_code and record.rubrique_code:
                rubrique = self._find_budget_rubrique(record)

                if rubrique:
                    record.budget_rubrique_id = rubrique
                    record.chapitre = rubrique.chapitre_numero
                    record.article = rubrique.article_intitule
                    record.paragraphe = rubrique.paragraphe_intitule
                    record.intitule_rubrique = rubrique.intitule_rubrique
                    record.code_cgnc_principal = rubrique.code_cgnc
                    
                else:
                    record.budget_rubrique_id = False
                    record.chapitre = False
                    record.article = False
                    record.paragraphe = False
                    record.intitule_rubrique = False
                    record.code_cgnc_principal = False


    def _fill_from_avis_achat(self):
        for record in self:
            avis = record.avis_achat_id

            if not avis:
                continue

            if avis.objet:
                record.objet_prestation = avis.objet
            if avis.categorie_depense:
                record.categorie_depense = avis.categorie_depense
            if avis.nature_depense_id:
                record.nature_depense_id = avis.nature_depense_id.id
            if avis.type_compte:
                record.type_compte = avis.type_compte
            elif not record.type_compte:
                record.type_compte = 'exploitation'

            if avis.annee_budgetaire:
                if not record.exercice_budgetaire:
                    record.exercice_budgetaire = avis.annee_budgetaire
                if not record.exercice_origine:
                    record.exercice_origine = avis.annee_budgetaire

            if avis.budget_abreviation:
                record.budget_abreviation = avis.budget_abreviation
            if avis.article_code:
                record.article_code = avis.article_code
            if avis.paragraphe_code:
                record.paragraphe_code = avis.paragraphe_code
            if avis.rubrique_code:
                record.rubrique_code = avis.rubrique_code

            # Résolution de la rubrique budgétaire
            rubrique = avis._find_budget_rubrique()
            if rubrique:
                record.budget_rubrique_id = rubrique.id
                record.chapitre = rubrique.chapitre_numero
                record.article = rubrique.article_intitule
                record.paragraphe = rubrique.paragraphe_intitule
                record.intitule_rubrique = rubrique.intitule_rubrique
                record.code_cgnc_principal = rubrique.code_cgnc
            else:
                if avis.chapitre:
                    record.chapitre = avis.chapitre
                if avis.intitule_rubrique:
                    record.intitule_rubrique = avis.intitule_rubrique

            if avis.montant is not None and avis.montant != 0.0:
                record.montant_chiffre = avis.montant

            if avis.bc_numero:
                record.bc_numero = avis.bc_numero
                record.reference_engagement = avis.bc_numero
            if avis.facture_numero:
                record.facture_numero = avis.facture_numero
            if avis.attestation_type:
                record.attestation_type = 'service_fait' if avis.attestation_type == 'attestation_service_fait' else avis.attestation_type

            if avis.numero_avis:
                record.avis_achat_numero = avis.numero_avis

            if avis.fournisseur_id:
                record.beneficiaire_id = avis.fournisseur_id.id

            # Pièces justificatives
            if avis.date_ouverture:
                record.piece_decision_nomination = True
            if avis.date_pv:
                record.piece_pv_ouverture = True
            if avis.date_lettre_confirmation:
                record.piece_lettre_confirmation = True

    @api.model
    def _get_avis_achat_values(self, avis_achat_id):
        if not avis_achat_id:
            return {}
        avis = self.env['avis.achat'].browse(avis_achat_id)
        if not avis.exists():
            return {}
        values = {}
        if avis.fournisseur_id:
            values['beneficiaire_id'] = avis.fournisseur_id.id
        if avis.budget_abreviation:
            values['budget_abreviation'] = avis.budget_abreviation
        if avis.article_code:
            values['article_code'] = avis.article_code
        if avis.paragraphe_code:
            values['paragraphe_code'] = avis.paragraphe_code
        if avis.rubrique_code:
            values['rubrique_code'] = avis.rubrique_code
        if avis.chapitre:
            values['chapitre'] = avis.chapitre
        if avis.intitule_rubrique:
            values['intitule_rubrique'] = avis.intitule_rubrique
        if avis.nature_depense_id:
            values['nature_depense_id'] = avis.nature_depense_id.id
        if avis.categorie_depense:
            values['categorie_depense'] = avis.categorie_depense
        if avis.type_compte:
            values['type_compte'] = avis.type_compte
        if avis.annee_budgetaire:
            values['exercice_budgetaire'] = avis.annee_budgetaire
            values['exercice_origine'] = avis.annee_budgetaire
        if avis.montant is not None and avis.montant != 0.0:
            values['montant_chiffre'] = avis.montant
        if avis.bc_numero:
            values['bc_numero'] = avis.bc_numero
            values['reference_engagement'] = avis.bc_numero
        if avis.facture_numero:
            values['facture_numero'] = avis.facture_numero
        if avis.attestation_type:
            values['attestation_type'] = 'service_fait' if avis.attestation_type == 'attestation_service_fait' else avis.attestation_type
        if avis.numero_avis:
            values['avis_achat_numero'] = avis.numero_avis
        if avis.objet:
            values['objet_prestation'] = avis.objet

        # Pièces justificatives
        if avis.date_ouverture:
            values['piece_decision_nomination'] = True
        if avis.date_pv:
            values['piece_pv_ouverture'] = True
        if avis.date_lettre_confirmation:
            values['piece_lettre_confirmation'] = True

        # Résolution de la rubrique budgétaire
        rubrique = avis._find_budget_rubrique()
        if rubrique:
            values['budget_rubrique_id'] = rubrique.id
            values['chapitre'] = rubrique.chapitre_numero
            values['article'] = rubrique.article_intitule
            values['paragraphe'] = rubrique.paragraphe_intitule
            values['intitule_rubrique'] = rubrique.intitule_rubrique
            values['code_cgnc_principal'] = rubrique.code_cgnc

        return values

    @api.model
    def _get_convention_values(self, convention_id):
        if not convention_id:
            return {}
        cnv = self.env['convention.engagement'].browse(convention_id)
        if not cnv.exists():
            return {}
        values = {}
        if cnv.beneficiaire_id:
            values['beneficiaire_id'] = cnv.beneficiaire_id.id
        if cnv.budget_rubrique_id:
            values['budget_rubrique_id'] = cnv.budget_rubrique_id.id
            values['article_code'] = cnv.budget_rubrique_id.article_code
            values['paragraphe_code'] = cnv.budget_rubrique_id.paragraphe_code
            values['rubrique_code'] = cnv.budget_rubrique_id.rubrique_code
            values['budget_abreviation'] = cnv.budget_rubrique_id.budget_abreviation
            values['chapitre'] = cnv.chapitre
            values['intitule_rubrique'] = cnv.intitule_rubrique
            values['code_cgnc_principal'] = cnv.code_cgnc
            values['article'] = cnv.budget_rubrique_id.article_intitule
            values['paragraphe'] = cnv.budget_rubrique_id.paragraphe_intitule
        if cnv.nature_depense_id:
            values['nature_depense_id'] = cnv.nature_depense_id.id
            values['categorie_depense'] = cnv.nature_depense_id.categorie
        if cnv.exercice_origine:
            values['exercice_origine'] = cnv.exercice_origine
            values['exercice_budgetaire'] = cnv.exercice_origine
        if cnv.rap:
            values['rap'] = cnv.rap
        if cnv.numero_convention:
            values['reference_engagement'] = cnv.numero_convention
        return values

    def _fill_from_convention(self):
        for record in self:
            cnv = record.convention_id
            if not cnv:
                continue

            if cnv.beneficiaire_id:
                record.beneficiaire_id = cnv.beneficiaire_id.id

            if cnv.budget_rubrique_id:
                record.budget_rubrique_id = cnv.budget_rubrique_id.id
                record.article_code = cnv.budget_rubrique_id.article_code
                record.paragraphe_code = cnv.budget_rubrique_id.paragraphe_code
                record.rubrique_code = cnv.budget_rubrique_id.rubrique_code
                record.budget_abreviation = cnv.budget_rubrique_id.budget_abreviation
                record.chapitre = cnv.chapitre
                record.intitule_rubrique = cnv.intitule_rubrique
                record.code_cgnc_principal = cnv.code_cgnc
                record.article = cnv.budget_rubrique_id.article_intitule
                record.paragraphe = cnv.budget_rubrique_id.paragraphe_intitule

            if cnv.nature_depense_id:
                record.nature_depense_id = cnv.nature_depense_id.id
                record.categorie_depense = cnv.nature_depense_id.categorie

            if cnv.exercice_origine:
                record.exercice_origine = cnv.exercice_origine
                record.exercice_budgetaire = cnv.exercice_origine

            if cnv.rap:
                record.rap = cnv.rap

            if cnv.numero_convention:
                record.reference_engagement = cnv.numero_convention

    @api.model
    def _get_marche_values(self, marche_id=None, echeance_id=None):
        if not marche_id and not echeance_id:
            return {}
        ech = False
        if echeance_id:
            ech = self.env['marche.echeance'].browse(echeance_id)
            if ech.exists():
                marche = ech.marche_id
            else:
                marche = self.env['marche.engagement'].browse(marche_id) if marche_id else False
                ech = False
        else:
            marche = self.env['marche.engagement'].browse(marche_id)

        if not marche or not marche.exists():
            return {}

        values = {
            'marche_id': marche.id,
            'avis_achat_id': False,
            'convention_id': False,
        }
        if ech:
            values['marche_echeance_id'] = ech.id
            if ech.exercice:
                values['exercice_origine'] = ech.exercice
                values['exercice_budgetaire'] = ech.exercice
            if ech.montant_prevu:
                values['montant_chiffre'] = ech.solde if ech.solde > 0 else ech.montant_prevu
        elif marche.exercice_origine:
            values['exercice_origine'] = marche.exercice_origine
            values['exercice_budgetaire'] = marche.exercice_origine

        if marche.beneficiaire_id:
            values['beneficiaire_id'] = marche.beneficiaire_id.id
        if marche.budget_rubrique_id:
            values['budget_rubrique_id'] = marche.budget_rubrique_id.id
            values['article_code'] = marche.budget_rubrique_id.article_code
            values['paragraphe_code'] = marche.budget_rubrique_id.paragraphe_code
            values['rubrique_code'] = marche.budget_rubrique_id.rubrique_code
            values['budget_abreviation'] = marche.budget_rubrique_id.budget_abreviation
            values['chapitre'] = marche.chapitre
            values['intitule_rubrique'] = marche.intitule_rubrique
            values['code_cgnc_principal'] = marche.code_cgnc
            values['article'] = marche.budget_rubrique_id.article_intitule
            values['paragraphe'] = marche.budget_rubrique_id.paragraphe_intitule
        if marche.nature_depense_id:
            values['nature_depense_id'] = marche.nature_depense_id.id
            values['categorie_depense'] = marche.nature_depense_id.categorie
        if marche.rap:
            values['rap'] = marche.rap
        if marche.numero_marche:
            values['reference_engagement'] = marche.numero_marche

        return values

    def _fill_from_marche(self):
        for record in self:
            if not record.marche_id and not record.marche_echeance_id:
                continue

            marche = record.marche_id or (record.marche_echeance_id.marche_id if record.marche_echeance_id else False)
            if not marche:
                continue

            record.avis_achat_id = False
            record.convention_id = False

            if record.marche_echeance_id and record.marche_echeance_id.marche_id != marche:
                record.marche_echeance_id = False

            if marche.beneficiaire_id:
                record.beneficiaire_id = marche.beneficiaire_id.id

            if marche.budget_rubrique_id:
                record.budget_rubrique_id = marche.budget_rubrique_id.id
                record.article_code = marche.budget_rubrique_id.article_code
                record.paragraphe_code = marche.budget_rubrique_id.paragraphe_code
                record.rubrique_code = marche.budget_rubrique_id.rubrique_code
                record.budget_abreviation = marche.budget_rubrique_id.budget_abreviation
                record.chapitre = marche.chapitre
                record.intitule_rubrique = marche.intitule_rubrique
                record.code_cgnc_principal = marche.code_cgnc
                record.article = marche.budget_rubrique_id.article_intitule
                record.paragraphe = marche.budget_rubrique_id.paragraphe_intitule

            if marche.nature_depense_id:
                record.nature_depense_id = marche.nature_depense_id.id
                record.categorie_depense = marche.nature_depense_id.categorie

            if marche.rap:
                record.rap = marche.rap

            if marche.numero_marche:
                record.reference_engagement = marche.numero_marche

            if record.marche_echeance_id and record.marche_echeance_id.exercice:
                record.exercice_origine = record.marche_echeance_id.exercice
                record.exercice_budgetaire = record.marche_echeance_id.exercice
            elif marche.exercice_origine:
                record.exercice_origine = marche.exercice_origine
                record.exercice_budgetaire = marche.exercice_origine

    @api.onchange('avis_achat_id')
    def _onchange_avis_achat(self):
        if self.avis_achat_id:
            self.convention_id = False
            self.marche_id = False
            self.marche_echeance_id = False
        self._fill_from_avis_achat()

    @api.onchange('convention_id')
    def _onchange_convention_id(self):
        if self.convention_id:
            self.avis_achat_id = False
            self.marche_id = False
            self.marche_echeance_id = False
        self._fill_from_convention()

    @api.onchange('marche_id')
    def _onchange_marche_id(self):
        if self.marche_id:
            self.avis_achat_id = False
            self.convention_id = False
            if self.marche_echeance_id and self.marche_echeance_id.marche_id != self.marche_id:
                self.marche_echeance_id = False
            self._fill_from_marche()

    @api.onchange('marche_echeance_id')
    def _onchange_marche_echeance_id(self):
        if self.marche_echeance_id:
            self.marche_id = self.marche_echeance_id.marche_id
            self.avis_achat_id = False
            self.convention_id = False
            if not self.montant_chiffre or self.montant_chiffre == 0.0:
                self.montant_chiffre = self.marche_echeance_id.solde if self.marche_echeance_id.solde > 0 else self.marche_echeance_id.montant_prevu
            self._fill_from_marche()
    
    def _update_avis_achat_op_infos(self):
        for record in self:
            if record.avis_achat_id:
                record.avis_achat_id.write({
                    'op_numero': record.numero_op,
                    'date_op': record.date_op,
                })

    @api.onchange(
        'exercice_budgetaire',
        'budget_abreviation',
        'article_code',
        'paragraphe_code',
        'rubrique_code'
    )
    def _onchange_budget_codes(self):
        self._fill_budget_from_codes()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('numero_op'):
                vals['numero_op'] = vals['numero_op'].strip().upper()
            if vals.get('avis_achat_id'):
                avis_vals = self._get_avis_achat_values(vals['avis_achat_id'])
                for k, v in avis_vals.items():
                    if k not in vals or vals[k] is False or vals[k] is None:
                        vals[k] = v
            if vals.get('convention_id'):
                conv_vals = self._get_convention_values(vals['convention_id'])
                for k, v in conv_vals.items():
                    if k not in vals or vals[k] is False or vals[k] is None:
                        vals[k] = v
            if vals.get('marche_id') or vals.get('marche_echeance_id'):
                marche_vals = self._get_marche_values(vals.get('marche_id'), vals.get('marche_echeance_id'))
                for k, v in marche_vals.items():
                    if k not in vals or vals[k] is False or vals[k] is None:
                        vals[k] = v

        records = super().create(vals_list)
        records._update_avis_achat_op_infos()
        return records

    def write(self, vals):
        if vals.get('numero_op'):
            vals['numero_op'] = vals['numero_op'].strip().upper()
        if vals.get('avis_achat_id'):
            avis_vals = self._get_avis_achat_values(vals['avis_achat_id'])
            for k, v in avis_vals.items():
                if k not in vals:
                    vals[k] = v
        if vals.get('convention_id'):
            conv_vals = self._get_convention_values(vals['convention_id'])
            for k, v in conv_vals.items():
                if k not in vals:
                    vals[k] = v
        if vals.get('marche_id') or vals.get('marche_echeance_id'):
            marche_vals = self._get_marche_values(vals.get('marche_id'), vals.get('marche_echeance_id'))
            for k, v in marche_vals.items():
                if k not in vals:
                    vals[k] = v

        res = super().write(vals)
        if 'convention_id' in vals:
            self._fill_from_convention()
        if 'marche_id' in vals or 'marche_echeance_id' in vals:
            self._fill_from_marche()
        self._update_avis_achat_op_infos()
        if any(k in vals for k in ('state', 'date_paiement', 'cheque_date', 'ov_date', 'pvr_date')):
            self._sync_journal_financier_lignes()
        return res

    @api.constrains('marche_id', 'marche_echeance_id', 'beneficiaire_id', 'budget_rubrique_id', 'nature_depense_id', 'avis_achat_id', 'convention_id')
    def _check_marche_consistency_and_data(self):
        for record in self:
            sources_count = sum(1 for src in [record.avis_achat_id, record.convention_id, record.marche_id] if src)
            if sources_count > 1:
                raise ValidationError("Un Ordre de Paiement ne peut être rattaché simultanément qu'à une seule source d'engagement (Avis d'achat, Convention ou Marché).")

            if not record.marche_id:
                continue

            if record.marche_echeance_id and record.marche_echeance_id.marche_id != record.marche_id:
                raise ValidationError("L'échéance sélectionnée doit obligatoirement appartenir au marché sélectionné.")

            if record.beneficiaire_id and record.marche_id.beneficiaire_id and record.beneficiaire_id != record.marche_id.beneficiaire_id:
                raise ValidationError("Le bénéficiaire de l'Ordre de Paiement doit correspondre à celui du marché.")

            if record.budget_rubrique_id and record.marche_id.budget_rubrique_id and record.budget_rubrique_id != record.marche_id.budget_rubrique_id:
                raise ValidationError("La rubrique budgétaire de l'Ordre de Paiement doit correspondre à celle du marché.")

            if record.nature_depense_id and record.marche_id.nature_depense_id and record.nature_depense_id != record.marche_id.nature_depense_id:
                raise ValidationError("La nature de dépense de l'Ordre de Paiement doit correspondre à celle du marché.")

    @api.constrains('convention_id', 'montant_chiffre', 'state', 'beneficiaire_id', 'budget_rubrique_id')
    def _check_convention_ceiling_and_data(self):
        for record in self:
            if not record.convention_id:
                continue

            # Protection des données structurantes
            if record.beneficiaire_id and record.convention_id.beneficiaire_id and record.beneficiaire_id != record.convention_id.beneficiaire_id:
                raise ValidationError("Le bénéficiaire de l'Ordre de Paiement doit correspondre à celui de la convention.")

            if record.budget_rubrique_id and record.convention_id.budget_rubrique_id and record.budget_rubrique_id != record.convention_id.budget_rubrique_id:
                raise ValidationError("La rubrique budgétaire de l'Ordre de Paiement doit correspondre à celle de la convention.")

            # Contrôle du plafond (Option B : tous les OP non annulés draft, submitted, approved_1, approved_2, paid)
            if record.state != 'cancel':
                autres_ops = self.search([
                    ('convention_id', '=', record.convention_id.id),
                    ('state', '!=', 'cancel'),
                    ('id', '!=', record.id)
                ])
                cumul_autres = sum(autres_ops.mapped('montant_chiffre'))
                cumul_total = cumul_autres + (record.montant_chiffre or 0.0)
                plafond = record.convention_id.montant or 0.0

                if cumul_total > plafond:
                    disponible = max(0.0, plafond - cumul_autres)
                    raise ValidationError(
                        f"Le montant de cet Ordre de Paiement ({record.montant_chiffre:,.2f} DH) porte le cumul des engagements à {cumul_total:,.2f} DH, "
                        f"ce qui dépasse le plafond de la convention {record.convention_id.numero_convention} ({plafond:,.2f} DH). "
                        f"Solde disponible : {disponible:,.2f} DH."
                    )



    @api.constrains('numero_op')
    def _check_unique_numero_op(self):
        for record in self:
            if record.numero_op:
                duplicate = self.search([
                    ('numero_op', '=', record.numero_op.strip().upper()),
                    ('id', '!=', record.id)
                ], limit=1)

                if duplicate:
                    raise ValidationError("Ce numéro OP existe déjà.")

    @api.depends('budget_type', 'budget_modificatif')
    def _compute_budget_affichage(self):
        for record in self:
            modif_labels = {
                'modf_01': 'Budget Modf N°01',
                'modf_02': 'Budget Modf N°02',
                'modf_03': 'Budget Modf N°03',
                'modf_04': 'Budget initial',
            } 

            base = record.budget_type or "Fonctionnement"

            if record.budget_modificatif:
                record.budget_affichage = f"{base} - {modif_labels.get(record.budget_modificatif, '')}"
            else:
                record.budget_affichage = base

    @api.depends('type_compte')
    def _compute_compte_bancaire(self):
        for record in self:
            if record.type_compte == 'exploitation':
                record.compte_bancaire = '310 640 1017024004901101 42'
            elif record.type_compte == 'fond_propre':
                record.compte_bancaire = '310 640 1017024702028801 89'
            else:
                record.compte_bancaire = False





    @api.depends('montant_chiffre', 'montant_a_payer', 'appliquer_retenue_source')
    def _compute_montant_lettres(self):
        for record in self:
            amount = record.montant_a_payer if record.appliquer_retenue_source else record.montant_chiffre

            if amount:
                montant = int(amount)
                record.montant_lettres = record._number_to_french_words(montant).capitalize() + " dirhams"
            else:
                record.montant_lettres = ""

    @api.depends('montant_chiffre', 'nature_depense_id', 'nature_depense_id.retenue_source')
    def _compute_retenue_source(self):
        for record in self:
            if record.nature_depense_id.retenue_source and record.montant_chiffre > 5000:
                record.appliquer_retenue_source = True
                record.montant_ht = record.montant_chiffre
                record.tva_10 = round(record.montant_ht * 0.10, 2)
                record.ras_75 = round(record.tva_10 * 0.75, 2)
                record.tva_25 = round(record.tva_10 * 0.25, 2)
                record.montant_a_payer = round(record.montant_ht + record.tva_25, 2)
            else:
                record.appliquer_retenue_source = False
                record.montant_ht = 0.0
                record.tva_10 = 0.0
                record.ras_75 = 0.0
                record.tva_25 = 0.0
                record.montant_a_payer = record.montant_chiffre

    def _number_to_french_words(self, number):
        units = [
            "zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf",
            "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize",
            "dix-sept", "dix-huit", "dix-neuf"
        ]

        tens = [
            "", "", "vingt", "trente", "quarante", "cinquante", "soixante",
            "soixante", "quatre-vingt", "quatre-vingt"
        ]

        if number < 20:
            return units[number]

        if number < 100:
            ten = number // 10
            unit = number % 10

            if ten == 7:
                return "soixante-" + self._number_to_french_words(10 + unit)

            if ten == 9:
                return "quatre-vingt-" + self._number_to_french_words(10 + unit)

            if unit == 0:
                if ten == 8:
                    return "quatre-vingts"
                return tens[ten]

            if unit == 1 and ten not in [8]:
                return tens[ten] + " et un"

            return tens[ten] + "-" + units[unit]

        if number < 1000:
            hundred = number // 100
            rest = number % 100

            if hundred == 1:
                result = "cent"
            else:
                result = units[hundred] + " cent"

            if rest == 0:
                if hundred > 1:
                    return result + "s"
                return result

            return result + " " + self._number_to_french_words(rest)

        if number < 1000000:
            thousand = number // 1000
            rest = number % 1000

            if thousand == 1:
                result = "mille"
            else:
                result = self._number_to_french_words(thousand) + " mille"

            if rest == 0:
                return result

            return result + " " + self._number_to_french_words(rest)

        return str(number)

    @api.depends('montant_chiffre', 'ligne_ids.debit', 'ligne_ids.credit')
    def _compute_totaux(self):
        for record in self:
            record.total_debit = sum(line.debit for line in record.ligne_ids)
            record.total_credit = sum(line.credit for line in record.ligne_ids)
            record.imputation_actuelle = record.montant_chiffre

    @api.depends('rap', 'depenses_anterieures')
    def _compute_disponible(self):
        for record in self:
            record.disponible = (
                record.rap
                - record.depenses_anterieures
            )
            
    @api.depends('total_debit', 'total_credit')
    def _compute_equilibre_comptable(self):
        for record in self:
            record.equilibre_comptable = abs(record.total_debit - record.total_credit) < 0.01

    # =========================
    # Validations
    # =========================
    @api.constrains('montant_chiffre')
    def _check_montant(self):
        for record in self:
            if record.montant_chiffre <= 0:
                raise ValidationError("Le montant doit être supérieur à zéro.")

    
    def action_generate_imputation(self):
        for record in self:

            rubrique = self._find_budget_rubrique(record)

            if not rubrique:
                raise UserError("Aucune rubrique budgétaire trouvée pour ces codes.")

            record.budget_rubrique_id = rubrique
            record.chapitre = rubrique.chapitre_numero
            record.article = rubrique.article_intitule
            record.paragraphe = rubrique.paragraphe_intitule
            record.intitule_rubrique = rubrique.intitule_rubrique
            record.code_cgnc_principal = rubrique.code_cgnc
            record.budget_abreviation = rubrique.budget_abreviation

            if not record.montant_chiffre:
                raise UserError("Veuillez saisir le montant en chiffre.")

            if not record.compte_bancaire:
                raise UserError("Veuillez choisir le type de compte.")

            record.ligne_ids = [(5, 0, 0)]

            record.ligne_ids = [
                (0, 0, {
                    'code_cgnc': rubrique.code_cgnc,
                    'intitule': rubrique.intitule_rubrique,
                    'debit': record.montant_chiffre,
                    'credit': 0.0,
                }),
                (0, 0, {
                    'code_cgnc': record.compte_bancaire,
                    'intitule': "Trésorerie provinciale de Tanger",
                    'debit': 0.0,
                    'credit': record.montant_chiffre,
                }),
            ]
        

    # =========================
    # Workflow buttons
    # =========================
    def action_submit(self):
        for record in self:
            if not record.ligne_ids:
                raise UserError("Veuillez ajouter l'imputation comptable.")
            if not record.equilibre_comptable:
                raise UserError("Le total débit doit être égal au total crédit.")
            record.state = 'submitted'

    def action_approve_1(self):
        for record in self:
            record.sous_ordonnateur_id = self.env.user
            record.date_validation_1 = fields.Datetime.now()
            record.state = 'approved_1'

    def action_approve_2(self):
        for record in self:
            record.fonde_pouvoir_id = self.env.user
            record.date_validation_2 = fields.Datetime.now()
            record.state = 'approved_2'

    def action_mark_paid(self):
        for record in self:
            record.state = 'paid'
        self._sync_journal_financier_lignes()

    def action_cancel(self):
        for record in self:
            record.state = 'cancel'
        self._sync_journal_financier_lignes()

    def action_reset_draft(self):
        for record in self:
            record.state = 'draft'
        self._sync_journal_financier_lignes()

    def _sync_journal_financier_lignes(self):
        """
        Synchronise automatiquement les écritures du Journal Financier (US-JRN-003).
        Hypothèses techniques provisoires :
        - PC-17 : Découpage en 2 lignes (Net fournisseur + Retenue fiscale) si RAS active.
        - PC-18 : date_operation = OP.date_paiement (ou pièces chèque/OV ou context_today).
        """
        JournalLigne = self.env['journal.financier.ligne']
        for op in self:
            if op.state == 'paid':
                existing_active = JournalLigne.search([
                    ('op_id', '=', op.id),
                    ('active', '=', True)
                ])
                if existing_active:
                    continue

                existing_inactive = JournalLigne.search([
                    ('op_id', '=', op.id),
                    ('active', '=', False)
                ])
                if existing_inactive:
                    existing_inactive.write({'active': True})
                    continue

                date_op_val = op.date_paiement or op.cheque_date or op.ov_date or op.pvr_date
                if not date_op_val:
                    # Règle PC-18 : sans date de paiement renseignée, ne pas inventer silencieusement une date
                    continue

                compte_fin = 'subvention_exploitation' if op.type_compte == 'exploitation' else 'fonds_propres'
                ref_paiement = op.cheque_numero or op.ov_numero or op.pvr_numero or False

                date_bc_val = False
                if op.avis_achat_id:
                    date_bc_val = op.avis_achat_id.date_bc or op.avis_achat_id.date_avis
                elif op.convention_id:
                    date_bc_val = op.convention_id.date_convention
                elif op.marche_id:
                    date_bc_val = op.marche_id.date_marche

                base_vals = {
                    'numero_op': op.numero_op,
                    'compte_numero': op.rubrique_code,
                    'nature_rubrique': op.intitule_rubrique,
                    'annee_origine': op.exercice_origine or op.exercice_budgetaire,
                    'colonne_libre': False,
                    'avis_achat_numero': op.avis_achat_id.numero_avis if op.avis_achat_id else False,
                    'avis_achat_date': op.avis_achat_id.date_avis if op.avis_achat_id else False,
                    'date_pv_nomination': False,
                    'date_pv_ouverture': (op.avis_achat_id.date_ouverture or op.avis_achat_id.date_pv) if op.avis_achat_id else False,
                    'date_bc': date_bc_val,
                    'numero_bc': op.reference_engagement or False,
                    'numero_facture': op.facture_numero or False,
                    'reference_paiement': ref_paiement,
                    'date_operation': date_op_val,
                    'compte_financier': compte_fin,
                    'type_ecriture': 'depense_op',
                    'op_id': op.id,
                    'montant_recette': 0.0,
                    'date_decaissement': op.avis_achat_id.date_decaissement if op.avis_achat_id else False,
                }

                beneficiaire_name = op.beneficiaire_id.name if op.beneficiaire_id else "Bénéficiaire"

                if op.appliquer_retenue_source and op.ras_75 and op.ras_75 > 0:
                    vals_net = dict(base_vals,
                        libelle=beneficiaire_name,
                        montant_depense=op.montant_a_payer,
                        sequence=10
                    )
                    vals_ras = dict(base_vals,
                        libelle=f"Receveur de l'Administration Fiscale (RAS / {beneficiaire_name})",
                        montant_depense=op.ras_75,
                        sequence=11
                    )
                    JournalLigne.create([vals_net, vals_ras])
                else:
                    montant_dep = op.montant_a_payer if op.montant_a_payer else op.montant_chiffre
                    vals_unique = dict(base_vals,
                        libelle=beneficiaire_name,
                        montant_depense=montant_dep,
                        sequence=10
                    )
                    JournalLigne.create([vals_unique])

            elif op.state in ('cancel', 'draft'):
                lignes = JournalLigne.search([
                    ('op_id', '=', op.id),
                    ('active', '=', True)
                ])
                if lignes:
                    lignes.write({'active': False})

    # =========================
    # Dashboard KPIs (US-DASH-001)
    # =========================
    @api.model
    def get_dashboard_kpis(self, domain=None):
        """Retourne les indicateurs de synthèse en temps réel selon le domaine sélectionné."""
        records = self.search(domain or [])
        return {
            'total_count': len(records),
            'draft_count': len(records.filtered(lambda r: r.state == 'draft')),
            'submitted_count': len(records.filtered(lambda r: r.state == 'submitted')),
            'approved_1_count': len(records.filtered(lambda r: r.state == 'approved_1')),
            'approved_2_count': len(records.filtered(lambda r: r.state == 'approved_2')),
            'paid_count': len(records.filtered(lambda r: r.state == 'paid')),
            'cancel_count': len(records.filtered(lambda r: r.state == 'cancel')),
            'total_brut': sum(records.mapped('montant_chiffre') or [0.0]),
            'total_ras': sum(records.mapped('ras_75') or [0.0]),
            'total_net': sum(records.mapped('montant_a_payer') or [0.0]),
            'delai_moyen_status': "NON DÉFINI DANS LES SOURCES — À NE PAS INVENTER (Horodatages des étapes intermédiaires non modélisés)",
            'taux_rejet_status': "NON DÉFINI DANS LES SOURCES — À NE PAS INVENTER (Workflow de rejet US-WF-002 non implémenté)",
        }

    @api.model
    def get_budget_usage_summary(self, domain=None):
        """Agrège l'utilisation budgétaire par rubrique budgétaire confirmée."""
        records = self.search(domain or [])
        rubrique_map = {}
        for op in records:
            rub_id = op.budget_rubrique_id.id if op.budget_rubrique_id else 0
            if rub_id not in rubrique_map:
                rubrique_map[rub_id] = {
                    'rubrique_id': rub_id,
                    'rubrique_code': op.budget_rubrique_id.rubrique_code if op.budget_rubrique_id else (op.rubrique_code or 'Non assignée'),
                    'intitule_rubrique': op.budget_rubrique_id.intitule_rubrique if op.budget_rubrique_id else (op.intitule_rubrique or '-'),
                    'budget_abreviation': op.budget_abreviation or (op.budget_rubrique_id.budget_abreviation if op.budget_rubrique_id else '-'),
                    'nombre_op': 0,
                    'montant_brut': 0.0,
                    'montant_ras': 0.0,
                    'montant_net': 0.0,
                }
            rubrique_map[rub_id]['nombre_op'] += 1
            rubrique_map[rub_id]['montant_brut'] += op.montant_chiffre or 0.0
            rubrique_map[rub_id]['montant_ras'] += op.ras_75 or 0.0
            rubrique_map[rub_id]['montant_net'] += op.montant_a_payer or 0.0

        return list(rubrique_map.values())


class OrdrePaiementLigne(models.Model):
    _name = 'ordre.paiement.ligne'
    _description = "Ligne d'imputation comptable"

    ordre_id = fields.Many2one(
        'ordre.paiement',
        string="Ordre de paiement",
        required=True,
        ondelete='cascade'
    )

    currency_id = fields.Many2one(
        related='ordre_id.currency_id',
        store=True
    )

    code_cgnc = fields.Char(string="Code CGNC", required=True)
    intitule = fields.Char(string="Intitulé", required=True)

    debit = fields.Monetary(
        string="Débit",
        currency_field='currency_id',
        default=0.0
    )

    credit = fields.Monetary(
        string="Crédit",
        currency_field='currency_id',
        default=0.0
    )

    @api.constrains('debit', 'credit')
    def _check_debit_credit(self):
        for line in self:
            if line.debit < 0 or line.credit < 0:
                raise ValidationError("Débit et Crédit ne peuvent pas être négatifs.")
            if line.debit > 0 and line.credit > 0:
                raise ValidationError("Une ligne ne peut pas avoir Débit et Crédit en même temps.")


class OrdrePaiementDocument(models.Model):
    _name = 'ordre.paiement.document'
    _description = "Pièce justificative"

    ordre_id = fields.Many2one(
        'ordre.paiement',
        string="Ordre de paiement",
        required=True,
        ondelete='cascade'
    )

    type_document = fields.Selection([
        ('op', 'OP'),
        ('ov', 'OV'),
        ('avis_achat', "Avis d'achat"),
        ('decision', 'Décision'),
        ('pv', 'PV'),
        ('lettre_confirmation', 'Lettre de confirmation'),
        ('bc', 'BC'),
        ('facture', 'Facture'),
        ('bi', 'BI'),
        ('bl', 'BL'),
        ('br', 'BR'),
        ('decharge', 'Décharge'),
        ('jeton_signature', 'Jeton de signature'),
        ('autre', 'Autre'),
    ], string="Type document", required=True)

    numero_document = fields.Char(string="N° document")
    date_document = fields.Date(string="Date document")

    obligatoire = fields.Boolean(string="Obligatoire")
    fourni = fields.Boolean(string="Fourni")

    fichier = fields.Binary(string="Fichier joint")
    nom_fichier = fields.Char(string="Nom du fichier")

    note = fields.Text(string="Note")  





