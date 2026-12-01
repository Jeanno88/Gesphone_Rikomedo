import csv
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_GET
from accounts.permissions import administrator_required
from .models import AuditLog
from .services import record

def filtered(request):
    qs = AuditLog.objects.all()
    f = {k:request.GET.get(k,'')[:200] for k in ('q','action','actor','status','start','end')}
    if f['q']:
        qs = qs.filter(Q(actor_username__icontains=f['q'])|Q(target_label__icontains=f['q'])|Q(description__icontains=f['q'])|Q(module__icontains=f['q']))
    if f['actor']: qs = qs.filter(actor_username__iexact=f['actor'])
    if f['action'] in AuditLog.Action.values: qs = qs.filter(action=f['action'])
    if f['status'] in AuditLog.Status.values: qs = qs.filter(status=f['status'])
    for key, lookup in [('start','created_at__date__gte'),('end','created_at__date__lte')]:
        try: date = parse_date(f[key])
        except ValueError: date = None
        if date: qs = qs.filter(**{lookup:date})
    return qs,f

@administrator_required
@require_GET
def audit_list(request):
    qs,f = filtered(request)
    qs = qs.order_by('-created_at', '-pk')
    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    page_range = list(paginator.get_elided_page_range(page_obj.number, on_each_side=2, on_ends=1))
    all_events = AuditLog.objects.all()
    params = request.GET.copy(); params.pop('page',None)
    return render(request,'audit/audit_list.html',dict(page_obj=page_obj,page_range=page_range,page_ellipsis=paginator.ELLIPSIS,f=f,query=params.urlencode(),actions=AuditLog.Action.choices,statuses=AuditLog.Status.choices,total=all_events.count(),connections=all_events.filter(action='login').count(),changes=all_events.filter(action__in=['create','update','role','activate','deactivate','password']).count(),alerts=all_events.exclude(status='success').count()))

@administrator_required
@require_GET
def audit_detail(request,pk):
    return render(request,'audit/audit_detail.html',{'event':get_object_or_404(AuditLog,pk=pk)})

def csv_safe(value):
    s = str(value or '')
    return "'"+s if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')) else s

@administrator_required
@require_GET
def audit_export(request):
    qs,_ = filtered(request)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="journal_audit.csv"'
    response.write('\ufeff')
    writer = csv.writer(response,delimiter=';')
    writer.writerow(['Date et heure','Auteur','Module','Action','Cible','Résultat','Description'])
    for e in qs.iterator():
        writer.writerow([csv_safe(v) for v in [timezone.localtime(e.created_at).strftime('%Y-%m-%d %H:%M:%S'),e.actor_username,e.module,e.get_action_display(),e.target_label,e.get_status_display(),e.description]])
    record(request,'export',module='Journal d’audit')
    return response
