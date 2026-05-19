import os
import django

# Setup Django Environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hms.settings')
django.setup()

from accounts.models import CustomUser

def seed_users():
    print("Seeding database with demo users...")
    
    # 1. Seed Demo Doctor
    doctor, created = CustomUser.objects.get_or_create(
        username='doctor1',
        defaults={
            'email': 'doctor1@example.com',
            'first_name': 'Elizabeth',
            'last_name': 'Blackwell',
            'role': CustomUser.Role.DOCTOR,
            'is_active': True
        }
    )
    if created:
        doctor.set_password('password123')
        doctor.save()
        print("Demo Doctor account created! (Username: doctor1, Password: password123)")
    else:
        print("Demo Doctor account already exists.")
        
    # 2. Seed Demo Patient
    patient, created = CustomUser.objects.get_or_create(
        username='patient1',
        defaults={
            'email': 'patient1@example.com',
            'first_name': 'John',
            'last_name': 'Doe',
            'role': CustomUser.Role.PATIENT,
            'is_active': True
        }
    )
    if created:
        patient.set_password('password123')
        patient.save()
        print("Demo Patient account created! (Username: patient1, Password: password123)")
    else:
        print("Demo Patient account already exists.")
        
    # 3. Seed Demo Superuser Admin
    admin, created = CustomUser.objects.get_or_create(
        username='admin',
        defaults={
            'email': 'admin@example.com',
            'first_name': 'System',
            'last_name': 'Admin',
            'role': CustomUser.Role.ADMIN,
            'is_staff': True,
            'is_superuser': True,
            'is_active': True
        }
    )
    if created:
        admin.set_password('password123')
        admin.save()
        print("Demo Superuser Admin account created! (Username: admin, Password: password123)")
    else:
        print("Demo Superuser Admin account already exists.")

if __name__ == '__main__':
    seed_users()
