from app import create_app
from getpass import getpass

app = create_app()
client = app.test_client()

email = input("Registered email: ").strip()
password = getpass("Password: ")

login = client.post(
    "/api/auth/login",
    json={"email": email, "password": password}
)

login_data = login.get_json() or {}

if login.status_code != 200:
    print("Login failed:", login_data)
    raise SystemExit(1)

token = login_data["access_token"]
headers = {"Authorization": f"Bearer {token}"}

print("\n1. LOGIN SUCCESSFUL")

created = client.post(
    "/api/practice/sessions",
    json={"mode": "free_practice"},
    headers=headers
)

created_data = created.get_json() or {}

print("\n2. CREATE SESSION")
print("HTTP:", created.status_code)
print("Response:", created_data)

if created.status_code != 201:
    raise SystemExit("Session creation failed. No further tests run.")

session_id = created_data["session"]["id"]

history = client.get(
    "/api/practice/sessions",
    headers=headers
)

history_data = history.get_json() or {}

print("\n3. SESSION HISTORY")
print("HTTP:", history.status_code)
print("Number of sessions:", len(history_data.get("sessions", [])))

completed = client.patch(
    f"/api/practice/sessions/{session_id}/complete",
    headers=headers
)

completed_data = completed.get_json() or {}

print("\n4. COMPLETE SESSION")
print("HTTP:", completed.status_code)
print("Response:", completed_data)

