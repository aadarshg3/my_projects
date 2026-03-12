"""
Fetch full task details for the last failed deploy to see exactly why it failed.
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE     = CFG["vmanage"]["host"]
ACTION_ID   = "push_feature_template_configuration-4505e5de-40ce-4bb6-9af1-c32e39325651"

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

# Full task status
r = session.get(f"{VMANAGE}/dataservice/device/action/status/{ACTION_ID}", verify=False)
data = r.json()

print("=== SUMMARY ===")
print(json.dumps(data.get("summary", {}), indent=2))

print("\n=== DEVICE DETAILS ===")
for item in data.get("data", []):
    print(f"\nDevice    : {item.get('host-name')} / {item.get('system-ip')}")
    print(f"Status    : {item.get('statusId')} — {item.get('status')}")
    print(f"Activity  : {item.get('activity', [])}")
    print(f"actionConfig: {item.get('actionConfig','')[:300]}")
    # Print any nested details
    for k, v in item.items():
        if k not in ('host-name','system-ip','statusId','status','activity','actionConfig'):
            print(f"  {k}: {v}")
