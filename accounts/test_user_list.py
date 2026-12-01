from django.test import TestCase
from django.urls import reverse
from .models import User


class UserListTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(username="admin_test", role=User.Role.ADMINISTRATEUR)
        cls.seller = User.objects.create_user(username="vendeur_test", role=User.Role.VENDEUR)
        User.objects.create_user(username="stock_test", role=User.Role.GESTIONNAIRE_STOCK, is_active=False)

    def test_anonymous(self):
        self.assertEqual(self.client.get(reverse("accounts:user_list")).status_code, 302)

    def test_seller_denied(self):
        self.client.force_login(self.seller)
        self.assertEqual(self.client.get(reverse("accounts:user_list")).status_code, 403)

    def test_admin_list(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("accounts:user_list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["counts"], {"total": 3, "active": 2, "inactive": 1})

    def test_filters(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("accounts:user_list"), {"q": "stock", "status": "inactive", "role": User.Role.GESTIONNAIRE_STOCK})
        self.assertEqual(response.context["page_obj"].paginator.count, 1)

    def test_pagination(self):
        User.objects.bulk_create([User(username=f"extra{i}") for i in range(12)])
        self.client.force_login(self.admin)
        response = self.client.get(reverse("accounts:user_list"), {"page": 2})
        self.assertEqual(len(response.context["page_obj"].object_list), 5)
