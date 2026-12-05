from django import forms
from django.contrib.auth.password_validation import validate_password

from .models import Organisation, User


class LandlordSignupForm(forms.Form):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    organisation_name = forms.CharField(
        max_length=200, label="Business or trading name", help_text="e.g. Murphy Student Lets"
    )
    password = forms.CharField(widget=forms.PasswordInput, min_length=8)

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists. Log in instead.")
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password)
        return password


class OrganisationForm(forms.ModelForm):
    class Meta:
        model = Organisation
        fields = ["name", "contact_email", "contact_phone", "address", "bank_account_name", "iban", "bic"]
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}
        help_texts = {
            "iban": "Shown to tenants with their personal payment reference so rent can be matched automatically.",
        }

    def clean_iban(self):
        iban = self.cleaned_data.get("iban", "").replace(" ", "").upper()
        if iban and not _iban_is_valid(iban):
            raise forms.ValidationError("This IBAN doesn't look right. Check it against your bank details.")
        return iban


def _iban_is_valid(iban: str) -> bool:
    if len(iban) < 15 or len(iban) > 34 or not iban[:2].isalpha() or not iban[2:4].isdigit():
        return False
    rearranged = iban[4:] + iban[:4]
    digits = "".join(str(int(ch, 36)) for ch in rearranged)
    return int(digits) % 97 == 1
