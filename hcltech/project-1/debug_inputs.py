"""
Debug script — prints exact vManage input variable keys for cEdge4-1
so we can map them correctly in main.py
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE       = CFG["vmanage"]["host"]
TEMPLATE_ID   = CFG["device"]["template_id"]
DEVICE_UUID   = CFG["device"]["uuid"]

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

r = session.post(
    f"{VMANAGE}/dataservice/template/device/config/input",
    data=json.dumps({"templateId": TEMPLATE_ID, "deviceIds": [DEVICE_UUID]}),
    headers={"Content-Type": "application/json"},
    verify=False
)

print(f"HTTP {r.status_code}")
print(f"Response length: {len(r.text)} chars\n")

if r.text.strip():
    data = r.json()
    rows = data.get("data", [])
    print(f"Rows returned: {len(rows)}\n")
    if rows:
        print("=== ALL KEYS AND CURRENT VALUES ===")
        for k, v in sorted(rows[0].items()):
            print(f"  {k!r:70s} = {v!r}")
    else:
        print("data[] is empty")
    print("\n=== HEADER (column definitions) ===")
    for h in data.get("header", {}).get("columns", []):
        print(f"  {h.get('property','')!r:70s}  title={h.get('title','')!r}  editable={h.get('editable','')}")
else:
    print("Empty response body")
