from odoo import fields, models


class MasterDocumentAccreditation(models.Model):
    _name = "master.document.accreditation"
    _description = "Document d'accreditation"
    _rec_name = "nom_document"

    nom_document = fields.Char(string="Nom document")
    annee_id = fields.Many2one("master.annee", string="Annee")
    accreditation_id = fields.Many2one("master.accreditation", string="Accréditation")
    coordonnateur_id = fields.Many2one(
        "master.enseignant", string="Coordonnateur",
        related="accreditation_id.responsable_id", store=True, readonly=False
    )
    fichier = fields.Binary(string="Fichier (PDF/Doc)", attachment=True)
    fichier_nom = fields.Char(string="Nom du fichier")
    type_document = fields.Selection([
        ('accreditation', 'Accréditation'),
        ('rapport', 'Rapport'),
        ('autre', 'Autre'),
    ], string="Type", default='accreditation')
