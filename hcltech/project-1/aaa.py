"""
Inspect cedge_aaa and cedge_global template definitions in full
to find what's causing MTEMP0013 even on minimal preview
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE = CFG["vmanage"]["host"]

# IDs from debug_template output
AAA_ID    = "13d00491-f63f-4d55-8018-c88967cb9515"
GLOBAL_ID = "a27c481d-22c6-4025-b430-afc92d2acc27"
SYSTEM_ID = "84f6a1dc-3be3-4e60-8ecc-a14962c6bce7"

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

def show_template(tid, label):
    r = session.get(f"{VMANAGE}/dataservice/template/feature/object/{tid}", verify=False)
    ft = r.json()
    defn = ft.get("templateDefinition", {})
    print(f"\n{'='*60}")
    print(f"=== {label} ===")
    print(f"{'='*60}")

    def walk(obj, path=""):
        if isinstance(obj, dict):
            vtype = obj.get("vipType", "")
            vname = obj.get("vipVariableName", "")
            vval  = obj.get("vipValue", "")
            vobj  = obj.get("vipObjectType", "")
            if vtype or vname:
                flag = "⚠️ " if vtype == "variableName" and not vval else "  "
                print(f"  {flag}{path}: type={vtype!r}  varName={vname!r}  value={str(vval)[:40]!r}  objType={vobj!r}")
            for k, v in obj.items():
                if k not in ("vipType","vipVariableName","vipValue","vipObjectType",
                             "vipPrimaryKey","vipConstraints"):
                    walk(v, f"{path}/{k}" if path else k)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                walk(item, f"{path}[{i}]")

    walk(defn)

show_template(SYSTEM_ID, "cisco_system — Default_System_Cisco_V01")
show_template(AAA_ID,    "cedge_aaa   — Factory_Default_AAA_CISCO_Template")
show_template(GLOBAL_ID, "cedge_global — Factory_Default_Global_CISCO_Template")
