from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError
import datetime

class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        DOCTOR = 'DOCTOR', 'Doctor'
        PATIENT = 'PATIENT', 'Patient'
        
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.PATIENT,
        help_text="Role of the user in the system"
    )
    email = models.EmailField(unique=True, help_text="Required. Unique email address.")

    def is_doctor(self):
        return self.role == self.Role.DOCTOR

    def is_patient(self):
        return self.role == self.Role.PATIENT

    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"


class DoctorProfile(models.Model):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='profile',
        limit_choices_to={'role': 'DOCTOR'}
    )
    specialization = models.CharField(max_length=50, blank=True, default='')
    qualification = models.CharField(max_length=100, blank=True, default='')
    experience_years = models.PositiveIntegerField(default=0, validators=[MinValueValidator(0)])
    working_start_time = models.TimeField(default=datetime.time(9, 0))
    working_end_time = models.TimeField(default=datetime.time(17, 0))
    cabin_number = models.CharField(max_length=30, blank=True, default='')
    hospital_name = models.CharField(max_length=100, blank=True, default='HealthAxis Hospital')
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0.00, validators=[MinValueValidator(0.00)])
    bio = models.TextField(blank=True, default='')
    profile_image = models.ImageField(upload_to='doctor_profiles/', blank=True, null=True)

    def clean(self):
        super().clean()
        if self.working_start_time and self.working_end_time:
            if self.working_start_time >= self.working_end_time:
                raise ValidationError("Working end time must be strictly after working start time.")
        if self.experience_years < 0:
            raise ValidationError("Experience years cannot be negative.")
        if self.consultation_fee < 0:
            raise ValidationError("Consultation fee cannot be negative.")

    def __str__(self):
        return f"Dr. {self.user.get_full_name() or self.user.username} - {self.specialization or 'General'}"


@receiver(post_save, sender=CustomUser)
def create_or_save_doctor_profile(sender, instance, created, **kwargs):
    """
    Auto-creates DoctorProfile once a Doctor registers.
    """
    if instance.role == CustomUser.Role.DOCTOR:
        DoctorProfile.objects.get_or_create(user=instance)


