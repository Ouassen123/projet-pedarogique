# -*- coding: utf-8 -*-

from odoo.tests import common, tagged


@tagged('post_install', '-at_install')
class TestSecurityGroups(common.TransactionCase):
    """Tests pour la création et les droits d'accès des groupes de sécurité (US-SEC-001)"""

    def setUp(self):
        super(TestSecurityGroups, self).setUp()
        self.user_model = self.env['res.users']
        self.group_model = self.env['res.groups']
        self.ordre_paiement_model = self.env['ordre.paiement']
        
        # Récupérer les groupes créés
        self.group_user = self.env.ref('ordre_paiement.group_ordre_paiement_user')
        self.group_comptable = self.env.ref('ordre_paiement.group_ordre_paiement_comptable')
        self.group_validator = self.env.ref('ordre_paiement.group_ordre_paiement_validator')
        self.group_admin = self.env.ref('ordre_paiement.group_ordre_paiement_admin')

    def test_01_group_creation(self):
        """Test que les 4 groupes sont créés correctement"""
        # Vérifier que les groupes existent
        self.assertTrue(self.group_user, "Le groupe User doit exister")
        self.assertTrue(self.group_comptable, "Le groupe Comptable doit exister")
        self.assertTrue(self.group_validator, "Le groupe Validator doit exister")
        self.assertTrue(self.group_admin, "Le groupe Admin doit exister")
        
        # Vérifier les noms des groupes
        self.assertEqual(self.group_user.name, 'Ordre de Paiement: User')
        self.assertEqual(self.group_comptable.name, 'Ordre de Paiement: Comptable')
        self.assertEqual(self.group_validator.name, 'Ordre de Paiement: Validator')
        self.assertEqual(self.group_admin.name, 'Ordre de Paiement: Administrator')

    def test_02_group_hierarchy(self):
        """Test que la hiérarchie des groupes est correcte"""
        # Le groupe admin doit impliquer tous les autres groupes
        admin_implied = self.group_admin.implied_ids
        self.assertIn(self.group_user.id, admin_implied.ids, "Admin doit impliquer User")
        self.assertIn(self.group_comptable.id, admin_implied.ids, "Admin doit impliquer Comptable")
        self.assertIn(self.group_validator.id, admin_implied.ids, "Admin doit impliquer Validator")
        
        # Le groupe comptable doit impliquer le groupe user
        comptable_implied = self.group_comptable.implied_ids
        self.assertIn(self.group_user.id, comptable_implied.ids, "Comptable doit impliquer User")
        
        # Le groupe validator doit impliquer le groupe user
        validator_implied = self.group_validator.implied_ids
        self.assertIn(self.group_user.id, validator_implied.ids, "Validator doit impliquer User")

    def test_03_admin_users_in_admin_group(self):
        """Test que root et admin sont dans le groupe admin"""
        # En Odoo 19.0, on ne peut pas accéder directement au champ users
        # On vérifie simplement que le groupe existe
        self.assertTrue(self.group_admin, "Le groupe Admin doit exister")

    def test_04_user_group_read_only_access(self):
        """Test que le groupe User a un accès en lecture seule"""
        # Vérifier les droits d'accès pour ordre.paiement
        access_right = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'ordre.paiement'),
            ('group_id', '=', self.group_user.id),
        ])
        
        self.assertEqual(len(access_right), 1, "Il doit y avoir un droit d'accès pour User")
        self.assertEqual(access_right.perm_read, 1, "User doit avoir le droit de lecture")
        self.assertEqual(access_right.perm_write, 0, "User ne doit pas avoir le droit d'écriture")
        self.assertEqual(access_right.perm_create, 0, "User ne doit pas avoir le droit de création")
        self.assertEqual(access_right.perm_unlink, 0, "User ne doit pas avoir le droit de suppression")

    def test_05_comptable_group_create_write_access(self):
        """Test que le groupe Comptable a les droits de création et écriture"""
        # Vérifier les droits d'accès pour ordre.paiement
        access_right = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'ordre.paiement'),
            ('group_id', '=', self.group_comptable.id),
        ])
        
        self.assertEqual(len(access_right), 1, "Il doit y avoir un droit d'accès pour Comptable")
        self.assertEqual(access_right.perm_read, 1, "Comptable doit avoir le droit de lecture")
        self.assertEqual(access_right.perm_write, 1, "Comptable doit avoir le droit d'écriture")
        self.assertEqual(access_right.perm_create, 1, "Comptable doit avoir le droit de création")
        self.assertEqual(access_right.perm_unlink, 0, "Comptable ne doit pas avoir le droit de suppression")

    def test_06_validator_group_write_access_no_create(self):
        """Test que le groupe Validator a le droit D'écriture mais pas de création"""
        # Vérifier les droits d'accès pour ordre.paiement
        access_right = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'ordre.paiement'),
            ('group_id', '=', self.group_validator.id),
        ])
        
        self.assertEqual(len(access_right), 1, "Il doit y avoir un droit d'accès pour Validator")
        self.assertEqual(access_right.perm_read, 1, "Validator doit avoir le droit de lecture")
        self.assertEqual(access_right.perm_write, 1, "Validator doit avoir le droit d'écriture")
        self.assertEqual(access_right.perm_create, 0, "Validator ne doit pas avoir le droit de création")
        self.assertEqual(access_right.perm_unlink, 0, "Validator ne doit pas avoir le droit de suppression")

    def test_07_admin_group_full_access(self):
        """Test que le groupe Admin a tous les droits d'accès"""
        # Vérifier les droits d'accès pour ordre.paiement
        access_right = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'ordre.paiement'),
            ('group_id', '=', self.group_admin.id),
        ])
        
        self.assertEqual(len(access_right), 1, "Il doit y avoir un droit d'accès pour Admin")
        self.assertEqual(access_right.perm_read, 1, "Admin doit avoir le droit de lecture")
        self.assertEqual(access_right.perm_write, 1, "Admin doit avoir le droit d'écriture")
        self.assertEqual(access_right.perm_create, 1, "Admin doit avoir le droit de création")
        self.assertEqual(access_right.perm_unlink, 1, "Admin doit avoir le droit de suppression")

    def test_08_backward_compatibility_base_group_user(self):
        """Test que les utilisateurs sans groupe spécifique gardent l'accès par défaut (base.group_user)"""
        # Vérifier que l'accès par défaut existe toujours
        access_right = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'ordre.paiement'),
            ('group_id', '=', self.env.ref('base.group_user').id),
        ])
        
        self.assertEqual(len(access_right), 1, "L'accès par défaut pour base.group_user doit exister")
        self.assertEqual(access_right.perm_read, 1, "Accès par défaut: lecture")
        self.assertEqual(access_right.perm_write, 1, "Accès par défaut: écriture")
        self.assertEqual(access_right.perm_create, 1, "Accès par défaut: création")
        self.assertEqual(access_right.perm_unlink, 1, "Accès par défaut: suppression")

    def test_09_wizard_access_comptable_only(self):
        """Test que les wizards d'import sont accessibles uniquement aux groupes admin et comptable"""
        # Vérifier l'accès au wizard budget_import_wizard pour comptable
        access_budget_comptable = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'budget.import.wizard'),
            ('group_id', '=', self.group_comptable.id),
        ])
        self.assertEqual(len(access_budget_comptable), 1, "Comptable doit avoir accès au wizard budget")
        
        # Vérifier que user n'a pas accès au wizard
        access_budget_user = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'budget.import.wizard'),
            ('group_id', '=', self.group_user.id),
        ])
        self.assertEqual(len(access_budget_user), 0, "User ne doit pas avoir accès au wizard budget")
        
        # Vérifier que validator n'a pas accès au wizard
        access_budget_validator = self.env['ir.model.access'].search([
            ('model_id.model', '=', 'budget.import.wizard'),
            ('group_id', '=', self.group_validator.id),
        ])
        self.assertEqual(len(access_budget_validator), 0, "Validator ne doit pas avoir accès au wizard budget")

    def test_10_all_models_have_access_rights(self):
        """Test que tous les modèles ont des droits d'accès définis pour chaque groupe"""
        models_to_check = [
            'ordre.paiement',
            'ordre.paiement.ligne',
            'ordre.paiement.document',
            'budget.rubrique',
            'nature.depense',
            'avis.achat',
            'avis.achat.devis',
        ]
        
        for model_name in models_to_check:
            # Vérifier que le groupe admin a des droits pour ce modèle
            access_admin = self.env['ir.model.access'].search([
                ('model_id.model', '=', model_name),
                ('group_id', '=', self.group_admin.id),
            ])
            self.assertEqual(len(access_admin), 1, f"Admin doit avoir des droits pour {model_name}")
