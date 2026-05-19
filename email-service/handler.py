import os
import json
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

# Load local environment variables from .env
load_dotenv()

def send_email(event, context):
    """
    Serverless local HTTP function to send HTML emails using Gmail SMTP.
    Triggered via POST request by the main Django application.
    """
    # Parse Request Body
    try:
        body = json.loads(event.get('body', '{}'))
    except Exception as e:
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": f"Invalid JSON request body: {str(e)}"})
        }

    trigger = body.get('trigger')
    recipient_email = body.get('recipient_email')
    data = body.get('data', {})

    if not trigger or not recipient_email:
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": "Missing required fields: 'trigger' or 'recipient_email'"})
        }

    # Load SMTP Settings from environment variables
    smtp_user = os.getenv('SMTP_EMAIL')
    smtp_pass = os.getenv('SMTP_PASSWORD')
    email_from = os.getenv('EMAIL_FROM', smtp_user)
    smtp_host = 'smtp.gmail.com'
    smtp_port = 587

    # If credentials are not pre-configured, fall back to console logging
    # This allows a zero-setup local offline demonstration!
    if not smtp_user or not smtp_pass or smtp_user == "your_gmail_username@gmail.com":
        print("\n" + "="*50)
        print(" HEALTHAXIS OFFLINE EMAIL SERVICE - FALLBACK LOGGING MODE ")
        print("="*50)
        print(f"Trigger:         {trigger}")
        print(f"Recipient Email: {recipient_email}")
        print(f"Data:            {json.dumps(data, indent=2)}")
        print("="*50)
        print("Notice: To send real emails, please configure SMTP_EMAIL & SMTP_PASSWORD in email-service/.env")
        print("="*50 + "\n")
        
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
                "message": "Offline Mode: Email processed and printed to service console successfully.",
                "recipient": recipient_email,
                "trigger": trigger,
                "data": data
            })
        }

    # Generate HTML content based on Trigger type
    subject = ""
    html_content = ""

    if trigger == "SIGNUP_WELCOME":
        subject = "Welcome to HealthAxis!"
        name = data.get('name', 'User')
        role = data.get('role', 'Patient')
        
        html_content = f"""
        <html>
            <body style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #1e293b; background-color: #f8fafc; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; padding: 30px; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                    <div style="text-align: center; margin-bottom: 20px;">
                        <h2 style="color: #0b5ed7; margin: 0; font-size: 1.8rem; font-weight: 700;">Health<span style="color: #1e293b;">Axis</span></h2>
                        <p style="color: #64748b; margin-top: 5px; font-size: 0.9rem;">Hospital Management Platform</p>
                    </div>
                    <hr style="border: 0; border-top: 1px solid #cbd5e1; margin-bottom: 25px;">
                    
                    <p>Hello <strong>{name}</strong>,</p>
                    <p>Welcome to HealthAxis! Your medical clinical portal account has been registered and verified successfully.</p>
                    
                    <div style="background-color: #eff6ff; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #0b5ed7;">
                        <p style="margin: 0; font-weight: 600; color: #1e293b;">Account Roles & Access Details:</p>
                        <ul style="margin: 8px 0 0 0; padding-left: 20px; color: #475569;">
                            <li><strong>System Role:</strong> {role}</li>
                            <li><strong>Username:</strong> {name}</li>
                        </ul>
                    </div>
                    
                    <p>You can now log in to the portal to manage your schedule slots or browse availability options.</p>
                    
                    <hr style="border: 0; border-top: 1px solid #cbd5e1; margin: 25px 0;">
                    <div style="text-align: center; color: #94a3b8; font-size: 0.75rem;">
                        <p style="margin: 0;">This email was sent via the HealthAxis Serverless Notification System.</p>
                        <p style="margin: 5px 0 0 0;">Local Offline Development Mode © 2026 HealthAxis.</p>
                    </div>
                </div>
            </body>
        </html>
        """
        
    elif trigger == "BOOKING_CONFIRMATION":
        patient_name = data.get('patient_name', 'Patient')
        doctor_name = data.get('doctor_name', 'Doctor')
        date = data.get('date', 'N/A')
        time = data.get('time', 'N/A')
        calendar_link = data.get('calendar_link', '')
        
        subject = f"Appointment Confirmed: Dr. {doctor_name}"
        
        calendar_btn = ""
        if calendar_link:
            calendar_btn = f"""
            <div style="text-align: center; margin: 25px 0;">
                <a href="{calendar_link}" target="_blank" style="background-color: #0b5ed7; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 30px; font-weight: 600; font-size: 0.9rem; display: inline-block; box-shadow: 0 4px 6px -1px rgba(11, 94, 215, 0.2);">
                    <i style="margin-right: 5px;">📅</i> Add to Google Calendar
                </a>
            </div>
            """
            
        html_content = f"""
        <html>
            <body style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #1e293b; background-color: #f8fafc; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; padding: 30px; border-radius: 12px; border: 1px solid #e2e8f0; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);">
                    <div style="text-align: center; margin-bottom: 20px;">
                        <h2 style="color: #0b5ed7; margin: 0; font-size: 1.8rem; font-weight: 700;">Health<span style="color: #1e293b;">Axis</span></h2>
                        <p style="color: #64748b; margin-top: 5px; font-size: 0.9rem;">Appointment Confirmed</p>
                    </div>
                    <hr style="border: 0; border-top: 1px solid #cbd5e1; margin-bottom: 25px;">
                    
                    <p>Hello <strong>{patient_name}</strong>,</p>
                    <p>Your appointment has been successfully scheduled and booked with <strong>Dr. {doctor_name}</strong>.</p>
                    
                    <div style="background-color: #ecfdf5; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #10b981;">
                        <p style="margin: 0; font-weight: 700; color: #065f46; font-size: 1.05rem;">Booking Confirmation Details:</p>
                        <ul style="margin: 10px 0 0 0; padding-left: 20px; color: #0f766e;">
                            <li style="margin-bottom: 5px;"><strong>Physician Specialist:</strong> Dr. {doctor_name}</li>
                            <li style="margin-bottom: 5px;"><strong>Consultation Date:</strong> {date}</li>
                            <li><strong>Assigned Time Slot:</strong> {time}</li>
                        </ul>
                    </div>
                    
                    {calendar_btn}
                    
                    <p>To cancel or adjust your booking schedules, please log in to your patient dashboard.</p>
                    
                    <hr style="border: 0; border-top: 1px solid #cbd5e1; margin: 25px 0;">
                    <div style="text-align: center; color: #94a3b8; font-size: 0.75rem;">
                        <p style="margin: 0;">This email was sent via the HealthAxis Serverless Notification System.</p>
                        <p style="margin: 5px 0 0 0;">Local Offline Development Mode © 2026 HealthAxis.</p>
                    </div>
                </div>
            </body>
        </html>
        """
    else:
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": f"Unknown trigger category: {trigger}"})
        }

    # Transmit via SMTP
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = email_from
        msg['To'] = recipient_email
        msg.attach(MIMEText(html_content, 'html'))

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(email_from, recipient_email, msg.as_string())

        print(f"SMTP Email sent successfully via serverless-offline to: {recipient_email}")
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json",
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps({
                "message": "Email sent successfully via Gmail SMTP!",
                "recipient": recipient_email,
                "trigger": trigger
            })
        }
    except Exception as e:
        print(f"SMTP Transmission Failure: {e}")
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"error": f"SMTP transmission failed: {str(e)}"})
        }
