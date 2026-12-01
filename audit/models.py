from django.conf import settings
from django.db import models

class AuditLog(models.Model):
    class Status(models.TextChoices):
        SUCCESS = 'success', 'Succès'
        FAILURE = 'failure', 'Échec'
        DENIED = 'denied', 'Refusé'
    class Action(models.TextChoices):
        LOGIN = 'login', 'Connexion'
        LOGIN_FAILED = 'login_failed', 'Connexion échouée'
        LOGOUT = 'logout', 'Déconnexion'
        CREATE = 'create', 'Création'
        UPDATE = 'update', 'Modification'
        ROLE = 'role', 'Changement de rôle'
        ACTIVATE = 'activate', 'Activation'
        DEACTIVATE = 'deactivate', 'Désactivation'
        PASSWORD = 'password', 'Réinitialisation du mot de passe'
        DENIED = 'access_denied', 'Accès interdit'
        EXPORT = 'export', 'Export CSV'
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='audit_events')
    actor_username = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=32, choices=Action.choices)
    module = models.CharField(max_length=80)
    target_id = models.CharField(max_length=80, blank=True)
    target_label = models.CharField(max_length=150, blank=True)
    description = models.CharField(max_length=250, blank=True)
    old_values = models.JSONField(default=dict, blank=True)
    new_values = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.SUCCESS)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    class Meta:
        ordering = ['-created_at', '-pk']
        indexes = [models.Index(fields=['action','created_at'], name='audit_action_date_idx')]
