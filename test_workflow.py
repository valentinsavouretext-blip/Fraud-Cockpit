import requests
import json

print("Testing the workflow...")
print("=" * 50)

# Test the classify endpoint
url = "http://127.0.0.1:5000/api/order/12345/classify"
print(f"\nCalling: {url}")

try:
    response = requests.post(url)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")
    print(f"Response text: {response.text if 'response' in locals() else 'No response'}")
