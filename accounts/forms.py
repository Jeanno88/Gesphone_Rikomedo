from django import forms
from django.contrib.auth.forms import AuthenticationForm


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Nom d'utilisateur",
        widget=forms.TextInput(attrs={
            "class": "form-control", "placeholder": "Nom d'utilisateur",
            "autofocus": True, "autocomplete": "username",
        }),
    )
    password = forms.CharField(
        label="Mot de passe", strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control", "placeholder": "Mot de passe",
            "autocomplete": "current-password",
        }),
    )


from django.contrib.auth.forms import UserCreationForm
from .models import User


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('last_name', 'first_name', 'email', 'phone', 'username', 'role')
        labels = {'last_name': 'Nom', 'first_name': 'Prénom', 'email': 'Adresse courriel', 'phone': 'Téléphone', 'username': "Nom d’utilisateur", 'role': 'Rôle'}

    def __init__(self, *args, **kwargs):
        self.actor = kwargs.pop('actor')
        super().__init__(*args, **kwargs)
        for name in ('last_name', 'first_name'):
            self.fields[name].required = True
        if not self.actor.is_superuser:
            self.fields['role'].choices = [c for c in User.Role.choices if c[0] != User.Role.ADMINISTRATEUR]
        if self.instance.pk == self.actor.pk or self.instance.is_superuser:
            self.fields['role'].disabled = True


class UserCreateForm(UserCreationForm):
    class Meta(UserEditForm.Meta):
        fields = UserEditForm.Meta.fields + ('is_active',)
        labels = {**UserEditForm.Meta.labels, 'is_active': 'Compte actif'}

    def __init__(self, *args, **kwargs):
        actor = kwargs.pop('actor')
        super().__init__(*args, **kwargs)
        for name in ('last_name', 'first_name'):
            self.fields[name].required = True
        if not actor.is_superuser:
            self.fields['role'].choices = [c for c in User.Role.choices if c[0] != User.Role.ADMINISTRATEUR]
        self.fields['password1'].label = 'Mot de passe'
        self.fields['password2'].label = 'Confirmer le mot de passe'


from django.contrib.auth.forms import SetPasswordForm

class UserResetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['new_password1'].label = 'Nouveau mot de passe'
        self.fields['new_password2'].label = 'Confirmer le nouveau mot de passe'
