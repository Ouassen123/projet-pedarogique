#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from odoo import fields, models, api


class MasterAutreDocument(models.Model):
    _name = "master.autre.document"
    _description = "Autre document"
    _rec_name = "nom_document"
    _order = "date_creation desc"
    
    nom_document = fields.Char(string="Nom du document", required=True)
    type_document = fields.Selection([
        ("administratif", "Administratif"),
        ("pedagogique", "Pédagogique"),
        ("recherche", "Recherche"),
        ("partenariat", "Partenariat"),
        ("autre", "Autre"),
    ], string="Type de document", required=True, default="autre")
    
    reference = fields.Char(string="Référence")
    date_creation = fields.Date(string="Date de création", default=fields.Date.today)
    date_upload = fields.Datetime(string="Date d'upload", default=fields.Datetime.now, readonly=True)
    
    fichier = fields.Binary(string="Fichier", required=True, attachment=True)
    fichier_nom = fields.Char(string="Nom du fichier")
    
    description = fields.Text(string="Description")
    actif = fields.Boolean(string="Actif", default=True)
    
    cree_par = fields.Many2one("res.users", string="Créé par", default=lambda self: self.env.user, readonly=True)
    
    # For linking to other models if needed
    filiere_id = fields.Many2one("master.filiere", string="Filière (optionnel)")
    accreditation_id = fields.Many2one("master.accreditation", string="Accréditation (optionnel)")
