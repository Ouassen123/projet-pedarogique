#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from odoo import fields, models, api


class MasterDocumentEnseignant(models.Model):
    _name = "master.document.enseignant"
    _description = "Document de l'enseignant"
    _rec_name = "nom_document"
    _order = "date_creation desc"
    
    nom_document = fields.Char(string="Nom du document", required=True)
    type_document = fields.Selection([
        ("cv", "CV (Curriculum Vitae)"),
        ("engagement", "Lettre d'engagement socio-économique"),
        ("convention", "Convention"),
        ("opportunite", "Rapport d'opportunité"),
    ], string="Type de document", required=True)
    
    enseignant_id = fields.Many2one("master.enseignant", string="Enseignant", required=True, ondelete="cascade")
    date_creation = fields.Date(string="Date de création", default=fields.Date.today)
    date_upload = fields.Datetime(string="Date d'upload", default=fields.Datetime.now, readonly=True)
    
    fichier = fields.Binary(string="Fichier", required=True, attachment=True)
    fichier_nom = fields.Char(string="Nom du fichier")
    fichier_signe = fields.Binary(string="Fichier signé", attachment=True)
    fichier_signe_nom = fields.Char(string="Nom du fichier signé")
    date_signature = fields.Date(string="Date de signature")
    
    description = fields.Text(string="Description")
    actif = fields.Boolean(string="Actif", default=True)
    
    # Related fields for filtering
    grade_enseignant = fields.Char(related="enseignant_id.grade_nom", string="Grade", store=True, readonly=True)
    specialite_enseignant = fields.Char(related="enseignant_id.specialite_nom", string="Spécialité", store=True, readonly=True)

    def action_mark_signed(self):
        for rec in self:
            if rec.fichier_signe:
                rec.date_signature = fields.Date.context_today(rec)
