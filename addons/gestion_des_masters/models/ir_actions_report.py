from odoo import api, models
import re


class IrActionsReport(models.Model):
    _inherit = "ir.actions.report"

    @api.model
    def _build_wkhtmltopdf_args(
        self,
        paperformat_id,
        landscape,
        specific_paperformat_args=None,
        set_viewport_size=False,
    ):
        command_args = super()._build_wkhtmltopdf_args(
            paperformat_id,
            landscape,
            specific_paperformat_args=specific_paperformat_args,
            set_viewport_size=set_viewport_size,
        )

        if "--encoding" not in command_args:
            command_args.extend(["--encoding", "utf-8"])

        # For the diplome paperformat, replace -s A4 with explicit page
        # dimensions to avoid wkhtmltopdf pixel-rounding (209.9mm instead
        # of 210mm at 96 DPI).
        if paperformat_id and paperformat_id.format == "A4" and landscape:
            for i, arg in enumerate(command_args):
                if arg in ("-s", "--page-size") and i + 1 < len(command_args):
                    if command_args[i + 1].upper() == "A4":
                        command_args[i] = "--page-width"
                        command_args[i + 1] = "297mm"
                        command_args.extend(["--page-height", "210mm"])
                    break

        return command_args

    def _render_qweb_pdf(self, report_ref, res_ids=None, data=None):
        pdf_content, ext = super()._render_qweb_pdf(report_ref, res_ids=res_ids, data=data)

        # Fix MediaBox for the diplome report: wkhtmltopdf rounds to integer
        # PostScript points (842x595), but exact A4 landscape is
        # 841.88976 x 595.27559 pt = 297.0 x 210.0 mm.
        report = self._get_report(report_ref)
        if report.report_name == "gestion_des_masters.report_diplome_template":
            pdf_content = self._fix_a4_mediabox(pdf_content)

        return pdf_content, ext

    @staticmethod
    def _fix_a4_mediabox(pdf_bytes):
        """Replace integer-rounded MediaBox values with exact A4 dimensions."""
        exact_w = b"841.88976"
        exact_h = b"595.27559"
        # Match /MediaBox [0 0 842 595] or /MediaBox[0 0 842 595]
        pattern = rb"/MediaBox\s*\[\s*0\s+0\s+842\s+595\s*\]"
        replacement = b"/MediaBox [0 0 " + exact_w + b" " + exact_h + b"]"
        fixed = re.sub(pattern, replacement, pdf_bytes)
        return fixed
