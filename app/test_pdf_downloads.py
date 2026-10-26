import sys
from fastapi.testclient import TestClient

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append('backend')
from main import app

client = TestClient(app)

print("=== 1. Testing Series PDF Download (/api/series/1/pdf) ===")
res1 = client.get("/api/series/1/pdf")
print("Status:", res1.status_code)
print("Content-Type:", res1.headers.get("content-type"))
print("Content-Disposition:", res1.headers.get("content-disposition"))
print("Payload length:", len(res1.content), "bytes")
assert res1.status_code == 200
assert "panchaloha_primer.pdf" in res1.headers.get("content-disposition", "")
assert len(res1.content) > 1000000
print("✓ Series 1 PDF test passed successfully!")

print("\n=== 2. Testing Series PDF by Slug (/api/series/panchaloha-primer/pdf) ===")
res2 = client.get("/api/series/panchaloha-primer/pdf")
print("Status:", res2.status_code)
print("Content-Disposition:", res2.headers.get("content-disposition"))
assert res2.status_code == 200
assert "panchaloha_primer.pdf" in res2.headers.get("content-disposition", "")
print("✓ Series by slug test passed successfully!")

print("\n=== 3. Testing Individual Plate Download as Image (/api/plates/pl_primer_001/download?format=image) ===")
res3 = client.get("/api/plates/pl_primer_001/download?format=image")
print("Status:", res3.status_code)
print("Content-Type:", res3.headers.get("content-type"))
print("Content-Disposition:", res3.headers.get("content-disposition"))
print("Payload length:", len(res3.content), "bytes")
assert res3.status_code == 200
assert "plate_01" in res3.headers.get("content-disposition", "")
assert len(res3.content) > 50000
print("✓ Individual plate image download test passed successfully!")

print("\n=== 4. Testing Individual Plate Download as PDF (/api/plates/pl_primer_001/download?format=pdf) ===")
res4 = client.get("/api/plates/pl_primer_001/download?format=pdf")
print("Status:", res4.status_code)
print("Content-Type:", res4.headers.get("content-type"))
print("Content-Disposition:", res4.headers.get("content-disposition"))
print("Payload length:", len(res4.content), "bytes")
assert res4.status_code == 200
assert "plate_01" in res4.headers.get("content-disposition", "")
assert res4.headers.get("content-type") == "application/pdf"
assert len(res4.content) > 50000
print("✓ Individual plate PDF download test passed successfully!")

print("\n=== 5. Testing All 5 Series Download Endpoints ===")
series_tests = [
    (1, 'panchaloha_primer.pdf'),
    (2, 'dictionary_of_iconography.pdf'),
    (3, 'tala.pdf'),
    (5, 'mythics.pdf'),
    (9, 'god_is_in_the_details.pdf'),
    ('mythics', 'mythics.pdf'),
    ('tala', 'tala.pdf'),
    ('dictionary-of-iconography', 'dictionary_of_iconography.pdf'),
    ('god-is-in-the-details', 'god_is_in_the_details.pdf'),
]
for sid, expected in series_tests:
    res = client.get(f"/api/series/{sid}/pdf")
    cd = res.headers.get("content-disposition", "")
    print(f"Series {sid} -> status: {res.status_code}, header: {cd}, size: {len(res.content)} bytes")
    assert res.status_code == 200
    assert expected in cd
    assert len(res.content) > 1000000
print("✓ All 5 Series downloads verified successfully!")

print("\n=======================================================")
print("ALL PDF & INDIVIDUAL PLATE DOWNLOAD TESTS PASSED! [100%]")
print("=======================================================")
