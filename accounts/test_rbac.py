from django.test import TestCase
from django.urls import reverse
from .models import User
from .rbac import can_access, GROUPS, initialize

class RBACTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='rbac_test',role='VEN',password='Test-password-123!')
    def test_group(self):
        self.assertEqual(list(self.user.groups.values_list('name',flat=True)),[GROUPS['VEN']])
    def test_read_only(self):
        self.assertTrue(can_access(self.user,'products'))
        self.assertFalse(can_access(self.user,'products','manage'))
    def test_change_role(self):
        self.user.role='STOCK'; self.user.save(update_fields=['role'])
        self.assertTrue(can_access(self.user,'stock','manage'))
        self.assertFalse(can_access(self.user,'sales'))
        self.assertFalse(self.user.groups.filter(name=GROUPS['VEN']).exists())
    def test_denied(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('accounts:role_list')).status_code,403)
    def test_admin(self):
        self.user.role='ADMIN'; self.user.save()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('accounts:role_list')).status_code,200)
    def test_inactive(self):
        self.user.is_active=False; self.user.save()
        self.assertFalse(can_access(self.user,'dashboard'))
    def test_idempotent(self):
        initialize(); initialize()
        self.assertEqual(self.user.groups.filter(name=GROUPS['VEN']).count(),1)
