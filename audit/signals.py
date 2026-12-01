from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver
from .services import record

@receiver(user_logged_in, dispatch_uid='audit.login')
def login(sender, request, user, **kwargs):
    record(request, 'login', module='Authentification', target=user, username=user.username, actor=user)

@receiver(user_logged_out, dispatch_uid='audit.logout')
def logout(sender, request, user, **kwargs):
    if user is not None:
        record(request, 'logout', module='Authentification', target=user, actor=user)

@receiver(user_login_failed, dispatch_uid='audit.login_failed')
def failed(sender, credentials, request, **kwargs):
    record(request, 'login_failed', module='Authentification', status='failure', username=str(credentials.get('username','')))
