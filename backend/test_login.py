from app import create_app
from app.middleware.auth_middleware import token_required
from flask import jsonify
from getpass import getpass

app = create_app()
client = app.test_client()

@app.get("/test-protected")
@token_required
def protected_test():
    return jsonify({
        "status": "success",
        "message": "JWT authentication verified.",
        "authenticated": True
    }), 200

email = input("Enter your registered email: ").strip()
password = getpass("Enter your password: ")

login_response = client.post(
    "/api/auth/login",
    json={"email": email, "password": password}
)

login_data = login_response.get_json() or {}

print("\n--- LOGIN RESULT ---")
print("HTTP:", login_response.status_code)
print("Status:", login_data.get("status"))
print("Access token received:", bool(login_data.get("access_token")))

if login_response.status_code == 200 and login_data.get("access_token"):
    token = login_data["access_token"]

    protected_response = client.get(
        "/test-protected",
        headers={"Authorization": f"Bearer {token}"}
    )

    protected_data = protected_response.get_json() or {}

    print("\n--- PROTECTED API RESULT ---")
    print("HTTP:", protected_response.status_code)
    print("Status:", protected_data.get("status"))
    print("Message:", protected_data.get("message"))
    print("Authenticated:", protected_data.get("authenticated"))
else:
    print("\nLogin failed. Protected API test skipped.")
