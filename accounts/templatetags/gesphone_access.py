from django import template
from accounts.rbac import can_access
register = template.Library()
@register.simple_tag
def access(user, module, action='view'):
    return can_access(user, module, action)
