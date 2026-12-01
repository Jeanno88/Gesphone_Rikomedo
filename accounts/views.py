from audit.services import record
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.core.paginator import Paginator
from django.db.models import Q, Count
from .forms import LoginForm
from .models import User
from .permissions import administrator_required, module_required


class UserLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class UserLogoutView(LogoutView):
    pass


@module_required("dashboard")
def dashboard(request):
    return render(request, "dashboard/index.html")


@administrator_required
def user_list(request):
    users = User.objects.all()
    counts = users.aggregate(total=Count("pk"), active=Count("pk", filter=Q(is_active=True)), inactive=Count("pk", filter=Q(is_active=False)))
    q = request.GET.get("q", "").strip()[:200]
    role = request.GET.get("role", "")
    status = request.GET.get("status", "")
    if role not in User.Role.values:
        role = ""
    if status not in ("active", "inactive"):
        status = ""
    for term in q.split():
        users = users.filter(Q(username__icontains=term) | Q(first_name__icontains=term) | Q(last_name__icontains=term) | Q(email__icontains=term) | Q(phone__icontains=term))
    if role:
        users = users.filter(role=role)
    if status:
        users = users.filter(is_active=(status == "active"))
    page = Paginator(users.order_by("username", "pk"), 10).get_page(request.GET.get("page"))
    return render(request, "accounts/user_list.html", {"counts": counts, "page_obj": page, "page_range": list(page.paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1)), "page_ellipsis": page.paginator.ELLIPSIS, "q": q, "role": role, "status": status, "roles": User.Role.choices})


from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_http_methods
from .forms import UserCreateForm, UserEditForm


@administrator_required
@require_http_methods(['GET', 'POST'])
def user_create(request):
    form = UserCreateForm(request.POST if request.method == 'POST' else None, actor=request.user)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            account = form.save()
            record(request, "create", target=account, new={"role": account.role, "is_active": account.is_active})
        messages.success(request, 'Utilisateur créé avec succès.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'creating': True})


@administrator_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def user_edit(request, pk):
    # Serialize changes to administrator roles.
    list(User.objects.select_for_update().filter(role=User.Role.ADMINISTRATEUR).order_by('pk'))
    account = get_object_or_404(User.objects.select_for_update(), pk=pk)
    if not request.user.is_superuser and (account.is_superuser or account.is_staff or account.role == User.Role.ADMINISTRATEUR):
        raise PermissionDenied
    old_role = account.role
    form = UserEditForm(request.POST if request.method == 'POST' else None, instance=account, actor=request.user)
    if request.method == 'POST' and form.is_valid():
        if old_role == User.Role.ADMINISTRATEUR and account.role != old_role and account.is_active and not User.objects.filter(is_active=True, role=old_role).exclude(pk=pk).exists():
            form.add_error('role', 'Le dernier administrateur actif ne peut pas être rétrogradé.')
        else:
            form.save()
            record(request, "update", target=account, description="Champs modifiés : " + ", ".join(form.changed_data))
            if old_role != account.role:
                record(request, "role", target=account, old={"role": old_role}, new={"role": account.role})
            messages.success(request, 'Utilisateur modifié avec succès.')
            return redirect('accounts:user_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'creating': False, 'account': account})


from .forms import UserResetPasswordForm


def lifecycle_target(request, pk):
    # Same lock order as user_edit, including for concurrent deactivations.
    list(User.objects.select_for_update().filter(role=User.Role.ADMINISTRATEUR).order_by('pk'))
    account = get_object_or_404(User.objects.select_for_update(), pk=pk)
    if account.pk == request.user.pk:
        raise PermissionDenied
    if not request.user.is_superuser and (account.is_superuser or account.is_staff or account.role == User.Role.ADMINISTRATEUR):
        raise PermissionDenied
    return account


@administrator_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def user_status(request, pk, action):
    if action not in ('activate', 'deactivate'):
        from django.http import Http404
        raise Http404
    account = lifecycle_target(request, pk)
    activate = action == 'activate'
    if request.method == 'POST':
        if not activate and account.is_active and account.role == User.Role.ADMINISTRATEUR and not User.objects.filter(role=User.Role.ADMINISTRATEUR, is_active=True).exclude(pk=pk).exists():
            messages.error(request, 'Le dernier administrateur actif ne peut pas être désactivé.')
        elif not activate and account.is_active and account.is_superuser and not User.objects.filter(is_superuser=True, is_active=True).exclude(pk=pk).exists():
            messages.error(request, 'Le dernier superutilisateur actif ne peut pas être désactivé.')
        elif account.is_active != activate:
            account.is_active = activate
            account.save(update_fields=['is_active'])
            record(request, action, target=account, old={'is_active': not activate}, new={'is_active': activate})
            if not activate:
                # Revoke existing database-backed sessions, including after reactivation.
                from django.contrib.sessions.models import Session
                from django.utils import timezone
                for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator():
                    if str(session.get_decoded().get('_auth_user_id')) == str(account.pk):
                        session.delete()
            messages.success(request, 'Compte activé.' if activate else 'Compte désactivé.')
        else:
            messages.info(request, 'Le compte possède déjà ce statut.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_status.html', {'account': account, 'activate': activate})


@administrator_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def user_password_reset(request, pk):
    account = lifecycle_target(request, pk)
    form = UserResetPasswordForm(account, request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        record(request, 'password', target=account)
        messages.success(request, 'Mot de passe réinitialisé avec succès.')
        return redirect('accounts:user_list')
    return render(request, 'accounts/user_password_reset.html', {'account': account, 'form': form})
