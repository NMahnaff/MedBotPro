import os
from dotenv import load_dotenv
from services.email_service import send_password_reset_email

load_dotenv()

# We will test sending an email to the from email address to see if it works
to_email = os.getenv("SENDGRID_FROM_EMAIL")
print(f"Testing SendGrid to {to_email}")

result = send_password_reset_email(to_email, "123456")
print("Result:", result)
