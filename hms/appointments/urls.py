from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    
    # Doctor Scheduling Routes
    path('doctor/dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('doctor/edit-profile/', views.doctor_edit_profile, name='doctor_edit_profile'),
    path('doctor/slot/delete/<int:slot_id>/', views.delete_slot_action, name='delete_slot'),
    
    # Patient Scheduling Routes
    path('patient/dashboard/', views.patient_dashboard, name='patient_dashboard'),
    path('patient/book/<int:slot_id>/', views.book_appointment_action, name='book_appointment'),
    path('patient/history/', views.booking_history, name='booking_history'),
    
    # Booking Operations
    path('booking/cancel/<int:booking_id>/', views.cancel_booking_action, name='cancel_booking'),
    
    # Google Calendar OAuth2 Flow Routes
    path('calendar/connect/', views.connect_google_calendar, name='connect_google_calendar'),
    path('calendar/oauth2callback/', views.google_calendar_callback, name='google_calendar_callback'),
]
