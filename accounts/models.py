
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):

    class Role(models.TextChoices):
        ADMINISTRATEUR = "ADMIN", "Administrateur"
        GESTIONNAIRE = "GEST", "Gestionnaire"
        VENDEUR = "VEN", "Vendeur"
        GESTIONNAIRE_STOCK = "STOCK", "Gestionnaire de stock"

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.VENDEUR,
        verbose_name="Rôle"
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Téléphone"
    )

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
