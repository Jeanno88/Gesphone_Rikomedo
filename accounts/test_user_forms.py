from django.test import TestCase
from django.urls import reverse
from .models import User

class UserFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username='admin_test', role=User.Role.ADMINISTRATEUR)
        cls.seller = User.objects.create_user(username='seller', role=User.Role.VENDEUR)

    def data(self):
        return dict(username='new_seller', first_name='Jean', last_name='Test', email='', phone='', role=User.Role.VENDEUR, is_active='on', password1='Violet!River7392', password2='Violet!River7392')

    def test_create(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('accounts:user_create'), self.data()).status_code, 302)
        self.assertTrue(User.objects.get(username='new_seller').check_password(self.data()['password1']))

    def test_duplicate(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('accounts:user_create'), {**self.data(), 'username':'seller'}).status_code, 200)
        self.assertEqual(User.objects.filter(username='seller').count(), 1)

    def test_mismatch(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('accounts:user_create'), {**self.data(), 'password2':'wrong'})
        self.assertFalse(User.objects.filter(username='new_seller').exists())

    def test_edit(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('accounts:user_edit', args=[self.seller.pk]), {**self.data(), 'username':'seller'}).status_code, 302)
        self.seller.refresh_from_db()
        self.assertEqual(self.seller.first_name, 'Jean')

    def test_seller_denied(self):
        self.client.force_login(self.seller)
        self.assertEqual(self.client.post(reverse('accounts:user_create'), self.data()).status_code, 403)
        self.assertEqual(self.client.get(reverse('accounts:user_edit', args=[self.admin.pk])).status_code, 403)

    def test_admin_escalation_denied(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('accounts:user_create'), {**self.data(), 'role':User.Role.ADMINISTRATEUR})
        self.assertFalse(User.objects.filter(username='new_seller').exists())
