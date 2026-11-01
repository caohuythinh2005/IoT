"""Regenerate HTTP artifacts from the actual FastAPI app; no network calls."""
import json
from pathlib import Path
import sys
import yaml

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from app.main import app

output = root/"postman"
(output/"openapi.yaml").write_text(yaml.safe_dump(app.openapi(), sort_keys=False, allow_unicode=True), encoding="utf-8")
items = []


def request(name, method, path, body=None, token=True, script=None):
    value = {"name":name,"request":{"method":method,"url":"{{base_url}}"+path,
             "header":[{"key":"Content-Type","value":"application/json"}]}}
    if token:
        value["request"]["auth"] = {"type":"bearer","bearer":[{"key":"token","value":"{{token}}","type":"string"}]}
    if body is not None:
        value["request"]["body"] = {"mode":"raw","raw":json.dumps(body, indent=2)}
    if script:
        value["event"] = [{"listen":"test","script":{"type":"text/javascript","exec":script}}]
    items.append(value)


request("Login (local demo shipper)", "POST", "/auth/login", {"username":"shipper","password":"shipper123"}, False,
        ["pm.test('Logged in', () => pm.response.to.have.status(200));", "pm.collectionVariables.set('token', pm.response.json().access_token);"])
request("Observed compartments", "GET", "/lockers", token=False)
request("Request deposit (requires live device)", "POST", "/packages/deposit",
        {"receiver_phone":"0987654321","receiver_email":"recipient@example.com"}, script=[
        "pm.test('Pending deposit', () => pm.response.to.have.status(202));",
        "pm.collectionVariables.set('command_id', pm.response.json().command_id);"])
request("Device command result", "GET", "/packages/commands/{{command_id}}")
request("Active shipments (no OTP)", "GET", "/packages/active")
request("Current account", "GET", "/auth/me")
collection = {"info":{"name":"Smart Locker v2 - schema v4 device integration",
    "schema":"https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    "description":"Deposit returns pending. Operate real simulator sensors and keypad as documented; OTP arrives through the recipient channel."},
    "variable":[{"key":"base_url","value":"http://127.0.0.1:8000/api/v1"}, {"key":"token","value":""}, {"key":"command_id","value":""}], "item":items}
(output/"smart_locker_postman_collection.json").write_text(json.dumps(collection,indent=2)+"\n",encoding="utf-8")
(output/"smart_locker_postman_collection.yaml").write_text(yaml.safe_dump(collection,sort_keys=False),encoding="utf-8")
print("Updated OpenAPI and Postman artifacts")
