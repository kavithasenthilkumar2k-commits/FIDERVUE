"""Run with python -m unittest discover -s tests -v from backend."""
import os
import tempfile
import unittest
from pathlib import Path

TEMP=tempfile.TemporaryDirectory()
os.environ["FIDERVUE_DB"]=str(Path(TEMP.name)/"test.sqlite3")
from fastapi.testclient import TestClient
from app.main import app

ANALYST={"X-Demo-Role":"analyst","X-Demo-Customer":"CUS-1048"}
CUSTOMER={"X-Demo-Role":"customer","X-Demo-Customer":"CUS-1048"}
OTHER={"X-Demo-Role":"customer","X-Demo-Customer":"CUS-2190"}

class Workflows(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.client=TestClient(app)
  cls.client.__enter__()
 @classmethod
 def tearDownClass(cls):
  cls.client.__exit__(None,None,None)
  TEMP.cleanup()
 def setUp(self):
  self.post("/demo/reset",{},ANALYST)
 def post(self,path,payload,headers=ANALYST,status=200):
  r=self.client.post("/api"+path,json=payload,headers=headers)
  self.assertEqual(r.status_code,status,r.text)
  return r.json()
 def data(self,headers=ANALYST):
  r=self.client.get("/api/bootstrap",headers=headers)
  self.assertEqual(r.status_code,200,r.text)
  return r.json()
 def pay(self,recipient="R-0915",amount=12000,known=True,fails=0,instrument="CUS-1048-U",headers=CUSTOMER,status=200):
  return self.post("/transactions",{"customer_id":"CUS-1048","instrument_id":instrument,"recipient_id":recipient,"amount":amount,"device_known":known,"auth_failures":fails},headers,status)
 def test_seed_and_permissions(self):
  d=self.data();self.assertEqual(d["summary"]["alerts"],12)
  self.assertEqual(d["summary"]["transactions"],48)
  self.assertEqual(d["summary"]["restricted"],0)
  c=self.data(CUSTOMER)
  self.assertEqual(len(c["customers"]),1)
  self.assertTrue(all(t["customer_id"]=="CUS-1048" for t in c["transactions"]))
  self.assertNotIn("profile",c["recipients"][0])
  self.assertEqual(c["audit"],[])
  self.post("/demo/reset",{},CUSTOMER,403)
 def test_low_risk_and_unknown_recipient(self):
  # Existing synthetic merchant, normal payment, known device.
  good=self.pay(amount=5000)
  self.assertEqual(good["status"],"Allowed")
  self.assertIsNotNone(good["risk"]["dimensions"]["ML anomaly"])
  result=self.pay(recipient="R-6300",amount=9000)
  self.assertIsNone(result["risk"]["dimensions"]["Recipient"])
  self.assertEqual(result["risk"]["coverage"],"Outside network")
  self.assertNotEqual(result["status"],"Declined")
 def test_recipient_high_risk_does_not_restrict_sender(self):
  x=self.pay(recipient="R-8821",amount=25000)
  self.assertEqual(x["risk"]["response"],"Review")
  self.assertGreaterEqual(x["risk"]["dimensions"]["Recipient"],80)
  self.assertEqual(x["status"],"Under review")
  self.assertEqual(self.data()["summary"]["restricted"],0)
  self.assertEqual(self.data()["summary"]["alerts"],13)
 def test_customer_verification_and_analyst_review(self):
  x=self.pay(recipient="R-8821",amount=25000)
  path="/transactions/"+x["id"]
  self.post(path+"/review",{"action":"Approve","note":"Attempt before confirmation"},ANALYST,409)
  self.post(path+"/verify",{"intent":"Recognize","confirmation":"bad"},CUSTOMER,400)
  self.post(path+"/verify",{"intent":"Recognize","confirmation":"246810"},OTHER,403)
  self.post(path+"/verify",{"intent":"Recognize","confirmation":"246810"},ANALYST,403)
  self.assertEqual(self.post(path+"/verify",{"intent":"Recognize","confirmation":"246810"},CUSTOMER)["status"],"Under review")
  self.post(path+"/review",{"action":"Approve","note":"Customer confirmed; simulated evidence reviewed"},CUSTOMER,403)
  self.assertEqual(self.post(path+"/review",{"action":"Approve","note":"Customer confirmed; simulated evidence reviewed"})["status"],"Approved")
  self.assertEqual(self.data()["summary"]["alerts"],12)
 def test_routine_verification_and_dispute(self):
  x=self.pay(recipient="R-0915",amount=7000,known=False)
  self.assertEqual(x["status"],"Verification required")
  path="/transactions/"+x["id"]
  self.assertEqual(self.post(path+"/verify",{"intent":"Recognize","confirmation":"246810"},CUSTOMER)["status"],"Approved")
  self.assertEqual(self.post(path+"/verify",{"intent":"Dispute","confirmation":"246810"},CUSTOMER)["status"],"Under review")
  self.post(path+"/review",{"action":"Request verification","note":"Review reopened"})
  self.assertEqual(self.post(path+"/verify",{"intent":"Recognize","confirmation":"246810"},CUSTOMER)["status"],"Under review")
 def test_investigation_lifecycle(self):
  tx=self.pay(recipient="R-8821")
  alert=next(t["alert_id"] for t in self.data()["transactions"] if t["id"]==tx["id"])
  case=self.post("/cases",{"alert_id":alert,"title":"Review synthetic payment"})
  self.assertEqual(self.post("/cases",{"alert_id":alert,"title":"Duplicate request"})["id"],case["id"])
  self.post("/cases/"+case["id"]+"/update",{"status":"In progress","note":"Evidence review started"})
  self.post("/cases/"+case["id"]+"/update",{"status":"Resolved","note":"Premature closure"},ANALYST,409)
  self.post("/transactions/"+tx["id"]+"/review",{"action":"Decline","note":"Analyst reviewed fictional evidence and chose to decline"})
  self.post("/cases/"+case["id"]+"/update",{"status":"Resolved","note":"Payment review completed"})
  self.assertEqual(next(c for c in self.data()["cases"] if c["id"]==case["id"])["status"],"Resolved")
 def test_customer_request_restrict_restore(self):
  payload={"customer_id":"CUS-1048","instrument_ids":["CUS-1048-U"],"action":"Restrict","reason":"Demo customer requests protection","confirmation":"246810"}
  r=self.post("/security/requests",payload,CUSTOMER)
  self.assertEqual(r["status"],"Pending")
  self.assertEqual(self.data()["summary"]["restricted"],0)
  self.post("/security/requests/"+r["id"]+"/decision",{"decision":"Approve","note":"Verified request"},CUSTOMER,403)
  self.post("/security/requests/"+r["id"]+"/decision",{"decision":"Approve","note":"Verified request reviewed"})
  self.assertEqual(self.data()["summary"]["restricted"],1)
  self.pay(status=409)
  payload["action"]="Restore"
  payload["reason"]="Customer verified and requests recovery"
  restore=self.post("/security/requests",payload,CUSTOMER)
  self.post("/security/requests/"+restore["id"]+"/decision",{"decision":"Approve","note":"Customer recovery reviewed"})
  self.assertEqual(self.data()["summary"]["restricted"],0)
  self.pay(amount=4000)
 def test_analyst_proposal_requires_customer_consent(self):
  payload={"customer_id":"CUS-1048","instrument_ids":["CUS-1048-C1"],"action":"Restrict","reason":"Proposed protection based on review"}
  r=self.post("/security/requests",payload)
  self.assertEqual(r["status"],"Awaiting customer")
  path="/security/requests/"+r["id"]
  self.post(path+"/decision",{"decision":"Approve","note":"Not yet confirmed"},ANALYST,409)
  self.post(path+"/confirm",{"decision":"Confirm","confirmation":"246810"},OTHER,403)
  self.post(path+"/confirm",{"decision":"Confirm","confirmation":"246810"},CUSTOMER)
  self.post(path+"/decision",{"decision":"Approve","note":"Customer consent received"})
  self.assertEqual(self.data()["summary"]["restricted"],1)
 def test_trusted_mode_keeps_core_checks(self):
  self.post("/trust",{"duration":"today","confirmation":"246810"},ANALYST,403)
  self.post("/trust",{"duration":"hour","confirmation":"wrong"},CUSTOMER,400)
  self.post("/trust",{"duration":"hour","confirmation":"246810"},CUSTOMER)
  self.assertTrue(self.data(CUSTOMER)["customers"][0]["trusted_active"])
  self.assertEqual(self.pay(recipient="R-8821")["risk"]["response"],"Review")
  self.assertEqual(self.pay(known=False)["risk"]["response"],"Verify")
  r=self.client.delete("/api/trust",headers=CUSTOMER)
  self.assertEqual(r.status_code,200)
  self.assertFalse(self.data(CUSTOMER)["customers"][0]["trusted_active"])
 def test_assistant_read_only_and_query(self):
  before=self.data()["summary"]
  response=self.post("/assistant",{"message":"Show all credit card transactions above 1000"},CUSTOMER)
  self.assertIn("items",response)
  self.assertTrue(all(t["channel"]=="Credit card" and t["amount"]>1000 for t in response["items"]))
  response=self.post("/assistant",{"message":"freeze my account"},CUSTOMER)
  self.assertEqual(response["action"],"security")
  self.assertEqual(before,self.data()["summary"])
 def test_audit_and_invalid_amount(self):
  self.pay(amount=-10,status=422)
  self.pay(amount=8000)
  self.assertTrue(any(a["action"]=="Payment evaluated" for a in self.data()["audit"]))


 def test_brand_and_health(self):
  r=self.client.get("/api/health")
  self.assertEqual(r.json()["version"],"0.6.0")
  self.assertEqual(r.json()["environment"],"synthetic")
  self.assertIn("FIDERVUE",self.client.get("/openapi.json").json()["info"]["title"])
 def test_isolated_lab_scenarios(self):
  initial=self.data()["summary"]
  catalog=self.client.get("/api/lab",headers=ANALYST).json()
  self.assertEqual(len(catalog["scenarios"]),6)
  self.assertEqual(self.client.get("/api/lab",headers=CUSTOMER).status_code,403)
  self.post("/lab/run",{"scenario":"routine"},CUSTOMER,403)
  for scenario in catalog["scenarios"]:
   r=self.post("/lab/run",{"scenario":scenario["id"]})
   self.assertEqual(r["result"]["actual"],scenario["expected"])
   self.assertTrue(r["result"]["matched"])
   self.assertEqual(r["result"]["restricted"],0)
  self.assertEqual(len(self.client.get("/api/lab",headers=ANALYST).json()["runs"]),6)
  self.assertEqual(self.data()["summary"],initial)
 def test_model_evaluation_has_reproducible_counts_and_no_transaction_changes(self):
  before=self.data()["summary"]
  self.assertEqual(self.client.get("/api/ml/evaluations",headers=CUSTOMER).status_code,403)
  self.post("/ml/evaluate",{},CUSTOMER,403)
  a=self.post("/ml/evaluate",{})["result"]; b=self.post("/ml/evaluate",{})["result"]
  self.assertEqual(a,b)
  self.assertEqual(a["total"],360)
  self.assertEqual(a["tn"]+a["tp"]+a["fn"]+a["fp"],a["total"])
  self.assertEqual(a["tn"]+a["fp"],a["normal"])
  self.assertEqual(a["tp"]+a["fn"],a["anomalous"])
  self.assertAlmostEqual(a["precision"],a["tp"]/(a["tp"]+a["fp"]),places=4)
  self.assertEqual(self.data()["summary"],before)
 def test_simulated_connector_controls(self):
  initial=self.data()["summary"]
  self.assertEqual(self.client.get("/api/admin/connectors",headers=CUSTOMER).status_code,403)
  self.post("/admin/connectors/UPI/state",{"enabled":False},CUSTOMER,403)
  self.post("/admin/connectors/UPI/check",{},CUSTOMER,403)
  check=self.post("/admin/connectors/UPI/check",{})
  self.assertEqual(check["instrument_count"],4)
  self.assertIn("no external connection",check["message"])
  self.post("/admin/connectors/UPI/state",{"enabled":False})
  self.pay(amount=5000,status=409)
  self.assertEqual(self.data()["summary"],initial)
  self.post("/admin/connectors/UPI/state",{"enabled":True})
  self.assertEqual(self.pay(amount=5000)["status"],"Allowed")
 def test_reset_clears_batch_f_records(self):
  self.post("/lab/run",{"scenario":"routine"})
  self.post("/ml/evaluate",{})
  self.post("/admin/connectors/UPI/state",{"enabled":False})
  self.post("/demo/reset",{})
  self.assertEqual(self.client.get("/api/lab",headers=ANALYST).json()["runs"],[])
  self.assertEqual(self.client.get("/api/ml/evaluations",headers=ANALYST).json()["runs"],[])
  self.assertTrue(all(c["enabled"] for c in self.client.get("/api/admin/connectors",headers=ANALYST).json()["connectors"]))
  self.assertEqual(self.data()["summary"]["alerts"],12)

if __name__=="__main__": unittest.main(verbosity=2)
