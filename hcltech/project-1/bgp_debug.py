"""
BGP Debug Script - finds exact schema vManage accepts
Run: python3 bgp_debug.py
"""
import requests, urllib3, json
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

VMANAGE  = "https://192.168.10.205"
USERNAME = "admin"
PASSWORD = "Aadarsh3@@"

session = requests.Session()

# ── Login ─────────────────────────────────────────────────────────────────────
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": USERNAME, "j_password": PASSWORD}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

# ── Helper ────────────────────────────────────────────────────────────────────
def try_payload(label, payload):
    r = session.post(f"{VMANAGE}/dataservice/template/feature",
                     json=payload, verify=False)
    print(f"[{label}]  HTTP {r.status_code}")
    if r.status_code in (200, 201):
        tid = r.json().get("templateId")
        print(f"  ✅ SUCCESS → templateId: {tid}")
        return tid
    else:
        print(f"  ❌ {r.text[:300]}")
        return None

def delete_template(tid):
    session.delete(f"{VMANAGE}/dataservice/template/feature/{tid}", verify=False)

# ─────────────────────────────────────────────────────────────────────────────
# ATTEMPT 1: Absolute minimum - just local-as as constant integer
# ─────────────────────────────────────────────────────────────────────────────
print("=" * 60)
print("ATTEMPT 1: Minimal - local-as constant integer")
print("=" * 60)
tid = try_payload("attempt-1", {
    "templateName": "LAB-BGP-Test-1",
    "templateDescription": "BGP test 1",
    "templateType": "cisco_bgp",
    "templateMinVersion": "15.0.0",
    "factoryDefault": False,
    "deviceType": ["vedge-CSR-1000v"],
    "configType": "template",
    "templateDefinition": {
        "bgp": {
            "local-as": {
                "vipObjectType": "object",
                "vipType": "constant",
                "vipValue": 65001
            }
        }
    }
})
if tid: delete_template(tid)

# ─────────────────────────────────────────────────────────────────────────────
# ATTEMPT 2: local-as as string
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("ATTEMPT 2: local-as as string value")
print("=" * 60)
tid = try_payload("attempt-2", {
    "templateName": "LAB-BGP-Test-2",
    "templateDescription": "BGP test 2",
    "templateType": "cisco_bgp",
    "templateMinVersion": "15.0.0",
    "factoryDefault": False,
    "deviceType": ["vedge-CSR-1000v"],
    "configType": "template",
    "templateDefinition": {
        "bgp": {
            "local-as": {
                "vipObjectType": "object",
                "vipType": "constant",
                "vipValue": "65001"
            }
        }
    }
})
if tid: delete_template(tid)

# ─────────────────────────────────────────────────────────────────────────────
# ATTEMPT 3: No bgp wrapper - flat templateDefinition
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("ATTEMPT 3: Flat templateDefinition (no 'bgp' wrapper)")
print("=" * 60)
tid = try_payload("attempt-3", {
    "templateName": "LAB-BGP-Test-3",
    "templateDescription": "BGP test 3",
    "templateType": "cisco_bgp",
    "templateMinVersion": "15.0.0",
    "factoryDefault": False,
    "deviceType": ["vedge-CSR-1000v"],
    "configType": "template",
    "templateDefinition": {
        "local-as": {
            "vipObjectType": "object",
            "vipType": "constant",
            "vipValue": 65001
        }
    }
})
if tid: delete_template(tid)

# ─────────────────────────────────────────────────────────────────────────────
# ATTEMPT 4: With neighbor, all integers
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("ATTEMPT 4: local-as + neighbor block")
print("=" * 60)
tid = try_payload("attempt-4", {
    "templateName": "LAB-BGP-Test-4",
    "templateDescription": "BGP test 4",
    "templateType": "cisco_bgp",
    "templateMinVersion": "15.0.0",
    "factoryDefault": False,
    "deviceType": ["vedge-CSR-1000v"],
    "configType": "template",
    "templateDefinition": {
        "bgp": {
            "local-as": {
                "vipObjectType": "object",
                "vipType": "constant",
                "vipValue": 65001
            },
            "neighbor": {
                "vipType": "constant",
                "vipObjectType": "tree",
                "vipPrimaryKey": ["address"],
                "vipValue": [
                    {
                        "address": {
                            "vipObjectType": "object",
                            "vipType": "constant",
                            "vipValue": "10.30.0.2"
                        },
                        "remote-as": {
                            "vipObjectType": "object",
                            "vipType": "constant",
                            "vipValue": 65002
                        },
                        "vipRowType": ""
                    }
                ]
            }
        }
    }
})
if tid: delete_template(tid)

# ─────────────────────────────────────────────────────────────────────────────
# ATTEMPT 5: Fetch schema directly from vManage
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("ATTEMPT 5: Fetching vManage BGP schema definition")
print("=" * 60)
r = session.get(f"{VMANAGE}/dataservice/template/feature/types/definition/cisco_bgp/15.0.0",
                verify=False)
print(f"Schema endpoint HTTP {r.status_code}")
if r.status_code == 200:
    schema = r.json()
    print(json.dumps(schema, indent=2)[:2000])
else:
    print(r.text[:300])
    # Try alternate schema endpoint
    r2 = session.get(f"{VMANAGE}/dataservice/template/feature/object/type/cisco_bgp",
                     verify=False)
    print(f"Alt schema HTTP {r2.status_code}: {r2.text[:300]}")

print("\n✅ Debug complete")
