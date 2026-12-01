from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from .rbac import can_access

def module_required(module, action='view'):
    def decorate(view):
        @login_required
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not can_access(request.user, module, action):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapped
    return decorate

administrator_required = module_required('users', 'manage')
