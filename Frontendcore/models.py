from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.conf import settings
from adminstration.models import serviceDB as Service
from datetime import date


class CustomUserManager(BaseUserManager):
    def create_user(self, email, name, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, name=name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, name, password, **extra_fields)


class CustomUser(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    def __str__(self):
        return self.email


class registrationdb(models.Model):
    name = models.CharField(max_length=100, null=True, blank=True)
    email = models.EmailField(max_length=100, null=True, blank=True)
    password = models.CharField(max_length=100, null=True, blank=True)

    def __str__(self):
        return self.name or self.email


class Booking(models.Model):
    PENDING = "Pending Payment"
    CONFIRMED = "Confirmed"
    CANCELLED = "Cancelled"
    FAILED = "Payment Failed"
    STATUS_CHOICES = [(PENDING, PENDING), (CONFIRMED, CONFIRMED), (CANCELLED, CANCELLED), (FAILED, FAILED)]

    # A pending booking holds its slot for this long while the customer pays.
    HOLD_MINUTES = 15

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    service = models.ForeignKey('adminstration.serviceDB', on_delete=models.CASCADE)
    pet_name = models.CharField(max_length=100)
    pet_type = models.CharField(max_length=100, null=True, blank=True)
    breed = models.CharField(max_length=100, null=True, blank=True)
    gender = models.CharField(max_length=20, null=True, blank=True)
    age = models.CharField(max_length=20, null=True, blank=True)
    date = models.DateField()
    time_slot = models.CharField(max_length=20)
    status = models.CharField(max_length=20, default=PENDING, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    # Payment
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    razorpay_order_id = models.CharField(max_length=100, blank=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user} - {self.service.servicename} on {self.date} at {self.time_slot}"

    @classmethod
    def hold_cutoff(cls):
        return timezone.now() - timezone.timedelta(minutes=cls.HOLD_MINUTES)

    @classmethod
    def active(cls):
        """Bookings that occupy their slot: confirmed ones, plus pending ones still inside the hold window."""
        return (cls.objects.exclude(status__in=[cls.CANCELLED, cls.FAILED])
                .exclude(status=cls.PENDING, created_at__lt=cls.hold_cutoff()))

    @property
    def is_pending(self):
        return self.status == self.PENDING

    @property
    def is_hold_expired(self):
        return self.is_pending and self.created_at < self.hold_cutoff()

    @property
    def hold_expires_at(self):
        return self.created_at + timezone.timedelta(minutes=self.HOLD_MINUTES)

    @property
    def amount_paise(self):
        return int(self.amount * 100) if self.amount is not None else 0
