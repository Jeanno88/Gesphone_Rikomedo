from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from .models import User

GROUPS = dict(ADMIN='Administrateurs', GEST='Gestionnaires', VEN='Vendeurs', STOCK='Gestionnaires de stock')
MODULES = (
 ('dashboard','Tableau de bord',(2,2,2,2)),
 ('users','Utilisateurs',(2,0,0,0)),
 ('products','Produits',(2,2,1,1)),
 ('stock','Stocks',(2,2,1,2)),
 ('suppliers','Fournisseurs',(2,2,0,2)),
 ('purchases','Approvisionnements',(2,2,0,2)),
 ('customers','Clients',(2,2,2,0)),
 ('sales','Ventes',(2,2,2,0)),
 ('expenses','Dépenses',(2,2,0,0)),
 ('reports','Rapports financiers',(2,2,0,0)),
 ('settings','Paramétrage',(2,0,0,0)),
)
ACTIONS = ('view','manage')

def allowed(role, module, action='view'):
    if role not in GROUPS or action not in ACTIONS:
        return False
    return any(key == module and levels[list(GROUPS).index(role)] >= (1 if action == 'view' else 2) for key, _, levels in MODULES)

def can_access(user, module, action='view'):
    if not user.is_authenticated or not user.is_active or action not in ACTIONS or module not in {m[0] for m in MODULES}:
        return False
    if user.is_superuser:
        return True
    return allowed(user.role, module, action) and user.has_perm(f'accounts.gesphone_{module}_{action}')

@transaction.atomic
def initialize(using='default'):
    ct = ContentType.objects.db_manager(using).get_for_model(User)
    permissions = {}
    for module, label, _ in MODULES:
        for action in ACTIONS:
            perm, _ = Permission.objects.using(using).get_or_create(content_type=ct, codename=f'gesphone_{module}_{action}', defaults={'name': f'{label} : {action}'})
            permissions[module, action] = perm
    for role, name in GROUPS.items():
        group, _ = Group.objects.using(using).get_or_create(name=name)
        group.permissions.set([perm for (module, action), perm in permissions.items() if allowed(role,module,action)])
    for user in User.objects.using(using).all().iterator():
        sync_user(user, using)

def sync_user(user, using='default'):
    if not user.pk or user.role not in GROUPS:
        return
    group, _ = Group.objects.using(using).get_or_create(name=GROUPS[user.role])
    # Fixed business roles; remove other managed roles, preserve unrelated groups.
    user.groups.remove(*Group.objects.using(using).filter(name__in=GROUPS.values()).exclude(pk=group.pk))
    user.groups.add(group)
    for attr in ('_perm_cache','_group_perm_cache','_user_perm_cache'):
        user.__dict__.pop(attr, None)
