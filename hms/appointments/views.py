import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Q
from google_auth_oauthlib.flow import Flow

from accounts.decorators import doctor_required, patient_required
from accounts.models import CustomUser, DoctorProfile
from accounts.forms import DoctorProfileForm, DoctorUserUpdateForm
from .models import DoctorAvailability, AppointmentSlot, Booking
from .forms import AvailabilityForm
from utils.calendar_helper import create_google_calendar_event
from utils.email_helper import trigger_email_notification

def home(request):
    return render(request, 'home.html')

@login_required
@doctor_required
def doctor_dashboard(request):
    doctor = request.user
    profile, created = DoctorProfile.objects.get_or_create(user=doctor)
    
    if request.method == 'POST':
        if 'create_slot' in request.POST:
            slot_instance = DoctorAvailability(doctor=doctor)
            form = AvailabilityForm(request.POST, instance=slot_instance)
            if form.is_valid():
                availability = form.save(commit=False)
                try:
                    availability.clean()
                    availability.save()  # This triggers _generate_slots
                    messages.success(request, f"Availability blocks and slots created for {availability.date}.")
                    return redirect('doctor_dashboard')
                except ValidationError as e:
                    error_msg = e.messages[0] if hasattr(e, 'messages') else str(e)
                    messages.error(request, f"Validation Error: {error_msg}")
                except Exception as e:
                    messages.error(request, f"Error saving availability: {e}")
            else:
                messages.error(request, "Failed to create availability. Please correct the errors.")
        else:
            form = AvailabilityForm()
    else:
        form = AvailabilityForm()

    now = timezone.now()
    
    # Show active slots generated for the doctor
    all_slots = AppointmentSlot.objects.filter(availability__doctor=doctor).order_by('slot_start_time')
    
    upcoming_bookings = Booking.objects.filter(
        doctor=doctor, 
        booking_status=Booking.Status.CONFIRMED,
        slot__slot_start_time__gte=now
    ).select_related('patient', 'slot').order_by('slot__slot_start_time')

    total_slots = all_slots.count()
    booked_slots = all_slots.filter(is_booked=True).count()
    available_slots = total_slots - booked_slots
    cancelled_bookings = Booking.objects.filter(doctor=doctor, booking_status=Booking.Status.CANCELLED).count()

    token_path = os.path.join(settings.BASE_DIR, 'token.json')
    has_calendar_token = os.path.exists(token_path)

    context = {
        'form': form,
        'profile': profile,
        'all_slots': all_slots,
        'upcoming_bookings': upcoming_bookings,
        'total_slots': total_slots,
        'booked_slots': booked_slots,
        'available_slots': available_slots,
        'cancelled_bookings': cancelled_bookings,
        'has_calendar_token': has_calendar_token,
    }
    return render(request, 'appointments/doctor_dashboard.html', context)


@login_required
@doctor_required
def doctor_edit_profile(request):
    doctor = request.user
    profile, created = DoctorProfile.objects.get_or_create(user=doctor)
    
    if request.method == 'POST':
        user_form = DoctorUserUpdateForm(request.POST, instance=doctor)
        profile_form = DoctorProfileForm(request.POST, request.FILES, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your professional profile has been updated successfully!")
            return redirect('doctor_edit_profile')
        else:
            messages.error(request, "Failed to update profile. Please verify your details.")
    else:
        user_form = DoctorUserUpdateForm(instance=doctor)
        profile_form = DoctorProfileForm(instance=profile)
        
    token_path = os.path.join(settings.BASE_DIR, 'token.json')
    has_calendar_token = os.path.exists(token_path)
    
    context = {
        'profile': profile,
        'user_form': user_form,
        'profile_form': profile_form,
        'has_calendar_token': has_calendar_token,
    }
    return render(request, 'appointments/doctor_edit_profile.html', context)


@login_required
@doctor_required
def delete_slot_action(request, slot_id):
    """
    Deletes an individual AppointmentSlot.
    """
    slot = get_object_or_404(AppointmentSlot, pk=slot_id, availability__doctor=request.user)
    
    if slot.is_booked:
        messages.error(request, "Cannot delete this slot because it has already been booked by a patient.")
    else:
        slot.delete()
        messages.success(request, "Appointment slot has been deleted successfully.")
        
    return redirect('doctor_dashboard')


@login_required
@patient_required
def patient_dashboard(request):
    patient = request.user
    now = timezone.now()
    
    doctors = CustomUser.objects.filter(role=CustomUser.Role.DOCTOR, is_active=True).select_related('profile')
    
    q = request.GET.get('q', '').strip()
    if q:
        doctors = doctors.filter(
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q) |
            Q(username__icontains=q) |
            Q(profile__hospital_name__icontains=q)
        )
        
    specialization = request.GET.get('specialization', '').strip()
    if specialization:
        doctors = doctors.filter(profile__specialization=specialization)
        
    specializations = DoctorProfile.objects.exclude(specialization='').values_list('specialization', flat=True).distinct()
    
    selected_doctor_id = request.GET.get('doctor_id')
    available_slots = AppointmentSlot.objects.filter(
        is_booked=False,
        slot_start_time__gt=now
    ).select_related('availability__doctor').order_by('slot_start_time')
    
    if selected_doctor_id:
        available_slots = available_slots.filter(availability__doctor_id=selected_doctor_id)
        selected_doctor = get_object_or_404(CustomUser, pk=selected_doctor_id, role=CustomUser.Role.DOCTOR)
    else:
        selected_doctor = None

    # Check if patient already has an active future appointment
    active_booking = Booking.objects.filter(
        patient=patient,
        booking_status=Booking.Status.CONFIRMED,
        slot__slot_start_time__gte=now
    ).select_related('doctor', 'slot').first()

    context = {
        'doctors': doctors,
        'available_slots': available_slots,
        'selected_doctor': selected_doctor,
        'specializations': specializations,
        'selected_specialization': specialization,
        'search_query': q,
        'active_booking': active_booking,
    }
    return render(request, 'appointments/patient_dashboard.html', context)


@login_required
@patient_required
def book_appointment_action(request, slot_id):
    if request.method == 'POST':
        try:
            booking = None
            slot_data = None
            
            # 1. Enforce STRICT Business Rule: 1 Active Booking Per Patient
            existing_booking = Booking.objects.filter(
                patient=request.user,
                booking_status=Booking.Status.CONFIRMED,
                slot__slot_start_time__gte=timezone.now()
            ).exists()
            
            if existing_booking:
                messages.error(request, "You already have a confirmed appointment. Please cancel your existing appointment before booking another slot.")
                return redirect('patient_dashboard')
            
            with transaction.atomic():
                slot = AppointmentSlot.objects.select_for_update().get(pk=slot_id)
                
                if slot.is_booked:
                    messages.error(request, "This appointment slot has already been booked. Please choose another slot.")
                    return redirect('patient_dashboard')
                    
                if slot.slot_start_time < timezone.now():
                    messages.error(request, "Cannot book an appointment slot in the past.")
                    return redirect('patient_dashboard')
                
                slot.is_booked = True
                slot.save()
                
                booking = Booking.objects.create(
                    patient=request.user,
                    doctor=slot.availability.doctor,
                    slot=slot,
                    booking_status=Booking.Status.CONFIRMED
                )
                
                slot_data = {
                    "patient_email": request.user.email,
                    "patient_name": request.user.get_full_name() or request.user.username,
                    "doctor_name": slot.availability.doctor.get_full_name() or slot.availability.doctor.username,
                    "doctor_email": slot.availability.doctor.email,
                    "start_time": slot.slot_start_time,
                    "end_time": slot.slot_end_time
                }
            
            calendar_link = None
            if booking and slot_data:
                try:
                    event_data = create_google_calendar_event(booking)
                    if event_data and 'htmlLink' in event_data:
                        calendar_link = event_data['htmlLink']
                except Exception as e:
                    print(f"Failed to create Google Calendar event: {e}")
                
                try:
                    local_start = timezone.localtime(slot_data["start_time"])
                    trigger_email_notification(
                        trigger_type="BOOKING_CONFIRMATION",
                        recipient_email=slot_data["patient_email"],
                        data={
                            "patient_name": slot_data["patient_name"],
                            "doctor_name": slot_data["doctor_name"],
                            "date": local_start.strftime("%Y-%m-%d"),
                            "time": local_start.strftime("%I:%M %p"),
                            "calendar_link": calendar_link or ""
                        }
                    )
                except Exception as e:
                    print(f"Failed to send booking email notification: {e}")

            messages.success(request, f"Appointment successfully booked with Dr. {slot_data['doctor_name']} on {timezone.localtime(slot_data['start_time']).strftime('%B %d, %Y at %I:%M %p')}!")
            
        except AppointmentSlot.DoesNotExist:
            messages.error(request, "The selected availability slot does not exist.")
        except Exception as e:
            messages.error(request, f"An unexpected error occurred during booking: {e}")
            
        return redirect('booking_history')
        
    return redirect('patient_dashboard')


@login_required
@patient_required
def booking_history(request):
    bookings = Booking.objects.filter(patient=request.user).select_related('doctor', 'slot').order_by('-created_at')
    return render(request, 'appointments/booking_history.html', {'bookings': bookings})


@login_required
def connect_google_calendar(request):
    if not request.user.is_doctor:
        messages.error(request, "Only doctors can authorize Google Calendar directly from the dashboard.")
        return redirect('home')

    os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

    credentials_path = os.path.join(settings.BASE_DIR, 'credentials.json')
    if not os.path.exists(credentials_path):
        messages.error(request, "Google Calendar credentials.json is missing from the server.")
        return redirect('doctor_edit_profile')

    redirect_uri = "http://127.0.0.1:8000/calendar/oauth2callback/"
    
    flow = Flow.from_client_secrets_file(
        credentials_path,
        scopes=['https://www.googleapis.com/auth/calendar.events'],
        redirect_uri=redirect_uri
    )
    
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent'
    )
    
    request.session['state'] = state
    # Save the PKCE code verifier generated by the flow
    if hasattr(flow, 'code_verifier'):
        request.session['code_verifier'] = flow.code_verifier
        
    return redirect(authorization_url)


@login_required
def google_calendar_callback(request):
    state = request.session.get('state')
    
    if not state:
        messages.error(request, "Missing state in session.")
        return redirect('home')

    os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

    credentials_path = os.path.join(settings.BASE_DIR, 'credentials.json')
    redirect_uri = "http://127.0.0.1:8000/calendar/oauth2callback/"
    
    flow = Flow.from_client_secrets_file(
        credentials_path,
        scopes=['https://www.googleapis.com/auth/calendar.events'],
        state=state,
        redirect_uri=redirect_uri
    )
    
    try:
        # Restore the PKCE code verifier if it exists
        code_verifier = request.session.get('code_verifier')
        if code_verifier:
            flow.code_verifier = code_verifier
            
        authorization_response = request.build_absolute_uri()
        flow.fetch_token(authorization_response=authorization_response)
        credentials = flow.credentials
        
        token_path = os.path.join(settings.BASE_DIR, 'token.json')
        with open(token_path, 'w') as token_file:
            token_file.write(credentials.to_json())
            
        messages.success(request, "Successfully connected to Google Calendar!")
    except Exception as e:
        messages.error(request, f"Failed to connect to Google Calendar: {str(e)}")
        
    return redirect('doctor_edit_profile')

@login_required
def cancel_booking_action(request, booking_id):
    """
    Allows a patient or doctor to cancel a confirmed booking.
    Releases the appointment slot back to the public pool.
    """
    # Find the booking and ensure the user owns it or is the doctor
    booking = get_object_or_404(Booking, pk=booking_id)
    
    if request.user != booking.patient and request.user != booking.doctor:
        messages.error(request, "You do not have permission to cancel this booking.")
        if request.user.is_doctor():
            return redirect('doctor_dashboard')
        return redirect('patient_dashboard')
        
    if booking.booking_status == Booking.Status.CANCELLED:
        messages.info(request, "This booking is already cancelled.")
    else:
        with transaction.atomic():
            booking.booking_status = Booking.Status.CANCELLED
            booking.save()
            
            # Release the slot back to the public
            slot = booking.slot
            slot.is_booked = False
            slot.save()
            
        messages.success(request, "Appointment successfully cancelled. The slot has been released.")
        
    if request.user.is_doctor():
        return redirect('doctor_dashboard')
    return redirect('booking_history')

