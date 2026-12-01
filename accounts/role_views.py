from django.shortcuts import render
from django.views.decorators.http import require_safe
from .permissions import administrator_required
from .rbac import GROUPS, MODULES, allowed
from .models import User

@administrator_required
@require_safe
def role_list(request):
    role = request.GET.get('role','ADMIN')
    if role not in GROUPS:
        role = 'ADMIN'
    cards = [{'code':code,'label':label,'group':GROUPS[code]} for code,label in User.Role.choices]
    rows = [{'label':label,'view':allowed(role,key),'manage':allowed(role,key,'manage')} for key,label,_ in MODULES]
    return render(request,'accounts/role_list.html',{'cards':cards,'rows':rows,'selected':role,'selected_label':dict(User.Role.choices)[role]})
