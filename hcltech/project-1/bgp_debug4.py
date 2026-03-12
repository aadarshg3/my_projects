"""
BGP debug4 - final validation with correct structure from schema + test I findings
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
        print(f"  ❌ {r.text[:300]}\n")
        return False

# J — priority-order + remote-as as STRING + flat keepalive/holdtime (no nested timers obj)
try_it("J-flat-timers-str-remoteas", {
    "bgp": {
        "as-num": {"vipObjectType":"object","vipType":"constant","vipValue": 65001},
        "neighbor": {
            "vipObjectType":"tree","vipType":"constant","vipPrimaryKey":["address"],
            "vipValue": [{
                "address":   {"vipObjectType":"object","vipType":"constant","vipValue":"10.30.0.2"},
                "remote-as": {"vipObjectType":"object","vipType":"constant","vipValue":"65002"},
                "keepalive": {"vipObjectType":"object","vipType":"constant","vipValue": 30},
                "holdtime":  {"vipObjectType":"object","vipType":"constant","vipValue": 90},
                "priority-order": ["address","remote-as"],
                "vipRowType": ""
            }]
        }
    }
})

# K — same but remote-as as integer
try_it("K-flat-timers-int-remoteas", {
    "bgp": {
        "as-num": {"vipObjectType":"object","vipType":"constant","vipValue": 65001},
        "neighbor": {
            "vipObjectType":"tree","vipType":"constant","vipPrimaryKey":["address"],
            "vipValue": [{
                "address":   {"vipObjectType":"object","vipType":"constant","vipValue":"10.30.0.2"},
                "remote-as": {"vipObjectType":"object","vipType":"constant","vipValue": 65002},
                "keepalive": {"vipObjectType":"object","vipType":"constant","vipValue": 30},
                "holdtime":  {"vipObjectType":"object","vipType":"constant","vipValue": 90},
                "priority-order": ["address","remote-as"],
                "vipRowType": ""
            }]
        }
    }
})

# L — full production payload with variableNames
try_it("L-full-production", {
    "bgp": {
        "as-num": {
            "vipObjectType":"object","vipType":"variableName",
            "vipVariableName":"bgp_local_as","vipValue": 65001
        },
        "router-id": {
            "vipObjectType":"object","vipType":"variableName",
            "vipVariableName":"bgp_router_id","vipValue":"10.30.0.1"
        },
        "neighbor": {
            "vipObjectType":"tree","vipType":"constant","vipPrimaryKey":["address"],
            "vipValue": [{
                "address": {
                    "vipObjectType":"object","vipType":"variableName",
                    "vipVariableName":"bgp_neighbor_address","vipValue":"10.30.0.2"
                },
                "remote-as": {
                    "vipObjectType":"object","vipType":"variableName",
                    "vipVariableName":"bgp_neighbor_remote_as","vipValue":"65002"
                },
                "keepalive": {
                    "vipObjectType":"object","vipType":"constant","vipValue": 30
                },
                "holdtime": {
                    "vipObjectType":"object","vipType":"constant","vipValue": 90
                },
                "priority-order": ["address","remote-as"],
                "vipRowType": ""
            }]
        }
    }
})

print("\n✅ Debug4 complete")
