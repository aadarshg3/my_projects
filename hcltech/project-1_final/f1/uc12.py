import requests, json, urllib3
urllib3.disable_warnings()

VMANAGE = "https://172.17.152.161"
USER    = "admin"
PASS    = "Cisco@123"

DEVICE_TEMPLATE_ID = "1c75dc23-e92f-4eb9-8cf6-b23773d2fcaf"
SIG_ID   = "0661e0ac-2422-4525-8a7c-1a53af690d7e"
CRED_ID  = "bd77c916-e510-4f01-9f16-177aa6a53ef1"

session = requests.Session()
session.post(f"{VMANAGE}/j_security_check",
             data={"j_username": USER, "j_password": PASS}, verify=False)
tok = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
if tok.status_code == 200 and tok.text.strip():
    session.headers.update({"X-XSRF-TOKEN": tok.text.strip()})
session.headers.update({"Content-Type": "application/json"})
print("✅ Logged in")

# Fetch current template
r = session.get(f"{VMANAGE}/dataservice/template/device/object/{DEVICE_TEMPLATE_ID}", verify=False)
tmpl = r.json()
print(f"Fetched: {tmpl['templateName']}")

# Fix: deduplicate SIG and SIG-Cred, keep only one of each
# Also fix subTemplates under VPN0 to have SIG only once
seen_top = []
new_general = []
for t in tmpl["generalTemplates"]:
    key = (t["templateId"], t["templateType"])
    if key in seen_top:
        print(f"  Removed duplicate top-level: {t['templateType']} {t['templateId'][:8]}...")
        continue
    seen_top.append(key)
    # Deduplicate subTemplates too
    if "subTemplates" in t:
        seen_sub = []
        new_subs = []
        for s in t["subTemplates"]:
            skey = (s["templateId"], s["templateType"])
            if skey in seen_sub:
                print(f"  Removed duplicate subTemplate: {s['templateType']} {s['templateId'][:8]}...")
                continue
            seen_sub.append(skey)
            new_subs.append(s)
        t["subTemplates"] = new_subs
    new_general.append(t)

tmpl["generalTemplates"] = new_general

# Show final structure
print("\nFinal template structure:")
for t in tmpl["generalTemplates"]:
    print(f"  {t['templateType']}: {t['templateId'][:8]}...")
    for s in t.get("subTemplates", []):
        print(f"    └─ {s['templateType']}: {s['templateId'][:8]}...")

# Push updated template
r = session.put(f"{VMANAGE}/dataservice/template/device/{DEVICE_TEMPLATE_ID}",
                data=json.dumps(tmpl), verify=False)
if r.status_code == 200:
    print("\n✅ Template fixed and updated!")
else:
    print(f"\n❌ Update failed: {r.status_code} — {r.text[:400]}")
