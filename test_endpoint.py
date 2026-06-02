import requests
import os

# Create test files
os.makedirs('data', exist_ok=True)
with open('data/test.txt', 'w') as f:
    f.write("Python Developer with 5 years experience\nSkills: Python, SQL, Azure")

# Test endpoint
with open('data/test.txt', 'rb') as cv_file, open('data/test.txt', 'rb') as jd_file:
    files = {'cv': cv_file, 'jd': jd_file}
    response = requests.post('http://127.0.0.1:8000/analyze', files=files)
    print("Status:", response.status_code)
    print("Response:")
    print(response.text)
