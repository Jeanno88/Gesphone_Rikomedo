from django.test import TestCase, Client
from django.urls import reverse
from .models import User

class UserLifecycleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username='life_admin', role=User.Role.ADMINISTRATEUR, is_superuser=True)
        cls.seller = User.objects.create_user(username='life_seller', role=User.Role.VENDEUR, password='Old!River7392')
    def setUp(self):
        self.client.force_login(self.admin)
    def status(self, action, account=None):
        return reverse('accounts:user_status', args=[(account or self.seller).pk, action])
    def reset(self, account=None):
        return reverse('accounts:user_password_reset', args=[(account or self.seller).pk])
    def test_get_no_change(self):
        self.assertEqual(self.client.get(self.status('deactivate')).status_code, 200)
        self.seller.refresh_from_db()
        self.assertTrue(self.seller.is_active)
    def test_deactivate_and_activate(self):
        self.client.post(self.status('deactivate'))
        self.seller.refresh_from_db()
        self.assertFalse(self.seller.is_active)
        self.assertFalse(Client().login(username=self.seller.username,password='Old!River7392'))
        self.client.post(self.status('activate'))
        self.seller.refresh_from_db()
        self.assertTrue(self.seller.is_active)
    def test_self_denied(self):
        self.assertEqual(self.client.post(self.status('deactivate', self.admin)).status_code, 403)
        self.assertEqual(self.client.get(self.reset(self.admin)).status_code, 403)
    def test_seller_denied(self):
        self.client.force_login(self.seller)
        self.assertEqual(self.client.post(self.status('deactivate', self.admin)).status_code, 403)
        self.assertEqual(self.client.get(self.reset()).status_code, 403)
    def test_reset(self):
        other = Client(); other.force_login(self.seller)
        self.assertEqual(self.client.post(self.reset(), {'new_password1':'New!Forest7392','new_password2':'New!Forest7392'}).status_code,302)
        self.seller.refresh_from_db()
        self.assertTrue(self.seller.check_password('New!Forest7392'))
        self.assertFalse(self.seller.check_password('Old!River7392'))
        self.assertEqual(other.get(reverse('dashboard')).status_code,302)
    def test_mismatch(self):
        self.assertEqual(self.client.post(self.reset(), {'new_password1':'New!Forest7392','new_password2':'different'}).status_code,200)
        self.seller.refresh_from_db()
        self.assertTrue(self.seller.check_password('Old!River7392'))
    def test_privileged_target(self):
        ordinary = User.objects.create_user(username='ordinary_admin', role=User.Role.ADMINISTRATEUR)
        self.client.force_login(ordinary)
        self.assertEqual(self.client.post(self.status('deactivate',self.admin)).status_code,403)
        self.assertEqual(self.client.get(self.reset(self.admin)).status_code,403)
    def test_csrf(self):
        client=Client(enforce_csrf_checks=True); client.force_login(self.admin)
        self.assertEqual(client.post(self.status('deactivate')).status_code,403)
    def test_last_business_admin(self):
        tech=User.objects.create_user(username='tech',role=User.Role.VENDEUR,is_superuser=True)
        self.client.force_login(tech)
        self.client.post(self.status('deactivate',self.admin))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
