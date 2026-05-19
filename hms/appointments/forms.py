from django import forms
from django.utils import timezone
from .models import DoctorAvailability
import datetime

class AvailabilityForm(forms.ModelForm):
    date = forms.DateField(
        widget=forms.DateInput(
            attrs={
                'class': 'form-control',
                'type': 'date',
                'min': datetime.date.today().isoformat()
            }
        ),
        label="Working Date"
    )
    working_start_time = forms.TimeField(
        widget=forms.TimeInput(
            attrs={
                'class': 'form-control',
                'type': 'time',
            }
        ),
        label="Working Start Time"
    )
    working_end_time = forms.TimeField(
        widget=forms.TimeInput(
            attrs={
                'class': 'form-control',
                'type': 'time',
            }
        ),
        label="Working End Time"
    )

    class Meta:
        model = DoctorAvailability
        fields = ['date', 'working_start_time', 'working_end_time']

    def clean(self):
        cleaned_data = super().clean()
        date = cleaned_data.get('date')
        start_time = cleaned_data.get('working_start_time')
        end_time = cleaned_data.get('working_end_time')

        if date and start_time and end_time:
            if start_time >= end_time:
                self.add_error('working_end_time', "End time must be strictly after start time.")
                
            # If the date is today, ensure start_time is in the future
            if date == datetime.date.today():
                now_time = timezone.localtime().time()
                if start_time < now_time:
                    self.add_error('working_start_time', "Cannot create availability blocks in the past.")

        return cleaned_data
