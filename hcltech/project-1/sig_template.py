import requests
import urllib3
import json
import sys
import os
from pprint import pprint
import time
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from src.getinputsfromsheetv2 import inputdatavariables
from src.diffshowv1 import compare_files_to_excel
session = requests.session()
session2 = requests.session()

input_valueandname = inputdatavariables.excel_two_cols_to_dict("1.1")
input_templateids = inputdatavariables.excel_two_cols_to_dict("templateids")
def login(vmanage_host, username, password):
   url = f"{vmanage_host}/j_security_check"
   payload = {"j_username": username, "j_password": password}
   response = session.post(url, data=payload, verify=False)
   if response.status_code != 200 or "html" in response.text.lower():
       raise Exception("Login failed")
   token_url = f"{vmanage_host}/dataservice/client/token"
   token_response = session.get(token_url, verify=False)
   if token_response.status_code == 200:
       session.headers["X-XSRF-TOKEN"] = token_response.text
   else:
       raise Exception("Failed to fetch CSRF token")
   print("? Login success & token stored")

def find_vpn0_template(vmanage_host, feature_template_id):
   url = f"{vmanage_host}/dataservice/template/feature/object/{feature_template_id}"
   response = session.get(url, verify=False)
   if response.status_code != 200:
       raise Exception(f"getting vpn0 template failed: {response.text}")
   return response.json()
def ex_genernal_templates(vmanage_host, DEVICE_TEMPLATE_ID):
   url = f"{vmanage_host}/dataservice/template/device/object/{DEVICE_TEMPLATE_ID}"
   response = session.get(url, verify=False)
   if response.status_code != 200:
       raise Exception(f"Template update failed: {response.text}")
   # print("Below is the existing general template config")
   # pprint(response.json())
   ex_general_template = response.json()
   return ex_general_template

def new_genernal_templates(vmanage_host, DEVICE_TEMPLATE_ID, sig_template_id, sig_global_cred):
   url = f"{vmanage_host}/dataservice/template/device/object/{DEVICE_TEMPLATE_ID}"
   response = session.get(url, verify=False)
   if response.status_code != 200:
       raise Exception(f"Template update failed: {response.text}")
   general_template = response.json()
   for template in general_template["generalTemplates"]:
       if template["templateType"] == "cisco_vpn":
           sub_template_details = find_vpn0_template(vmanage_host, template["templateId"])
           if sub_template_details["templateDefinition"]["vpn-id"]["vipValue"] == 0:
               if "cisco_secure_internet_gateway" in str(general_template):
                   print("cisco_secure_internet_gateway is already present in general template")
               else:
                   template["subTemplates"].append({"templateId": sig_template_id, "templateType": "cisco_secure_internet_gateway"})
                   break
   if "cisco_sig_credentials" in str(general_template):
       pass
   else:
       general_template["generalTemplates"].append({'templateId': sig_global_cred,
                      'templateType': 'cisco_sig_credentials'})
   return general_template
def update_device_template(DEVICE_TEMPLATE_ID, payload):
   url = f"{vmanage_host}/dataservice/template/device/{DEVICE_TEMPLATE_ID}"
   response = session.put(url, json=payload, verify=False)
   if response.status_code != 200:
       raise Exception(f"Template update failed: {response.text}")
   if response.status_code == 200:
       url = f"{vmanage_host}/dataservice/template/device/object/{DEVICE_TEMPLATE_ID}"
       response = session.get(url, verify=False)
       print("Device Template updated successfully")

def ex_inputs(vmanage_host, session, device_id, DEVICE_TEMPLATE_ID):
   associate_url = f"{vmanage_host}/dataservice/template/device/config/input"
   payload = {
       "templateId": DEVICE_TEMPLATE_ID,
       "deviceIds": [device_id],
   }
   resp = session.post(associate_url, data=json.dumps(payload), verify=False)
   ex_inputs_data =resp.json()
   print("Below are the existing inputs")
   pprint(ex_inputs_data)
   if resp.status_code != 200:
       print("Error associating SIG template:", resp.text)
   return ex_inputs_data
def new_inputs(vmanage_host, session, device_id, DEVICE_TEMPLATE_ID):
   associate_url = f"{vmanage_host}/dataservice/template/device/config/input"
   payload = {
       "templateId": DEVICE_TEMPLATE_ID,
       "deviceIds": [device_id]
   }
   resp = session.post(associate_url, data=json.dumps(payload), verify=False)
   new_inputs_data =resp.json()["data"]
   for key, value in input_valueandname.items():
       new_inputs_data[0][key] = value
   new_inputs_data[0]["csv-status"] = "completed"
   if resp.status_code != 200:
       print("Error associating SIG template:", resp.text)
   return new_inputs_data

def runningconfig(vmanage_host, DEVICE_TEMPLATE_ID, device_id):
   associate_url = f"{vmanage_host}/dataservice/template/device/config/input"
   payload = {
       "templateId": DEVICE_TEMPLATE_ID,
       "deviceIds": [device_id]
   }
   resp = session.post(associate_url, data=json.dumps(payload), verify=False)
   inputs_data =resp.json()["data"]
   input_data1 = dict(inputs_data[0])
   url = f"{vmanage_host}/dataservice/template/device/config/config/"
   response = session.post(url, json={"templateId":DEVICE_TEMPLATE_ID,"device":input_data1}, verify=False)
   with open("runningconfig.txt", 'w') as f:
       f.write(response.text)
   if response.status_code != 200:
       raise Exception(f"Template view failed: {response.text}")
   print("Device Running Config viewed successfully")

def config_withinputs(inputs,DEVICE_TEMPLATE_ID):
   url = f"{vmanage_host}/dataservice/template/device/config/config/"
   response = session.post(url, json={"templateId":DEVICE_TEMPLATE_ID,"device":inputs}, verify=False)
   with open("newconfigtobepushed.txt", 'w') as f:
       f.write(response.text)
   if response.status_code != 200:
       raise Exception(f"Template update failed: {response.text}")
   print("Device New Template viewed successfully")

def attach_and_deploy(vmanage_host, session, new_payload, DEVICE_TEMPLATE_ID):
   url = f"{vmanage_host}/dataservice/template/device/config/attachfeature"
   print("\n======= ATTACH & DEPLOY PAYLOAD =======")
   payload = {
   "deviceTemplateList": [
       {
       "templateId": DEVICE_TEMPLATE_ID,
       "device": new_payload,
       "isEdited": False,
       "isMasterEdited": False,
       "isDraftDisabled": False
       }
     ]
   }
   response = session.post(url, json=payload, verify=False)
   if response.status_code != 200:
       raise Exception(f"Template attach failed: {response.text}")
   print(" Device template attach & deploy triggered. Check Task UI.")
if __name__ == "__main__":    
   vmanage_host = "https://vmanageurl.viptela.net/"
   DEVICE_TEMPLATE_ID = input_templateids["DEVICE_TEMPLATE_ID"]
   DEVICE_UUID = input_templateids["DEVICE_UUID"]
   SIG_TEMPLATE_ID = input_templateids["SIG_TEMPLATE_ID"]
   CISCO_SIG_CRED = input_templateids["CISCO_SIG_CRED"]
   username = "UN"
   password = input("Enter the password for vmanage of user {username} :")
   login(vmanage_host, username, password)
   #Fetching existing General template
   ex_genernal_template = ex_genernal_templates(vmanage_host, DEVICE_TEMPLATE_ID)
   runningconfig(vmanage_host, DEVICE_TEMPLATE_ID, DEVICE_UUID)
   #Updating General Template with sig template
   new_genernal_template = new_genernal_templates(vmanage_host, DEVICE_TEMPLATE_ID, SIG_TEMPLATE_ID, CISCO_SIG_CRED)
   update_device_template(DEVICE_TEMPLATE_ID, new_genernal_template)
   # Fetching template with existing variable values
   device_template_ex_input_data = ex_inputs(vmanage_host, session, DEVICE_UUID, DEVICE_TEMPLATE_ID)
   exinputs = device_template_ex_input_data
   #Creating template with new variable values
   device_template_new_input_data = new_inputs(vmanage_host, session, DEVICE_UUID, DEVICE_TEMPLATE_ID)
   newinputs = dict(device_template_new_input_data[0])
   config_withinputs(newinputs, DEVICE_TEMPLATE_ID)
   ##creating excel file for comparing existing and new config
   compare_files_to_excel()
   deploy_choice = input("Do you want to deploy: Y/N")
   if deploy_choice.lower() == 'y':
       attach_and_deploy(vmanage_host, session, device_template_new_input_data, DEVICE_TEMPLATE_ID)
       print("Deployed")
   else:
       print("Not Deployed")