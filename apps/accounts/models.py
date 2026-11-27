"""Accounts models for RUPAARI."""
import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from apps.core.models import BaseModel


class UserManager(BaseUserManager):
    """Custom manager for phone-based authentication."""
    def create_user(self, phone: str, password: str = None, **extra_fields):
        if not phone:
            raise ValueError("Phone number is required.")
        phone = phone.strip().replace(" ", "").replace("-", "")
        if not phone.startswith("+"):
            if len(phone) == 10:
                phone = f"+91{phone}"
            else:
                phone = f"+{phone}"

        email = extra_fields.get("email")
        if email:
            extra_fields["email"] = self.normalize_email(email)

        user = self.model(phone=phone, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, phone: str, password: str, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("phone_verified", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(phone=phone, password=password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin, BaseModel):
    """Custom User model with phone as primary login identity.
    
    Adheres to Non-Negotiable Rule 3.
    """
    phone = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
        help_text="E.164 phone number, e.g., +919876543210",
    )
    phone_verified = models.BooleanField(default=False)
    email = models.EmailField(unique=True, null=True, blank=True, db_index=True)
    full_name = models.CharField(max_length=255, blank=True)
    password = models.CharField(max_length=128, null=True, blank=True)
    google_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    
    marketing_consent = models.BooleanField(default=False)
    consent_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        indexes = [
            models.Index(fields=["phone"]),
            models.Index(fields=["email"]),
        ]

    def __str__(self):
        name = self.full_name or self.email or "Customer"
        return f"{name} ({self.phone})"

    @property
    def display_name(self) -> str:
        return self.full_name or self.phone


class UserSession(BaseModel):
    """Tracks active user sessions and refresh tokens for remote termination."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    refresh_token_jti = models.CharField(max_length=255, unique=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    last_activity = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-last_activity"]
        verbose_name = "User Session"
        verbose_name_plural = "User Sessions"

    def __str__(self):
        return f"{self.user.phone} - {self.ip_address} ({self.created_at:%Y-%m-%d})"

