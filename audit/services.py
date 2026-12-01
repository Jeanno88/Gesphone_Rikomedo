from ipaddress import ip_address
from .models import AuditLog

def record(request, action, *, module='Utilisateurs', target=None, status='success', description='', old=None, new=None, username=None, actor=None):
    if actor is None:
        actor = getattr(request, 'user', None)
    if not getattr(actor, 'is_authenticated', False):
        actor = None
    try:
        ip = str(ip_address(getattr(request, 'META', {}).get('REMOTE_ADDR', '')))
    except ValueError:
        ip = None
    # Explicit allowlist: never persist credentials, arbitrary POST data or headers.
    def safe(values):
        return {k: v for k,v in (values or {}).items() if k in {'role','is_active'} and isinstance(v,(str,bool))}
    return AuditLog.objects.create(actor=actor, actor_username=(username if username is not None else getattr(actor,'username',''))[:150], action=action, module=module, target_id=str(target.pk) if target else '', target_label=target.username if target else '', status=status, description=description, old_values=safe(old), new_values=safe(new), ip_address=ip)
