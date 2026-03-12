"""
Inspect subinterface + AAA user tree in full detail
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE = CFG["vmanage"]["host"]

TEMPLATES = {
    "LAB-PEPguest-VPN10-Subif":   "6901a136-c722-4f84-b027-73a2b77b248e",
    "LAB-PEPiNET-VPN20-Subif":    "7925b290-bbce-4e3b-9b9e-243f94861023",
    "LAB-Corporate-VPN30-Subif":  "171bac18-c690-4a1a-88e4-8f750377e501",
    "LAB-Corporate-BGP":          "a6889396-dd67-4c29-9050-922b24098474",
    "cedge_aaa":                  "13d00491-f63f-4d55-8018-c88967cb9515",
}

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

for name, tid in TEMPLATES.items():
    r = session.get(f"{VMANAGE}/dataservice/template/feature/object/{tid}", verify=False)
    ft = r.json()
    defn = ft.get("templateDefinition", {})
    print(f"\n{'='*60}")
    print(f"=== {name} ===")
    print(json.dumps(defn, indent=2)[:4000])
