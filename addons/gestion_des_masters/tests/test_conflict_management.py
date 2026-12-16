from base64 import b64encode
from datetime import date

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged("-at_install", "post_install")
class TestConflictManagement(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.department_economy = cls.env["master.departement"].create({
            "nom": "Sciences Economiques et de Gestion",
        })
        cls.department_other = cls.env["master.departement"].create({
            "nom": "Droit Privé",
        })
        cls.year_2022 = cls.env["master.annee"].create({"annee": date(2022, 9, 1)})
        cls.year_2023 = cls.env["master.annee"].create({"annee": date(2023, 9, 1)})
        cls.year_2024 = cls.env["master.annee"].create({"annee": date(2024, 9, 1)})

        cls.teacher = cls.env["master.enseignant"].create({
            "nom": "Benali",
            "prenom": "Sara",
            "departement_id": cls.department_economy.id,
        })
        cls.substitute = cls.env["master.enseignant"].create({
            "nom": "El Idrissi",
            "prenom": "Yassine",
            "departement_id": cls.department_economy.id,
        })

        cls.filiere_fr = cls.env["master.filiere"].create({
            "code_filiere": "ECO-FR",
            "cycle": "master",
            "nom_filiere_fr": "Master Économie et Gestion",
            "nom_filiere_ar": "ماستر الاقتصاد والتدبير",
            "langue_principale": "FRANCAIS",
            "departement_id": cls.department_economy.id,
        })
        cls.filiere_ar = cls.env["master.filiere"].create({
            "code_filiere": "ECO-AR",
            "cycle": "master",
            "nom_filiere_fr": "Master Droit en arabe",
            "nom_filiere_ar": "ماستر القانون العربي",
            "langue_principale": "ARABE",
            "departement_id": cls.department_economy.id,
        })

        cls.module = cls.env["master.module"].create({
            "code_module": "ECO101",
            "nom_module": "Introduction à l'économie",
            "filiere_id": cls.filiere_fr.id,
            "annee_id": cls.year_2022.id,
            "vh_global": 30,
        })
        cls.affectation = cls.env["master.affectation"].create({
            "module_id": cls.module.id,
            "enseignant_id": cls.teacher.id,
            "volume_horaire_attribue": 30,
        })

    def _binary_pdf(self, content=b"PDF"):
        return b64encode(content).decode()

    def test_filiere_language_detection(self):
        self.assertEqual(self.filiere_fr._get_document_language(), "fr")
        self.assertEqual(self.filiere_fr._get_document_language_label(), "Français")
        self.assertEqual(self.filiere_ar._get_document_language(), "ar")
        self.assertEqual(self.filiere_ar._get_document_language_label(), "Arabe")

    def test_passation_action_and_signed_document_helpers(self):
        action = self.affectation.action_nouvelle_passation()
        self.assertEqual(action["context"]["default_type_document"], "passation")
        self.assertEqual(action["context"]["default_affectation_id"], self.affectation.id)
        self.assertIn("Passation", action["context"]["default_nom_document"])

        resignation_action = self.affectation.action_nouvelle_resignation()
        self.assertEqual(resignation_action["context"]["default_type_document"], "resignation")
        self.assertIn("résignation", resignation_action["name"].lower())

        renonciation_action = self.affectation.action_nouvelle_renonciation()
        self.assertEqual(renonciation_action["context"]["default_type_document"], "renonciation")
        self.assertIn("renonciation", renonciation_action["name"].lower())

        document = self.env["master.document.affectation"].create({
            "nom_document": "Passation test",
            "type_document": "passation",
            "affectation_id": self.affectation.id,
            "enseignant_to_id": self.substitute.id,
            "fichier": self._binary_pdf(),
        })
        self.assertEqual(document._get_document_title(), "PASSATION D'ENSEIGNEMENT")
        self.assertEqual(document._get_remplacement_name(), "Yassine El Idrissi")
        document.fichier_signe = self._binary_pdf(b"signed")
        document.action_mark_signed()
        self.assertTrue(document.date_signature)

    def test_document_language_and_titles_follow_filiere(self):
        module_ar = self.env["master.module"].create({
            "code_module": "ECO201",
            "nom_module": "التدبير المالي",
            "filiere_id": self.filiere_ar.id,
            "annee_id": self.year_2023.id,
            "vh_global": 20,
        })
        affectation_ar = self.env["master.affectation"].create({
            "module_id": module_ar.id,
            "enseignant_id": self.teacher.id,
            "volume_horaire_attribue": 20,
        })
        document = self.env["master.document.affectation"].create({
            "nom_document": "Renonciation test",
            "type_document": "renonciation",
            "affectation_id": affectation_ar.id,
            "fichier": self._binary_pdf(),
        })
        self.assertEqual(document.langue_document, "ar")
        self.assertIn("التنازل", document._get_document_title())

    def test_remplacement_validation(self):
        session = self.env["master.emploi.temps"].create({
            "filiere_id": self.filiere_fr.id,
            "module_id": self.module.id,
            "enseignant_id": self.teacher.id,
            "date": fields.Date.to_date("2023-10-02"),
            "heure_debut": 9.0,
            "heure_fin": 11.0,
        })
        self.assertEqual(session.enseignant_effectif_id, self.teacher)
        session.enseignant_remplacement_id = self.substitute
        session._compute_enseignant_effectif()
        self.assertEqual(session.enseignant_effectif_id, self.substitute)
        with self.assertRaises(ValidationError):
            session.enseignant_remplacement_id = self.teacher
            session._check_remplacement_enseignant()

    def test_dashboard_economic_domains_and_actions(self):
        dashboard = self.env["master.dashboard"].create({
            "filter_departement_id": self.department_economy.id,
        })

        session_eco = self.env["master.emploi.temps"].create({
            "filiere_id": self.filiere_fr.id,
            "module_id": self.module.id,
            "enseignant_id": self.teacher.id,
            "date": fields.Date.to_date("2024-03-12"),
            "heure_debut": 9.0,
            "heure_fin": 11.0,
        })
        session_other = self.env["master.emploi.temps"].create({
            "filiere_id": self.filiere_fr.id,
            "module_id": self.module.id,
            "enseignant_id": self.teacher.id,
            "date": fields.Date.to_date("2025-03-12"),
            "heure_debut": 12.0,
            "heure_fin": 14.0,
        })

        conflict_eco = self.env["master.document.affectation"].create({
            "nom_document": "Renonciation économique",
            "type_document": "renonciation",
            "affectation_id": self.affectation.id,
            "date_creation": fields.Date.to_date("2023-05-10"),
            "fichier": self._binary_pdf(),
        })
        self.env["master.document.affectation"].create({
            "nom_document": "Renonciation hors périmètre",
            "type_document": "renonciation",
            "affectation_id": self.affectation.id,
            "date_creation": fields.Date.to_date("2025-05-10"),
            "fichier": self._binary_pdf(),
        })

        self.assertIn(self.department_economy.id, dashboard._domain_economique_scope()[0][2])
        self.assertIn(("date", ">=", fields.Date.to_date("2022-01-01")), dashboard._domain_economique_2022_2024_sessions())
        self.assertIn(("date_creation", ">=", fields.Date.to_date("2022-01-01")), dashboard._domain_economique_2022_2024_conflicts())

        self.assertEqual(self.env["master.emploi.temps"].search_count(dashboard._domain_economique_2022_2024_sessions()), 1)
        self.assertEqual(self.env["master.document.affectation"].search_count(dashboard._domain_economique_2022_2024_conflicts()), 1)

        action_sessions = dashboard.action_voir_seances_economiques_2022_2024()
        action_conflicts = dashboard.action_voir_conflits_economiques_2022_2024()
        self.assertEqual(action_sessions["res_model"], "master.emploi.temps")
        self.assertEqual(action_conflicts["res_model"], "master.document.affectation")
        self.assertEqual(session_eco.filiere_id.departement_id, self.department_economy)
        self.assertNotEqual(session_other.date.year, 2024)
        self.assertEqual(conflict_eco.langue_document, "fr")
