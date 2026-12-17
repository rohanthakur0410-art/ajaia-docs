from django import forms
from django.contrib.auth.models import User

from .models import Share


class LoginForm(forms.Form):
    username = forms.CharField(
        label="Username",
        max_length=150,
        widget=forms.TextInput(attrs={"autofocus": True, "autocomplete": "username"}),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )


class ShareForm(forms.Form):
    identifier = forms.CharField(
        label="Person",
        max_length=150,
        widget=forms.TextInput(
            attrs={"placeholder": "Username or email", "autocomplete": "off"}
        ),
    )
    permission = forms.ChoiceField(
        label="Access",
        choices=Share.PERMISSIONS,
        initial=Share.VIEW,
        widget=forms.Select(),
    )

    def __init__(self, *args, document=None, actor=None, **kwargs):
        self.document = document
        self.actor = actor
        super().__init__(*args, **kwargs)

    def clean_identifier(self):
        value = (self.cleaned_data["identifier"] or "").strip()
        if not value:
            raise forms.ValidationError("Enter a username or email address.")
        query = User.objects.filter(username__iexact=value)
        if not query.exists():
            query = User.objects.filter(email__iexact=value)
        matches = list(query.order_by("id")[:2])
        if not matches:
            raise forms.ValidationError("No account matches that username or email.")
        if len(matches) > 1:
            raise forms.ValidationError("More than one account matches. Use the username.")
        self.person = matches[0]
        if self.document is not None:
            if self.person == self.document.owner:
                raise forms.ValidationError("The owner already has full access.")
            if self.person == self.actor:
                raise forms.ValidationError("You already have access to this document.")
            if Share.objects.filter(document=self.document, user=self.person).exists():
                raise forms.ValidationError(f"{self.person.username} already has access.")
        return value
