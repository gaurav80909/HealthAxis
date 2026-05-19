import os
import requests
from django.conf import settings

def trigger_email_notification(trigger_type, recipient_email, data):
    """
    Sends an HTTP POST request to the local Serverless offline service
    to trigger an email notification.
    
    :param trigger_type: 'SIGNUP_WELCOME' or 'BOOKING_CONFIRMATION'
    :param recipient_email: Email address of the recipient
    :param data: Dictionary containing template context variables (e.g. name, date, doctor)
    """
    email_service_url = os.getenv('EMAIL_SERVICE_URL', 'http://localhost:3000/dev/send-email')
    
    payload = {
        "trigger": trigger_type,
        "recipient_email": recipient_email,
        "data": data
    }
    
    try:
        # We set a short timeout (2s) so the user doesn't wait indefinitely 
        # if the email microservice is not online.
        response = requests.post(email_service_url, json=payload, timeout=2.0)
        if response.status_code == 200:
            print(f"Email triggered successfully via serverless: {trigger_type} to {recipient_email}")
            return True
        else:
            print(f"Serverless email service returned status {response.status_code}: {response.text}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"Failed to connect to serverless email microservice: {e}")
        return False
