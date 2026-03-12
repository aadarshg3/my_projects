"""
BGP neighbor structure debug3 - test exact neighbor vipValue format
"""
import requests, urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

VMANAGE = "https://192.168.10.205"
session = requests.Session()

r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": "Aadarsh3@@"}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

def try_it(label, definition):
    payload = {
        "templateName": f"LAB-BGP-{label}",
        "templateDescription": f"BGP debug {label}",
        "templateType": "cisco_bgp",
        "templateMinVersion": "15.0.0",
        "factoryDefault": False,
        "deviceType": ["vedge-CSR-1000v"],
        "configType": "template",
        "templateDefinition": definition
    }
    r = session.post(f"{VMANAGE}/dataservice/template/feature", json=payload, verify=False)
    print(f"[{label}] HTTP {r.status_code}")
    if r.status_code in (200, 201):
        tid = r.json().get("templateId")
        print(f"  ✅ SUCCESS → {tid}")
        session.delete(f"{VMANAGE}/dataservice/template/feature/{tid}", verify=False)
        return True
    else:
        print(f"  ❌ {r.text[:400]}\n")
        return False

# F — neighbor vipValue as empty list (no rows)
try_it("F-empty-neighbor", {
    "bgp": {
        "as-num": {"vipObjectType":"object","vipType":"constant","vipValue": 65001},
        "neighbor": {
            "vipObjectType":"tree","vipType":"constant","vipPrimaryKey":["address"],
            "vipValue": []
        }
    }
})

# G — neighbor vipValue NOT a list, use "ignore"
try_it("G-neighbor-ignore", {
    "bgp": {
        "as-num": {"vipObjectType":"object","vipType":"constant","vipValue": 65001},
        "neighbor": {
            "vipObjectType":"tree","vipType":"ignore","vipPrimaryKey":["address"],
            "vipValue": []
        }
    }
})

# H — neighbor address as ipv4 object type
try_it("H-addr-ipv4-objecttype", {
    "bgp": {
        "as-num": {"vipObjectType":"object","vipType":"constant","vipValue": 65001},
        "neighbor": {
            "vipObjectType":"tree","vipType":"constant","vipPrimaryKey":["address"],
            "vipValue": [{
                "address": {
                    "vipObjectType":"object",
                    "vipType":"constant",
                    "vipValue":"10.30.0.2",
                    "vipObjectType":"ipv4"
                },
                "vipRowType": ""
            }]
        }
    }
})

# I — neighbor with priority-order key (seen in some vManage versions)
try_it("I-priority-order", {
    "bgp": {
        "as-num": {"vipObjectType":"object","vipType":"constant","vipValue": 65001},
        "neighbor": {
            "vipObjectType":"tree","vipType":"constant","vipPrimaryKey":["address"],
            "vipValue": [{
                "address": {
                    "vipObjectType":"object",
                    "vipType":"constant",
                    "vipValue":"10.30.0.2"
                },
                "priority-order": ["address"],
                "vipRowType": ""
            }]
        }
    }
})

# J — fetch schema for neighbor specifically
print("\n── Fetching full BGP schema ──")
r = session.get(
    f"{VMANAGE}/dataservice/template/feature/types/definition/cisco_bgp/15.0.0",
    verify=False)
if r.status_code == 200:
    import json
    schema = r.json()
    # Print ALL fields to find neighbor definition
    fields = schema.get("fields", [])
    print(f"Total schema fields: {len(fields)}")
    for f in fields:
        key = f.get("key","")
        if "neighbor" in key.lower() or f.get("dataPath",[""])[0:2] == ["bgp","neighbor"]:
            print(json.dumps(f, indent=2))
else:
    print(f"Schema fetch failed: {r.status_code}")

print("\n✅ Debug3 complete")
