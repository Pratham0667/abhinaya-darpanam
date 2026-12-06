from app import create_app
from getpass import getpass

app = create_app()
client = app.test_client()

email = input("Registered email: ").strip()
password = getpass("Password: ")

# 1. Login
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

# 2. Start Learning Mode
response = client.post(
    "/api/practice/sessions",
    json={
        "mode": "learning",
        "target_mudra_id": 1
    },
    headers=headers
)

data = response.get_json() or {}

print("\n2. START LEARNING SESSION")
print("HTTP:", response.status_code)
print("Response:", data)

if response.status_code != 201:
    raise SystemExit("Learning session creation failed.")

session_id = data["session"]["id"]

# 3. Complete Learning Mode session
completed = client.patch(
    f"/api/practice/sessions/{session_id}/complete",
    headers=headers
)

completed_data = completed.get_json() or {}

print("\n3. COMPLETE LEARNING SESSION")
print("HTTP:", completed.status_code)
print("Response:", completed_data)

