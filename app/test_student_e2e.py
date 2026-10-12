import os
import sys
import io
sys.path.insert(0, 'backend')
from auth_service import create_session_token
from main import app
from database import get_db
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

# Clean up any existing test records to ensure pure test isolation
conn = get_db()
conn.execute("DELETE FROM user_subscriptions WHERE user_id IN ('usr_test_student_99', 'usr_other_hacker_77');")
conn.execute("DELETE FROM users WHERE id IN ('usr_test_student_99', 'usr_other_hacker_77');")
conn.close()

# Create mock student ID card image
img = Image.new('RGB', (450, 260), color=(245, 248, 252))
d = ImageDraw.Draw(img)
d.text((25, 25), "UNIVERSITY OF MADRAS", fill=(0, 32, 96))
d.text((25, 65), "DEPARTMENT OF FINE ARTS & SCULPTURE", fill=(60, 60, 60))
d.text((25, 110), "STUDENT NAME: S. Ramanathan", fill=(10, 10, 10))
d.text((25, 150), "STUDENT ID: MU-FA-2026-904", fill=(10, 10, 10))
d.text((25, 190), "VALIDITY: ACADEMIC YEAR 2026 - 2028", fill=(160, 30, 30))

buf = io.BytesIO()
img.save(buf, format='JPEG')
img_bytes = buf.getvalue()

client = TestClient(app)
user_payload = {
    'id': 'usr_test_student_99',
    'email': 'ramanathan.student@unom.ac.in',
    'full_name': 'S. Ramanathan',
    'role': 'scholar'
}
token = create_session_token(user_payload)
headers = {'Authorization': f'Bearer {token}'}

print("=== TEST 1: Submit Student Application ===")
res = client.post(
    '/api/membership/student-apply',
    data={'institution_name': 'University of Madras'},
    files={'proof_file': ('ramanathan_id.jpg', img_bytes, 'image/jpeg')},
    headers=headers
)
print("Submit Status Code:", res.status_code)
data = res.json()
print("Response Message:", str(data.get('message')).encode('ascii', 'ignore').decode())
print("LLM Extracted Data:", data.get('llm_extracted'))
sub_id = data.get('subscription_id')

print("\n=== TEST 2: Duplicate ID Card Prevention ===")
other_user = {
    'id': 'usr_other_hacker_77',
    'email': 'hacker@different.edu',
    'full_name': 'Duplicate User',
    'role': 'scholar'
}
other_token = create_session_token(other_user)
res_dup = client.post(
    '/api/membership/student-apply',
    data={'institution_name': 'Different University'},
    files={'proof_file': ('stolen_id.jpg', img_bytes, 'image/jpeg')},
    headers={'Authorization': f'Bearer {other_token}'}
)
print("Duplicate ID Status Code (Should be 400):", res_dup.status_code)
print("Duplicate ID Rejection Detail:", res_dup.json().get('detail'))

print("\n=== TEST 2B: Duplicate Email Prevention ===")
# Another account tries to apply using Ramanathan's email
other_user_same_email = {
    'id': 'usr_impersonator_88',
    'email': 'ramanathan.student@unom.ac.in',
    'full_name': 'Impersonator',
    'role': 'scholar'
}
# Different ID bytes
diff_img = Image.new('RGB', (450, 260), color=(255, 255, 255))
d2 = ImageDraw.Draw(diff_img)
d2.text((20, 20), "ANOTHER COLLEGE ID", fill=(0, 0, 0))
buf2 = io.BytesIO()
diff_img.save(buf2, format='JPEG')
diff_bytes = buf2.getvalue()

token_same_email = create_session_token(other_user_same_email)
res_dup_email = client.post(
    '/api/membership/student-apply',
    data={'institution_name': 'Fake College'},
    files={'proof_file': ('fake_id.jpg', diff_bytes, 'image/jpeg')},
    headers={'Authorization': f'Bearer {token_same_email}'}
)
print("Duplicate Email Status Code (Should be 400):", res_dup_email.status_code)
print("Duplicate Email Rejection Detail:", res_dup_email.json().get('detail'))

print("\n=== TEST 3: Admin Review Queue ===")
admin_user = {
    'id': 'usr_admin_ananth',
    'email': 'ananth.seetharaman@gmail.com',
    'full_name': 'Ananth Seetharaman',
    'role': 'admin'
}
admin_token = create_session_token(admin_user)
admin_headers = {'Authorization': f'Bearer {admin_token}'}

res_queue = client.get('/api/admin/student-applications', headers=admin_headers)
print("Admin Queue Count:", res_queue.json().get('count'))
apps = res_queue.json().get('applications', [])
matching_app = next((a for a in apps if a['id'] == sub_id), None)
if matching_app:
    print(f"Found Submitted App in Queue: Applicant={matching_app['full_name']}, LLM Name={matching_app.get('llm_name')}, Institution={matching_app['institution_name']}, LLM Status={matching_app.get('llm_status')}")
else:
    print("WARNING: Matching app not found in queue!")

print("\n=== TEST 4: Admin Curator Approval Flow ===")
res_approve = client.post(
    f'/api/admin/student-applications/{sub_id}/review',
    json={'action': 'approve', 'notes': 'Verified student card via Gemini Vision'},
    headers=admin_headers
)
print("Approval Status Code (Should be 200):", res_approve.status_code)
print("Approval Response:", str(res_approve.json()).encode('ascii', 'ignore').decode())
