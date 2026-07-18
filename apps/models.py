from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db.models.signals import post_save
from django.dispatch import receiver

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Please enter a valid email')
        email = self.normalize_email(email)
        user = self.model(email=email, username=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'Admin')
        return self.create_user(email, password, **extra_fields)

class User(AbstractUser):
    ROLE_CHOICE=(
    ('Admin', 'Admin'),
    ('Doctor', 'Doctor'),
    ('Patient', 'Patient')
    )

    username = models.CharField(max_length=150, unique=True, blank=True, null=True)
    email = models.EmailField(unique=True)
    phone_number = models.IntegerField(unique=True)
    full_name = models.CharField(max_length=150)
    address = models.TextField()
    role = models.CharField(max_length=18, choices=ROLE_CHOICE, default='patient')
    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name', 'phone_number', 'address']

    def __str__(self):
        return f"{self.full_name} ({self.role})"


class Doctor(models.Model):
    name = models.CharField(max_length=150)
    department = models.CharField(max_length=100)
    specialization = models.CharField(max_length=100)
    visiting_fee = models.DecimalField(max_digits=10, decimal_places=2)

    def clean(self):
        if self.visiting_fee < 0:
            raise ValidationError({'visiting_fee': 'Visiting fee cannot be negative.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.specialization}"


class Appointment(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    )

    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='appointments')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='appointments')
    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')

    def clean(self):
        from django.utils import timezone
        if self.appointment_date and self.appointment_date < timezone.localdate():
            raise ValidationError({'appointment_date': 'Appointment date cannot be in the past.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.patient} - {self.doctor} on {self.appointment_date}"


class Bill(models.Model):
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bills')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='bills')
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name='bill')
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    def clean(self):
        if self.discount > self.consultation_fee:
            raise ValidationError({'discount': 'Discount cannot be greater than consultation fee.'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Bill for {self.patient} - {self.total_amount}"


@receiver(post_save, sender=Appointment)
def auto_generate_bill(sender, instance, **kwargs):
    if instance.status == 'Completed' and not hasattr(instance, 'bill'):
        consultation_fee = instance.doctor.visiting_fee
        discount = 0
        Bill.objects.create(
            patient=instance.patient,
            doctor=instance.doctor,
            appointment=instance,
            consultation_fee=consultation_fee,
            discount=discount,
            total_amount=consultation_fee - discount,
        )