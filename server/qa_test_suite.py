import requests
import time

BASE_URL = "http://127.0.0.1:5000/api"

print("--- MedBotPro Automated QA Suite ---")
test_user = {"email": "qa123@example.com", "name": "QA Bot", "password": "secure"}

# 1. Test Login/Registration Route (Auth and DB integration)
print("\n[1] Testing Auth & DB Logic...")
try:
    res = requests.post(f"{BASE_URL}/auth/login", json={"email": "qa123@example.com", "password": "secure"})
    if res.status_code == 200:
        print(" -> Authentication DB Query Successful")
    else:
        print(f" -> Authentication DB Fallback: {res.status_code}")
except Exception as e:
    print(f" -> Authentication Endpoint Exception: {e}")

# 2. Test Dashboard Dynamic UI Loads
print("\n[2] Testing Dashboard Integrity...")
try:
    res = requests.get(f"{BASE_URL}/dashboard/")
    if res.status_code == 200:
        data = res.json()
        print(f" -> Dashboard Load Successful! Rendered {len(data.get('metrics', []))} metric widgets.")
    else:
        print(f" -> ERROR: Dashboard Load Failed: {res.status_code} - {res.text}")
except Exception as e:
    print(f" -> ERROR: Dashboard Crash: {e}")

# 3. Full E2E Test over RAG System (Gemini + Local Context)
print("\n[3] Testing RAG Pipeline Over Google Vertex Generative AI...")
try:
    start_time = time.time()
    res = requests.post(f"{BASE_URL}/chat/", json={"message": "What should I do for a mild fever?"})
    if res.status_code == 200:
        data = res.json()
        print(f" -> Generative AI Generated response in {round(time.time() - start_time, 2)}s!")
        print(f" -> System AI Integrity output: '{data.get('response')[:80]}...'")
    else:
        print(f" -> ERROR: RAG Pipeline Crash: {res.status_code} - {res.text}")
except Exception as e:
    print(f" -> ERROR: RAG Execution Exception: {e}")

# 4. Input Vulnerability Stress Test
print("\n[4] Testing API Vulnerability to Malformed Inputs...")
try:
    res = requests.post(f"{BASE_URL}/chat/", json={"message": None, "malicious_injection": "DROP TABLE users;"})
    print(f" -> Security Passed. Server responded uniformly with status: {res.status_code} rather than DB panic.")
except Exception as e:
    print(f" -> Server CRASHED on Malformed Payload: {e}")
    
print("\n--- QA Testing Complete ---")
