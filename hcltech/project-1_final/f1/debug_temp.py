"""
Debug: test get_inputs and check SIG template definition
"""
import requests, json, urllib3
urllib3.disable_warnings()

VMANAGE = "https://172.17.152.161"
USER = "admin"; PASS = "Cisco@123"

session = requests.Session()
session.post(f"{VMANAGE}/j_security_check", data={"j_username": USER, "j_password": PASS}, verify=False)
tok = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
if tok.status_code == 200 and tok.text.strip():
    session.headers.update({"X-XSRF-TOKEN": tok.text.strip()})
session.headers.update({"Content-Type": "application/json"})

# 1. Check the SIG feature template definition
r = session.get(f"{VMANAGE}/dataservice/template/feature/object/0661e0ac-2422-4525-8a7c-1a53af690d7e", verify=False)
print("=== SIG Template ===")
print(json.dumps(r.json(), indent=2))

# 2. Check the SIG Cred template
r2 = session.get(f"{VMANAGE}/dataservice/template/feature/object/bd77c916-e510-4f01-9f16-177aa6a53ef1", verify=False)
print("\n=== SIG Cred Template ===")
print(json.dumps(r2.json(), indent=2))

# 3. Try get_inputs with verbose error
r3 = session.post(f"{VMANAGE}/dataservice/template/device/config/input",
    data=json.dumps({
        "templateId": "a2177764-42ce-431a-9bdd-6c7c8c2c5541",
        "deviceIds": ["C8K-73E89110-801D-B49D-4F23-083A45D53F18"],
        "isEdited": "false",
        "isMasterEdited": "false"
    }), verify=False)
print(f"\n=== get_inputs response: {r3.status_code} ===")
print(r3.text[:1000])
