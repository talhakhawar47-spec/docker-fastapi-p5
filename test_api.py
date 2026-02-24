import urllib.request
import urllib.parse
import json

BASE_URL = "http://localhost:8000"

def request(path, method="GET", data=None, headers=None):
    url = f"{BASE_URL}{path}"
    if headers is None:
        headers = {}
    
    req_data = None
    if data:
        req_data = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    
    req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            return response.getcode(), json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        print(f"HTTP Error {e.code}: {body}")
        try:
            return e.code, json.loads(body)
        except:
            return e.code, body
    except Exception as e:
        print(f"General Error: {str(e)}")
        return 0, str(e)

def test_api():
    print("--- Starting API Verification (urllib) ---")
    
    # 1. Signup
    print("\n1. Testing Signup...")
    signup_data = {
        "name": "testuser_urllib",
        "email": "urllib@example.com",
        "password": "securepassword123"
    }
    code, resp = request("/signup", "POST", signup_data)
    print(f"Status: {code}")
    print(f"Response: {resp}")
    
    if code not in [201, 400]:
        print("Signup failed.")
        return

    # 2. Login
    print("\n2. Testing Login...")
    login_data = {
        "username": "testuser_urllib",
        "password": "securepassword123"
    }
    code, resp = request("/login", "POST", login_data)
    print(f"Status: {code}")
    print(f"Response: {resp}")
    
    if code != 200:
        print("Login failed.")
        return
    
    token = resp["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Get Current User
    print("\n3. Testing /users/me (Protected)...")
    code, resp = request("/users/me", "GET", headers=headers)
    print(f"Status: {code}")
    print(f"Response: {resp}")

    # 4. Create Book
    print("\n4. Testing POST /books/ (Protected)...")
    book_data = {
        "title": "Foundation",
        "author": "Isaac Asimov",
        "description": "A galactic empire falls and a new one is built.",
        "published_year": 1951,
        "genre": "Sci-Fi"
    }
    code, resp = request("/books/", "POST", book_data, headers=headers)
    print(f"Status: {code}")
    print(f"Response: {resp}")

    # 5. List Books
    print("\n5. Testing GET /books/ (Protected)...")
    code, resp = request("/books/", "GET", headers=headers)
    print(f"Status: {code}")
    print(f"Books: {len(resp)} found.")

    print("\n--- Verification Complete ---")

if __name__ == "__main__":
    try:
        test_api()
    except Exception as e:
        import traceback
        print(f"Error during testing: {e}")
        traceback.print_exc()
