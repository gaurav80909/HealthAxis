from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser

class DoctorSignupForm(UserCreationForm):
    """
    Form to register a Doctor. Locks down the role as 'DOCTOR' inside clean/save,
    preventing any possibility of public role escalation.
    """
    first_name = forms.CharField(max_length=30, required=True, label="First Name")
    last_name = forms.CharField(max_length=30, required=True, label="Last Name")
    email = forms.EmailField(required=True, label="Email Address")

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = UserCreationForm.Meta.fields + ('email', 'first_name', 'last_name')

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with that email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email'].lower()
        user.role = CustomUser.Role.DOCTOR
        if commit:
            user.save()
        return user


class PatientSignupForm(UserCreationForm):
    """
    Form to register a Patient. Locks down the role as 'PATIENT' inside clean/save.
    """
    first_name = forms.CharField(max_length=30, required=True, label="First Name")
    last_name = forms.CharField(max_length=30, required=True, label="Last Name")
    email = forms.EmailField(required=True, label="Email Address")

    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = UserCreationForm.Meta.fields + ('email', 'first_name', 'last_name')

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with that email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email'].lower()
        user.role = CustomUser.Role.PATIENT
        if commit:
            user.save()
        return user


from .models import DoctorProfile

class DoctorProfileForm(forms.ModelForm):
    class Meta:
        model = DoctorProfile
        fields = [
            'specialization', 'qualification', 'experience_years',
            'working_start_time', 'working_end_time', 'cabin_number',
            'hospital_name', 'consultation_fee', 'bio', 'profile_image'
        ]
        widgets = {
            'specialization': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Cardiologist'}),
            'qualification': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. MBBS, MD'}),
            'experience_years': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'working_start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'working_end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'cabin_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Cabin 201'}),
            'hospital_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. City Hospital'}),
            'consultation_fee': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'step': '0.01'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Brief professional summary...'}),
            'profile_image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('working_start_time')
        end = cleaned_data.get('working_end_time')
        exp = cleaned_data.get('experience_years')
        fee = cleaned_data.get('consultation_fee')
        spec = cleaned_data.get('specialization')

        if not spec:
            raise forms.ValidationError("Specialization/Medical Field is required.")
        if start and end and start >= end:
            raise forms.ValidationError("Working end time must be strictly after working start time.")
        if exp is not None and exp < 0:
            raise forms.ValidationError("Experience years cannot be negative.")
        if fee is not None and fee < 0:
            raise forms.ValidationError("Consultation fee cannot be negative.")
        return cleaned_data


class DoctorUserUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

