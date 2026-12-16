from odoo import models


class ReportDiplome(models.AbstractModel):
    _name = "report.gestion_des_masters.report_diplome_template"
    _description = "Rapport diplôme"

    def _get_report_values(self, docids, data=None):
        docs = self.env["formation.diplome"].browse(docids).sorted(key=lambda record: ((record.numero or ""), record.id))
        return {
            "doc_ids": docs.ids,
            "doc_model": "formation.diplome",
            "docs": docs,
            "data": data or {},
        }
