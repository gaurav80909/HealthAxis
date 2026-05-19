from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta

class DoctorAvailability(models.Model):
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='availabilities',
        limit_choices_to={'role': 'DOCTOR'}
    )
    date = models.DateField()
    working_start_time = models.TimeField()
    working_end_time = models.TimeField()

    class Meta:
        ordering = ['date', 'working_start_time']
        verbose_name_plural = 'Doctor Availabilities'
        indexes = [
            models.Index(fields=['doctor', 'date']),
        ]

    def clean(self):
        super().clean()
        if not self.working_start_time or not self.working_end_time or not self.date:
            return

        if self.working_start_time >= self.working_end_time:
            raise ValidationError("End time must be strictly after start time.")

        # Check overlapping availabilities for the same doctor on the same day
        try:
            doctor = self.doctor
        except Exception:
            return

        overlapping = DoctorAvailability.objects.filter(
            doctor=doctor,
            date=self.date,
            working_start_time__lt=self.working_end_time,
            working_end_time__gt=self.working_start_time
        )
        if self.pk:
            overlapping = overlapping.exclude(pk=self.pk)

        if overlapping.exists():
            raise ValidationError("This working range overlaps with another range on the same date.")

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            self._generate_slots()

    def _generate_slots(self):
        """Automatically splits the availability into 30-minute appointment slots."""
        start_datetime = timezone.make_aware(timezone.datetime.combine(self.date, self.working_start_time))
        end_datetime = timezone.make_aware(timezone.datetime.combine(self.date, self.working_end_time))
        
        current_time = start_datetime
        slot_duration = timedelta(minutes=30)
        
        slots_to_create = []
        while current_time + slot_duration <= end_datetime:
            slot_end = current_time + slot_duration
            slots_to_create.append(
                AppointmentSlot(
                    availability=self,
                    slot_start_time=current_time,
                    slot_end_time=slot_end
                )
            )
            current_time = slot_end
            
        if slots_to_create:
            AppointmentSlot.objects.bulk_create(slots_to_create)

    def __str__(self):
        return f"Dr. {self.doctor.get_full_name() or self.doctor.username}: {self.date} ({self.working_start_time.strftime('%H:%M')} - {self.working_end_time.strftime('%H:%M')})"


class AppointmentSlot(models.Model):
    availability = models.ForeignKey(
        DoctorAvailability,
        on_delete=models.CASCADE,
        related_name='slots'
    )
    slot_start_time = models.DateTimeField()
    slot_end_time = models.DateTimeField()
    is_booked = models.BooleanField(default=False)

    class Meta:
        ordering = ['slot_start_time']
        indexes = [
            models.Index(fields=['is_booked', 'slot_start_time']),
        ]

    def __str__(self):
        local_start = timezone.localtime(self.slot_start_time)
        local_end = timezone.localtime(self.slot_end_time)
        return f"{local_start.strftime('%I:%M %p')} - {local_end.strftime('%I:%M %p')}"


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookings',
        limit_choices_to={'role': 'PATIENT'}
    )
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='doctor_bookings',
        limit_choices_to={'role': 'DOCTOR'}
    )
    slot = models.OneToOneField(
        AppointmentSlot,
        on_delete=models.PROTECT,
        related_name='booking'
    )
    booking_status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.CONFIRMED
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def clean(self):
        super().clean()
        if not self.slot:
            return

        if self.slot.availability.doctor != self.doctor:
            raise ValidationError("The selected slot does not belong to this doctor.")

        if self.slot.slot_start_time < timezone.now():
            raise ValidationError("Cannot book an appointment slot in the past.")

    def __str__(self):
        local_start = timezone.localtime(self.slot.slot_start_time)
        return f"Booking {self.id}: {self.patient.get_full_name() or self.patient.username} with Dr. {self.doctor.get_full_name() or self.doctor.username} on {local_start.strftime('%Y-%m-%d %I:%M %p')}"
