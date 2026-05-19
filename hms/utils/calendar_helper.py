import os
from django.conf import settings
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/calendar.events']

def get_calendar_service():
    """
    Returns a Google Calendar API service instance if a valid token.json exists.
    Handles token refreshing if expired and a refresh token is present.
    """
    token_path = os.path.join(settings.BASE_DIR, 'token.json')
    creds = None
    
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        except Exception as e:
            print(f"Error loading token.json: {e}")
            return None
        
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                with open(token_path, 'w') as token:
                    token.write(creds.to_json())
                print("Google Calendar OAuth token refreshed successfully.")
            except Exception as e:
                print(f"Failed to refresh Google token: {e}")
                return None
        else:
            print("Google Calendar credentials are not authorized. Run setup or authenticate via web.")
            return None
            
    try:
        service = build('calendar', 'v3', credentials=creds)
        return service
    except Exception as e:
        print(f"Failed to build Google Calendar service: {e}")
        return None

def create_google_calendar_event(booking):
    """
    Creates a Google Calendar event on the primary calendar, inviting both doctor and patient.
    
    :param booking: Booking model instance
    :return: Google Calendar event dictionary or None
    """
    service = get_calendar_service()
    if not service:
        print("Calendar service is not active. Skipping event creation.")
        return None
        
    doctor_name = booking.doctor.get_full_name() or booking.doctor.username
    patient_name = booking.patient.get_full_name() or booking.patient.username
    
    # Format start and end times in ISO format (RFC3339)
    # Using Django timezone local times
    from django.utils import timezone
    local_start = timezone.localtime(booking.slot.slot_start_time)
    local_end = timezone.localtime(booking.slot.slot_end_time)
    
    start_iso = local_start.isoformat()
    end_iso = local_end.isoformat()
    
    date_str = local_start.strftime('%d %B %Y')
    time_str = f"{local_start.strftime('%I:%M %p')} - {local_end.strftime('%I:%M %p')}"
    
    cabin = booking.doctor.profile.cabin_number if hasattr(booking.doctor, 'profile') and booking.doctor.profile.cabin_number else "TBD"
    hospital = booking.doctor.profile.hospital_name if hasattr(booking.doctor, 'profile') and booking.doctor.profile.hospital_name else "HealthAxis Medical Center"
    
    description = (
        f"Appointment Details:\n"
        f"Doctor: Dr. {doctor_name}\n"
        f"Patient: {patient_name}\n"
        f"Date: {date_str}\n"
        f"Time: {time_str}\n"
        f"Cabin: {cabin}\n"
        f"Hospital: {hospital}"
    )
    
    # Configure event body
    event = {
        'summary': f"HealthAxis: Dr. {doctor_name} with {patient_name}",
        'location': hospital,
        'description': description,
        'start': {
            'dateTime': start_iso,
            'timeZone': settings.TIME_ZONE,
        },
        'end': {
            'dateTime': end_iso,
            'timeZone': settings.TIME_ZONE,
        },
        'attendees': [
            {'email': booking.doctor.email, 'displayName': f"Dr. {doctor_name}"},
            {'email': booking.patient.email, 'displayName': patient_name},
        ],
        'reminders': {
            'useDefault': True,
        },
    }
    
    try:
        # sendUpdates='all' sends automated email invitations to the attendees from Google Calendar!
        created_event = service.events().insert(
            calendarId='primary', 
            body=event, 
            sendUpdates='all'
        ).execute()
        print(f"Google Calendar Event created: {created_event.get('htmlLink')}")
        return created_event
    except Exception as e:
        print(f"Error creating Google Calendar event: {e}")
        return None
