from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields["is_staff"] = True
        extra_fields["is_superuser"] = True
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """A person who signs in: a landlord (via Membership) and/or a tenant (via tenancies.Tenant)."""

    username = None
    email = models.EmailField("email address", unique=True)
    phone = models.CharField(
        max_length=32, blank=True, help_text="Mobile in international format, e.g. +353851234567"
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.get_full_name() or self.email


class Organisation(models.Model):
    """A landlord business. Everything a landlord manages hangs off one of these."""

    name = models.CharField(max_length=200)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=32, blank=True)
    address = models.TextField(blank=True)
    # Where tenants send rent. Shown in the tenant portal with each tenant's payment reference.
    bank_account_name = models.CharField(max_length=140, blank=True)
    iban = models.CharField("IBAN", max_length=34, blank=True)
    bic = models.CharField("BIC", max_length=11, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def iban_display(self):
        compact = self.iban.replace(" ", "").upper()
        return " ".join(compact[i : i + 4] for i in range(0, len(compact), 4))


class Membership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        MANAGER = "manager", "Manager"
        VIEWER = "viewer", "Viewer (read-only)"

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.OWNER)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["organisation", "user"], name="unique_membership")]

    def __str__(self):
        return f"{self.user} @ {self.organisation} ({self.get_role_display()})"


class TwoFactorDevice(models.Model):
    """An authenticator app (TOTP) registered to a user, plus hashed one-time recovery codes."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="twofactor")
    secret = models.CharField(max_length=64)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    # Last accepted 30-second time step, so a code can't be replayed.
    last_used_step = models.BigIntegerField(default=0)
    recovery_codes = models.JSONField(default=list, blank=True)  # SHA-256 hashes of unused codes
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Two-factor for {self.user}"

    @property
    def is_confirmed(self):
        return self.confirmed_at is not None
