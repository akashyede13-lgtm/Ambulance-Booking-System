import requests

print('Registering...')
r = requests.post('http://127.0.0.1:8000/register', json={'name':'TestUser','email':'testuser@example.com','password':'Secret123'})
print(r.status_code, r.text)
print('Logging in...')
r2 = requests.post('http://127.0.0.1:8000/login', json={'email':'testuser@example.com','password':'Secret123'})
print(r2.status_code, r2.text)
