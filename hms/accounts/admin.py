from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, DoctorProfile

class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'role', 'first_name', 'last_name', 'is_staff']
    list_filter = ['role', 'is_staff', 'is_superuser', 'is_active']
    
    # Custom dashboard change list template
    change_list_template = 'admin/accounts/custom_change_list.html'
    
    fieldsets = UserAdmin.fieldsets + (
        ('Role Configuration', {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Role Configuration', {
            'classes': ('wide',),
            'fields': ('role', 'email'),
        }),
    )

    def changelist_view(self, request, extra_context=None):
        # Query active system models
        from appointments.models import Availability, Booking
        
        extra_context = extra_context or {}
        
        # 1. Total Registered / Logins (Kitna register hua)
        extra_context['total_patients'] = CustomUser.objects.filter(role='PATIENT').count()
        extra_context['total_doctors'] = CustomUser.objects.filter(role='DOCTOR').count()
        
        # 2. Active Statuses (Kitna active hai)
        extra_context['active_users'] = CustomUser.objects.filter(is_active=True).count()
        extra_context['active_slots'] = Availability.objects.filter(is_booked=False).count()
        
        # 3. Booked / Pending Slots (Kitna booked/confirmed hai)
        extra_context['booked_slots'] = Availability.objects.filter(is_booked=True).count()
        extra_context['total_bookings'] = Booking.objects.count()
        
        return super().changelist_view(request, extra_context=extra_context)

admin.site.register(CustomUser, CustomUserAdmin)

@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'specialization', 'qualification', 'experience_years', 'consultation_fee', 'cabin_number']
    list_filter = ['specialization', 'experience_years']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'specialization', 'qualification']


