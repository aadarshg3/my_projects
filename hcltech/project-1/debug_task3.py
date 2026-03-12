"""Fetch full activity log for latest failed task"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE   = CFG["vmanage"]["host"]
ACTION_ID = "push_feature_template_configuration-d01efc9a-ac34-485a-9170-6008c1d599df"

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

r = session.get(f"{VMANAGE}/dataservice/device/action/status/{ACTION_ID}", verify=False)
data = r.json()
for item in data.get("data", []):
    print(f"Device   : {item.get('host-name')} / {item.get('system-ip')}")
    print(f"Status   : {item.get('status')}")
    print(f"Activity :")
    for a in item.get("activity", []):
        print(f"  {a}")
    print(f"\ncurrentActivity: {item.get('currentActivity')}")
