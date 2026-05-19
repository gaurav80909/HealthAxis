from django.contrib import messages
from django.shortcuts import redirect
from functools import wraps

def doctor_required(view_func):
    """
    Decorator for views that checks if the user is logged in and is a doctor.
    Redirects unauthorized users to their correct dashboards depending on their roles.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in to access this page.")
            return redirect('login')
        
        if not request.user.is_doctor():
            messages.error(request, "Access denied. This page is reserved for doctors only.")
            if request.user.is_patient():
                return redirect('patient_dashboard')
            elif request.user.is_admin():
                return redirect('/admin/')
            return redirect('home')
            
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def patient_required(view_func):
    """
    Decorator for views that checks if the user is logged in and is a patient.
    Redirects unauthorized users to their correct dashboards depending on their roles.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in to access this page.")
            return redirect('login')
            
        if not request.user.is_patient():
            messages.error(request, "Access denied. This page is reserved for patients only.")
            if request.user.is_doctor():
                return redirect('doctor_dashboard')
            elif request.user.is_admin():
                return redirect('/admin/')
            return redirect('home')
            
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def admin_required(view_func):
    """
    Decorator for views that checks if the user is logged in and is an administrator.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, "Please log in to access this page.")
            return redirect('login')
            
        if not request.user.is_admin():
            messages.error(request, "Access denied. This page is reserved for administrators only.")
            if request.user.is_doctor():
                return redirect('doctor_dashboard')
            elif request.user.is_patient():
                return redirect('patient_dashboard')
            return redirect('home')
            
        return view_func(request, *args, **kwargs)
    return _wrapped_view
