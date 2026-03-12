"""
Run this on your Ubuntu lab server:
  python3 setup_uc12_lab.py
It will create UC1/UC2 lab templates and print the IDs to put in Excel.
"""
import requests, json, urllib3
urllib3.disable_warnings()

# ── CONFIG ────────────────────────────────────────────────────────────────────
VMANAGE = "https://172.17.152.161"
USER    = "admin"
PASS    = "Cisco@123"
DEVICE_UUID = "C8K-73E89110-801D-B49D-4F23-083A45D53F18"  # cedge-1

# Base CSR template to borrow system templates from
# VPN0 template ID inside it (AWS TGW CSR template)
BASE_VPN0_ID  = "33b84b0c-e021-4e5a-8786-8a98ed55be08"  # cisco_vpn VPN0
BASE_VPN512_ID= "8da1ba60-d366-4b0f-ac10-1d35c423cff8"  # cisco_vpn VPN512
BASE_SYSTEM_TEMPLATES = [
    {"templateId": "98986344-8868-4158-9d7d-9e878fe505f3", "templateType": "cedge_aaa"},
    {"templateId": "84adb7ab-dd5f-41d9-b7fe-182ce576745f", "templateType": "cisco_bfd"},
    {"templateId": "10159b0f-2cda-44a5-9e1d-387464ad47ef", "templateType": "cisco_omp"},
    {"templateId": "bb95bf5f-995e-47b3-a0f4-0ff43332c867", "templateType": "cisco_security"},
    {"templateId": "ac76fb47-758c-4777-8e4a-5e7577b6513c", "templateType": "cisco_system",
     "subTemplates": [{"templateId": "436019d0-0e5b-43be-b8c5-c0d76efb8af7", "templateType": "cisco_logging"}]},
    {"templateId": BASE_VPN0_ID, "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "88350871-eda3-4980-a6f9-feaf4536e1c6", "templateType": "cisco_vpn_interface"}]},
    {"templateId": BASE_VPN512_ID, "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "3ba858c2-c0a6-4e00-8c99-70c8046609e8", "templateType": "cisco_vpn_interface"}]},
    {"templateId": "94dcdc0a-0fd2-4319-9cbe-900681cd9b21", "templateType": "cedge_global"},
]

# ── LOGIN ─────────────────────────────────────────────────────────────────────
session = requests.Session()
session.post(f"{VMANAGE}/j_security_check",
             data={"j_username": USER, "j_password": PASS}, verify=False)
tok = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
if tok.status_code == 200 and tok.text.strip():
    session.headers.update({"X-XSRF-TOKEN": tok.text.strip()})
session.headers.update({"Content-Type": "application/json"})
print("✅ Logged in\n")

def post_feature(payload, label):
    r = session.post(f"{VMANAGE}/dataservice/template/feature",
                     data=json.dumps(payload), verify=False)
    if r.status_code == 200:
        tid = r.json().get("templateId","")
        print(f"✅ {label}: {tid}")
        return tid
    else:
        print(f"❌ {label}: {r.status_code} — {r.text[:300]}")
        return None

def post_device_tmpl(payload, label):
    r = session.post(f"{VMANAGE}/dataservice/template/device/feature",
                     data=json.dumps(payload), verify=False)
    if r.status_code == 200:
        tid = r.json().get("templateId","")
        print(f"✅ {label}: {tid}")
        return tid
    else:
        print(f"❌ {label}: {r.status_code} — {r.text[:400]}")
        return None

# ── 1. SIG Feature Template ───────────────────────────────────────────────────
sig_tmpl = {
    "templateName": "UC12-LAB-SIG",
    "templateDescription": "UC1/UC2 Lab Zscaler SIG with tracker",
    "templateType": "cisco_secure_internet_gateway",
    "deviceType": ["vedge-CSR-1000v"],
    "templateMinVersion": "15.0.0",
    "factoryDefault": False,
    "templateDefinition": {
        "sig-provider": {
            "vipObjectType": "object", "vipType": "constant",
            "vipValue": "zscaler", "vipVariableName": "sig_provider"
        },
        "tracker": {
            "vipObjectType": "list", "vipType": "constant",
            "vipValue": [{
                "name":       {"vipObjectType":"object","vipType":"constant","vipValue":"SIG_TRACKER","vipVariableName":"tracker_name"},
                "endpoint-ip":{"vipObjectType":"object","vipType":"variableName","vipValue":"","vipVariableName":"tracker_src_ip"},
                "interval":   {"vipObjectType":"object","vipType":"constant","vipValue":20,"vipVariableName":"tracker_interval"},
                "multiplier": {"vipObjectType":"object","vipType":"constant","vipValue":3,"vipVariableName":"tracker_multiplier"},
                "threshold":  {"vipObjectType":"object","vipType":"constant","vipValue":300,"vipVariableName":"tracker_threshold"}
            }]
        }
    }
}
sig_id = post_feature(sig_tmpl, "UC12-LAB-SIG")

# ── 2. SIG Credentials Template ──────────────────────────────────────────────
cred_tmpl = {
    "templateName": "UC12-LAB-SIG-Cred",
    "templateDescription": "UC1/UC2 Lab SIG Credentials",
    "templateType": "cisco_sig_credentials",
    "deviceType": ["vedge-CSR-1000v"],
    "templateMinVersion": "15.0.0",
    "factoryDefault": False,
    "templateDefinition": {
        "zscaler-organization":      {"vipObjectType":"object","vipType":"constant","vipValue":"LAB-ORG","vipVariableName":"zscaler_org"},
        "zscaler-partner-base-uri":  {"vipObjectType":"object","vipType":"constant","vipValue":"connector.zscaler.com","vipVariableName":"zscaler_partner_uri"},
        "zscaler-username":          {"vipObjectType":"object","vipType":"constant","vipValue":"lab@lab.com","vipVariableName":"zscaler_username"},
        "zscaler-password":          {"vipObjectType":"object","vipType":"constant","vipValue":"LabPassword123!","vipVariableName":"zscaler_password"},
        "zscaler-cloud-name":        {"vipObjectType":"object","vipType":"constant","vipValue":1,"vipVariableName":"zscaler_cloud"},
        "zscaler-partner-key":       {"vipObjectType":"object","vipType":"constant","vipValue":"LAB-PARTNER-KEY","vipVariableName":"zscaler_partner_key"}
    }
}
cred_id = post_feature(cred_tmpl, "UC12-LAB-SIG-Cred")

# ── 3. Device Template ────────────────────────────────────────────────────────
if not sig_id or not cred_id:
    print("\n❌ Cannot create device template — SIG or Cred template failed. Stopping.")
    exit(1)

import copy
general_templates = copy.deepcopy(BASE_SYSTEM_TEMPLATES)

# Attach SIG under VPN0
for t in general_templates:
    if t["templateId"] == BASE_VPN0_ID:
        t["subTemplates"].append({"templateId": sig_id, "templateType": "cisco_secure_internet_gateway"})
        print(f"  → SIG attached under VPN0")
        break

# Append SIG credentials at device level
general_templates.append({"templateId": cred_id, "templateType": "cisco_sig_credentials"})
print(f"  → SIG credentials appended")

dev_tmpl = {
    "templateName":        "UC12-LAB-Device-Template",
    "templateDescription": "UC1/UC2 Lab - SIG Tracker + GRE Tunnels",
    "deviceType":          "vedge-CSR-1000v",
    "factoryDefault":      False,
    "configType":          "template",
    "policyId":            "",
    "featureTemplateUidRange": [],
    "connectionPreference": True,
    "connectionPreferenceRequired": True,
    "generalTemplates":    general_templates
}
dev_id = post_device_tmpl(dev_tmpl, "UC12-LAB-Device-Template")

# ── SUMMARY ───────────────────────────────────────────────────────────────────
print(f"""
{'='*55}
 COPY THESE INTO YOUR EXCEL  uc1_ids / uc2_ids SHEET:
{'='*55}
 DEVICE_TEMPLATE_ID  = {dev_id}
 DEVICE_UUID         = {DEVICE_UUID}
 SIG_TEMPLATE_ID     = {sig_id}
 CISCO_SIG_CRED      = {cred_id}
{'='*55}
""")
