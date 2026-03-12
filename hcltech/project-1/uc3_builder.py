"""
UC3 Template Builder for vManage
Creates all missing feature templates + device template for cEdge4-1
Then writes config_updated.yaml with real IDs in the current directory.

Usage:
    python3 uc3_builder.py
"""

import requests, urllib3, json, yaml, os
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

VMANAGE  = "https://192.168.10.205"
USERNAME = "admin"
PASSWORD = "Aadarsh3@@"

session = requests.Session()

def login():
    r = session.post(f"{VMANAGE}/j_security_check",
                     data={"j_username": USERNAME, "j_password": PASSWORD}, verify=False)
    if r.status_code != 200 or "html" in r.text.lower():
        raise Exception(f"Login failed: {r.status_code} {r.text[:200]}")
    t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
    if t.status_code == 200:
        session.headers["X-XSRF-TOKEN"] = t.text
    print("✅ Logged in")

def create_feature_template(payload):
    r = session.post(f"{VMANAGE}/dataservice/template/feature",
                     json=payload, verify=False)
    if r.status_code not in (200, 201):
        raise Exception(
            f"Failed to create feature template '{payload['templateName']}': "
            f"{r.status_code} {r.text[:600]}")
    tid = r.json().get("templateId")
    print(f"  ✅ Created: {payload['templateName']} → {tid}")
    return tid

def create_device_template(payload):
    r = session.post(f"{VMANAGE}/dataservice/template/device/feature",
                     json=payload, verify=False)
    if r.status_code not in (200, 201):
        raise Exception(
            f"Failed to create device template '{payload['templateName']}': "
            f"{r.status_code} {r.text[:600]}")
    tid = r.json().get("templateId")
    print(f"  ✅ Created device template: {payload['templateName']} → {tid}")
    return tid

def get_existing_feature_templates():
    r = session.get(f"{VMANAGE}/dataservice/template/feature", verify=False)
    return {t["templateName"]: t["templateId"] for t in r.json().get("data", [])}

def get_existing_device_templates():
    r = session.get(f"{VMANAGE}/dataservice/template/device", verify=False)
    return {t["templateName"]: t["templateId"] for t in r.json().get("data", [])}

def tpl_pepguest_subif():
    return {
        "templateName":        "LAB-PEPguest-VPN10-Subif",
        "templateDescription": "PEPguest Subinterface GigE2.10 VLAN10 172.16.10.1/24",
        "templateType":        "cisco_vpn_interface",
        "templateMinVersion":  "15.0.0",
        "factoryDefault":      False,
        "deviceType":          ["vedge-CSR-1000v"],
        "configType":          "template",
        "templateDefinition": {
            "if-name":     {"vipObjectType": "object", "vipType": "variableName",
                            "vipVariableName": "pepguest_if_name",
                            "vipValue": "GigabitEthernet2.10"},
            "description": {"vipObjectType": "object", "vipType": "constant",
                            "vipValue": "PEPguest Subinterface"},
            "vlan-id":     {"vipObjectType": "object", "vipType": "variableName",
                            "vipVariableName": "pepguest_vlan_id", "vipValue": 10},
            "ip": {
                "address": {"vipObjectType": "object", "vipType": "variableName",
                            "vipVariableName": "pepguest_ip_address",
                            "vipValue": "172.16.10.1/24"}
            },
            "shutdown": {"vipObjectType": "object", "vipType": "constant", "vipValue": "false"}
        }
    }

def tpl_pepinet_vpn():
    return {
        "templateName":        "LAB-PEPiNET-VPN20",
        "templateDescription": "PEPiNET Service VPN 20",
        "templateType":        "cisco_vpn",
        "templateMinVersion":  "15.0.0",
        "factoryDefault":      False,
        "deviceType":          ["vedge-CSR-1000v"],
        "configType":          "template",
        "templateDefinition": {
            "vpn-id": {"vipObjectType": "object", "vipType": "constant", "vipValue": 20},
            "name":   {"vipObjectType": "object", "vipType": "constant", "vipValue": "PEPiNET"}
        }
    }

def tpl_pepinet_subif():
    return {
        "templateName":        "LAB-PEPiNET-VPN20-Subif",
        "templateDescription": "PEPiNET Subinterface GigE2.20 VLAN20 172.16.20.1/24",
        "templateType":        "cisco_vpn_interface",
        "templateMinVersion":  "15.0.0",
        "factoryDefault":      False,
        "deviceType":          ["vedge-CSR-1000v"],
        "configType":          "template",
        "templateDefinition": {
            "if-name":     {"vipObjectType": "object", "vipType": "variableName",
                            "vipVariableName": "pepinet_if_name",
                            "vipValue": "GigabitEthernet2.20"},
            "description": {"vipObjectType": "object", "vipType": "constant",
                            "vipValue": "PEPiNET Subinterface"},
            "vlan-id":     {"vipObjectType": "object", "vipType": "variableName",
                            "vipVariableName": "pepinet_vlan_id", "vipValue": 20},
            "ip": {
                "address": {"vipObjectType": "object", "vipType": "variableName",
                            "vipVariableName": "pepinet_ip_address",
                            "vipValue": "172.16.20.1/24"}
            },
            "shutdown": {"vipObjectType": "object", "vipType": "constant", "vipValue": "false"}
        }
    }

def tpl_corporate_vpn():
    return {
        "templateName":        "LAB-Corporate-VPN30",
        "templateDescription": "Corporate Service VPN 30",
        "templateType":        "cisco_vpn",
        "templateMinVersion":  "15.0.0",
        "factoryDefault":      False,
        "deviceType":          ["vedge-CSR-1000v"],
        "configType":          "template",
        "templateDefinition": {
            "vpn-id": {"vipObjectType": "object", "vipType": "constant", "vipValue": 30},
            "name":   {"vipObjectType": "object", "vipType": "constant", "vipValue": "Corporate"}
        }
    }

def tpl_corporate_subif():
    return {
        "templateName":        "LAB-Corporate-VPN30-Subif",
        "templateDescription": "Corporate Subinterface GigE2.30 VLAN30 10.30.0.1/24",
        "templateType":        "cisco_vpn_interface",
        "templateMinVersion":  "15.0.0",
        "factoryDefault":      False,
        "deviceType":          ["vedge-CSR-1000v"],
        "configType":          "template",
        "templateDefinition": {
            "if-name":     {"vipObjectType": "object", "vipType": "variableName",
                            "vipVariableName": "corporate_if_name",
                            "vipValue": "GigabitEthernet2.30"},
            "description": {"vipObjectType": "object", "vipType": "constant",
                            "vipValue": "Corporate Subinterface"},
            "vlan-id":     {"vipObjectType": "object", "vipType": "variableName",
                            "vipVariableName": "corporate_vlan_id", "vipValue": 30},
            "ip": {
                "address": {"vipObjectType": "object", "vipType": "variableName",
                            "vipVariableName": "corporate_ip_address",
                            "vipValue": "10.30.0.1/24"}
            },
            "shutdown": {"vipObjectType": "object", "vipType": "constant", "vipValue": "false"}
        }
    }

def tpl_corporate_bgp():
    """
    BGP template - CONFIRMED WORKING via bgp_debug4.py test L
    Key findings:
      - 'as-num' (not 'local-as') for local AS
      - keepalive/holdtime are FLAT in neighbor row (not nested under timers:{})
        schema dataPath:[timers] is handled internally by vManage
      - remote-as vipValue must be a STRING (remoteAS dataType)
      - priority-order list required in each neighbor row
      - vipRowType: "" required in each row
    """
    return {
        "templateName":        "LAB-Corporate-BGP",
        "templateDescription": "Corporate BGP AS65001 neighbor 10.30.0.2 AS65002",
        "templateType":        "cisco_bgp",
        "templateMinVersion":  "15.0.0",
        "factoryDefault":      False,
        "deviceType":          ["vedge-CSR-1000v"],
        "configType":          "template",
        "templateDefinition": {
            "bgp": {
                "as-num": {
                    "vipObjectType":   "object",
                    "vipType":         "variableName",
                    "vipVariableName": "bgp_local_as",
                    "vipValue":        65001
                },
                "router-id": {
                    "vipObjectType":   "object",
                    "vipType":         "variableName",
                    "vipVariableName": "bgp_router_id",
                    "vipValue":        "10.30.0.1"
                },
                "neighbor": {
                    "vipObjectType": "tree",
                    "vipType":       "constant",
                    "vipPrimaryKey": ["address"],
                    "vipValue": [
                        {
                            "address": {
                                "vipObjectType":   "object",
                                "vipType":         "variableName",
                                "vipVariableName": "bgp_neighbor_address",
                                "vipValue":        "10.30.0.2"
                            },
                            "remote-as": {
                                "vipObjectType":   "object",
                                "vipType":         "variableName",
                                "vipVariableName": "bgp_neighbor_remote_as",
                                "vipValue":        "65002"
                            },
                            "keepalive": {
                                "vipObjectType": "object",
                                "vipType":       "constant",
                                "vipValue":      30
                            },
                            "holdtime": {
                                "vipObjectType": "object",
                                "vipType":       "constant",
                                "vipValue":      90
                            },
                            "priority-order": ["address", "remote-as"],
                            "vipRowType": ""
                        }
                    ]
                }
            }
        }
    }

def build_device_template(ids):
    return {
        "templateName":        "LAB-cEdge-UC3-Template",
        "templateDescription": "cEdge UC3 — PEPguest + PEPiNET + Corporate + BGP",
        "deviceType":          "vedge-CSR-1000v",
        "configType":          "template",
        "factoryDefault":      False,
        "policyId":            "",
        "featureTemplateUidRange": [],
        "generalTemplates": [
            {"templateId": "84f6a1dc-3be3-4e60-8ecc-a14962c6bce7", "templateType": "cisco_system"},
            {"templateId": "547890dd-fb30-470c-9e3a-150233579f02", "templateType": "cisco_bfd"},
            {"templateId": "5de5b867-f254-430e-afb6-3b31cc130d5d", "templateType": "cisco_omp"},
            {"templateId": "13d00491-f63f-4d55-8018-c88967cb9515", "templateType": "cedge_aaa"},
            {"templateId": "a27c481d-22c6-4025-b430-afc92d2acc27", "templateType": "cedge_global"},
            {"templateId": "3b99bccf-48e8-4d77-800e-393f930d1064",
             "templateType": "cisco_vpn",
             "subTemplates": [
                 {"templateId": "6375cfc8-0e84-4abf-b6ac-2a66f1333a22",
                  "templateType": "cisco_vpn_interface"}
             ]},
            {"templateId": "0ed03a91-4a7e-45cd-96df-39f0319b3a3c", "templateType": "cisco_vpn"},
            {"templateId": ids["pepguest_vpn"],
             "templateType": "cisco_vpn",
             "subTemplates": [
                 {"templateId": ids["pepguest_subif"], "templateType": "cisco_vpn_interface"}
             ]},
            {"templateId": ids["pepinet_vpn"],
             "templateType": "cisco_vpn",
             "subTemplates": [
                 {"templateId": ids["pepinet_subif"], "templateType": "cisco_vpn_interface"}
             ]},
            {"templateId": ids["corporate_vpn"],
             "templateType": "cisco_vpn",
             "subTemplates": [
                 {"templateId": ids["corporate_subif"], "templateType": "cisco_vpn_interface"},
                 {"templateId": ids["corporate_bgp"],   "templateType": "cisco_bgp"}
             ]}
        ]
    }

def main():
    login()
    existing_ft = get_existing_feature_templates()
    existing_dt = get_existing_device_templates()
    print(f"\n📋 Found {len(existing_ft)} feature templates, {len(existing_dt)} device templates\n")

    ids = {}
    steps = [
        ("pepguest_vpn",    "LAB-PEPguest-VPN10",        None,               "Step 1: PEPguest VPN10"),
        ("pepguest_subif",  "LAB-PEPguest-VPN10-Subif",  tpl_pepguest_subif, "Step 2: PEPguest Subinterface"),
        ("pepinet_vpn",     "LAB-PEPiNET-VPN20",         tpl_pepinet_vpn,    "Step 3: PEPiNET VPN20"),
        ("pepinet_subif",   "LAB-PEPiNET-VPN20-Subif",   tpl_pepinet_subif,  "Step 4: PEPiNET Subinterface"),
        ("corporate_vpn",   "LAB-Corporate-VPN30",        tpl_corporate_vpn,  "Step 5: Corporate VPN30"),
        ("corporate_subif", "LAB-Corporate-VPN30-Subif",  tpl_corporate_subif,"Step 6: Corporate Subinterface"),
        ("corporate_bgp",   "LAB-Corporate-BGP",          tpl_corporate_bgp,  "Step 7: Corporate BGP"),
    ]

    for key, name, fn, label in steps:
        print(f"── {label} ──")
        if name in existing_ft:
            ids[key] = existing_ft[name]
            print(f"  ✔️  Already exists → {ids[key]}")
        elif key == "pepguest_vpn":
            ids[key] = "fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec"
            print(f"  ✔️  Using known ID → {ids[key]}")
        else:
            ids[key] = create_feature_template(fn())
        print()

    print("── Step 8: Device Template ──")
    if "LAB-cEdge-UC3-Template" in existing_dt:
        ids["device_template"] = existing_dt["LAB-cEdge-UC3-Template"]
        print(f"  ✔️  Already exists → {ids['device_template']}")
    else:
        ids["device_template"] = create_device_template(build_device_template(ids))
    print()

    print("── Step 9: Writing config_updated.yaml ──")
    config = {
        "vmanage": {"host": VMANAGE, "username": USERNAME},
        "device": {
            "template_id": ids["device_template"],
            "uuid":        "CSR-EE080916-143D-F993-35EF-94F0ADD2BA52"
        },
        "use_case_1": {
            "tracker_template_id": "TRACKER_TEMPLATE_ID_HERE",
            "nat_template_id":     "NAT_TEMPLATE_ID_HERE",
            "input_variables":     {}
        },
        "use_case_2": {
            "sig_template_id":          "SIG_TEMPLATE_ID_HERE",
            "cisco_sig_credentials_id": "CISCO_SIG_CRED_ID_HERE",
            "input_variables": {
                "vpn_sig_if_ipv4_address":         "10.1.1.1/30",
                "vpn_sig_tunnel_source_interface": "GigabitEthernet1"
            }
        },
        "use_case_3": {
            "pepguest": {
                "vpn_template_id":          ids["pepguest_vpn"],
                "subinterface_template_id": ids["pepguest_subif"],
                "variables": {
                    "pepguest_if_name":    "GigabitEthernet2.10",
                    "pepguest_vlan_id":    "10",
                    "pepguest_ip_address": "172.16.10.1/24"
                }
            },
            "pepinet": {
                "vpn_template_id":          ids["pepinet_vpn"],
                "subinterface_template_id": ids["pepinet_subif"],
                "variables": {
                    "pepinet_if_name":    "GigabitEthernet2.20",
                    "pepinet_vlan_id":    "20",
                    "pepinet_ip_address": "172.16.20.1/24"
                }
            },
            "corporate": {
                "vpn_template_id":          ids["corporate_vpn"],
                "subinterface_template_id": ids["corporate_subif"],
                "bgp_template_id":          ids["corporate_bgp"],
                "variables": {
                    "corporate_if_name":    "GigabitEthernet2.30",
                    "corporate_vlan_id":    "30",
                    "corporate_ip_address": "10.30.0.1/24"
                },
                "bgp_variables": {
                    "bgp_local_as":           "65001",
                    "bgp_router_id":          "10.30.0.1",
                    "bgp_neighbor_address":   "10.30.0.2",
                    "bgp_neighbor_remote_as": "65002"
                }
            }
        }
    }

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config_updated.yaml")
    with open(out_path, "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)
    print(f"  ✅ Written → {out_path}")

    print("\n── ID Summary ───────────────────────────────────────────")
    for k, v in ids.items():
        print(f"  {k:25s} → {v}")
    print("\n🎉 All done! Next: python3 main.py --uc 3")

if __name__ == "__main__":
    main()