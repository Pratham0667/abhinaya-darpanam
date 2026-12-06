from app import create_app
from getpass import getpass

app = create_app()
client = app.test_client()

email = input("Enter your test email: ").strip()
password = getpass("Enter a new password (hidden): ")
full_name = input("Enter your name: ").strip()

response = client.post(
    "/api/auth/register",
    json={
        "email": email,
        "password": password,
        "full_name": full_name
    }
)

data = response.get_json() or {}

print("\nHTTP:", response.status_code)
print("Status:", data.get("status"))
print("Message:", data.get("message"))

if data.get("status") == "success":
    print("An access token was returned.")
elif data.get("status") == "confirmation_required":
    print("Email confirmation is required.")
