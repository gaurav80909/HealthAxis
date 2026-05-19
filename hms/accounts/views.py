from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.conf import settings
from .forms import DoctorSignupForm, PatientSignupForm
from .models import CustomUser
from utils.email_helper import trigger_email_notification

def doctor_signup_view(request):
    """
    Renders and processes the registration page specifically for Doctors.
    Logs the user in and redirects to the Doctor Dashboard upon success.
    """
    if request.method == 'POST':
        form = DoctorSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            
            # Send welcome email asynchronously via serverless email service
            try:
                trigger_email_notification(
                    trigger_type="SIGNUP_WELCOME",
                    recipient_email=user.email,
                    data={
                        "name": user.get_full_name() or user.username,
                        "role": user.get_role_display()
                    }
                )
            except Exception as e:
                # Log email failure but don't disrupt user flow
                print(f"Failed to trigger welcome email for doctor: {e}")

            messages.success(request, f"Welcome to HealthAxis, Dr. {user.last_name}! Your account has been registered successfully.")
            return redirect('doctor_dashboard')
        else:
            messages.error(request, "Failed to register account. Please correct the errors in the form below.")
    else:
        form = DoctorSignupForm()
    
    return render(request, 'accounts/doctor_signup.html', {'form': form})


def patient_signup_view(request):
    """
    Renders and processes the registration page specifically for Patients.
    Logs the user in and redirects to the Patient Dashboard upon success.
    """
    if request.method == 'POST':

        form = PatientSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            
            # Send welcome email
            try:
                trigger_email_notification(
                    trigger_type="SIGNUP_WELCOME",
                    recipient_email=user.email,
                    data={
                        "name": user.get_full_name() or user.username,
                        "role": user.get_role_display()
                    }
                )
            except Exception as e:
                print(f"Failed to trigger welcome email for patient: {e}")

            messages.success(request, f"Welcome to HealthAxis, {user.first_name}! Your account has been registered successfully.")
            return redirect('patient_dashboard')
        else:
            messages.error(request, "Failed to register account. Please correct the errors in the form below.")
    else:
        form = PatientSignupForm()
    
    return render(request, 'accounts/patient_signup.html', {'form': form})


def login_view(request):
    """
    Shared login view supporting role-based redirections upon authentication.
    Respects ?next= query parameter set by the home page portal buttons.
    - Admins go to /admin/
    - Doctors go to /doctor/dashboard/
    - Patients go to /patient/dashboard/
    """
    if request.user.is_authenticated:
        if request.user.is_admin():
            return redirect('/admin/')
        elif request.user.is_doctor():
            return redirect('doctor_dashboard')
        return redirect('patient_dashboard')

    # Capture ?next= from portal buttons on home page
    next_url = request.GET.get('next') or request.POST.get('next', '')

    if request.method == 'POST':
        # Enable both Username and Email logins by resolving email input to username prior to validation
        post_data = request.POST.copy()
        username_or_email = post_data.get('username', '').strip()
        
        if '@' in username_or_email:
            try:
                user_obj = CustomUser.objects.get(email__iexact=username_or_email)
                post_data['username'] = user_obj.username
            except CustomUser.DoesNotExist:
                pass  # Let AuthenticationForm report the invalid credentials cleanly
                
        form = AuthenticationForm(request, data=post_data)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {user.first_name or user.username}!")
                
                # If a next URL was passed (e.g. from portal sign-in buttons), use it
                # but only allow safe internal redirects
                if next_url and next_url.startswith('/'):
                    return redirect(next_url)
                
                # Fallback: role-based redirection after login
                if user.is_admin():
                    return redirect('/admin/')
                elif user.is_doctor():
                    return redirect('doctor_dashboard')
                elif user.is_patient():
                    return redirect('patient_dashboard')
                else:
                    return redirect('home')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
        
    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})




def logout_view(request):
    """
    Terminates active session and redirects to public landing home page.
    """
    if request.user.is_authenticated:
        name = request.user.first_name or request.user.username
        logout(request)
        messages.info(request, f"Goodbye, {name}! You have been successfully logged out.")
    return redirect('home')
