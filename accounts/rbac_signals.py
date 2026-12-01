from django.db.models.signals import post_save, post_migrate
from django.dispatch import receiver
from .models import User
from .rbac import initialize, sync_user

@receiver(post_save, sender=User, dispatch_uid='gesphone_sync_role')
def sync_role(sender, instance, raw=False, using='default', **kwargs):
    if not raw:
        sync_user(instance, using)

@receiver(post_migrate, dispatch_uid='gesphone_initialize_rbac')
def initialize_roles(sender, using, **kwargs):
    if sender.label == 'accounts':
        initialize(using)
