from django.contrib import admin
from .models import DoctorAvailability, AppointmentSlot, Booking

@admin.register(DoctorAvailability)
class DoctorAvailabilityAdmin(admin.ModelAdmin):
    list_display = ['id', 'doctor', 'date', 'working_start_time', 'working_end_time']
    list_filter = ['doctor', 'date']
    search_fields = ['doctor__username', 'doctor__email', 'doctor__first_name', 'doctor__last_name']
    date_hierarchy = 'date'

@admin.register(AppointmentSlot)
class AppointmentSlotAdmin(admin.ModelAdmin):
    list_display = ['id', 'get_doctor', 'slot_start_time', 'slot_end_time', 'is_booked']
    list_filter = ['is_booked', 'availability__doctor']
    date_hierarchy = 'slot_start_time'

    def get_doctor(self, obj):
        return obj.availability.doctor
    get_doctor.short_description = 'Doctor'

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['id', 'patient', 'doctor', 'get_slot_time', 'booking_status', 'created_at']
    list_filter = ['booking_status', 'doctor', 'patient']
    search_fields = [
        'patient__username', 'patient__email', 'patient__first_name', 'patient__last_name',
        'doctor__username', 'doctor__email', 'doctor__first_name', 'doctor__last_name'
    ]
    date_hierarchy = 'created_at'

    def get_slot_time(self, obj):
        return obj.slot.slot_start_time
    get_slot_time.short_description = 'Slot Time'
