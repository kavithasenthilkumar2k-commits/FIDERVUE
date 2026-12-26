from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import json
import re
from fastapi import APIRouter, Depends, HTTPException
from ..auth import Actor, actor, analyst, customer_access
from ..db import db, rows, one, uid, now, audit, reset
from ..models import SimulationRequest, ConnectorState, Payment, Verification, Review, CaseCreate, CaseUpdate, SecurityRequest, SecurityDecision, RequestConfirm, Trust, AssistantQuery
from ..services.risk import recipient_profile
from ..services.transactions import create_transaction
from ..services.lab import SCENARIOS, run_scenario, evaluate_model

router=APIRouter()
DEMO_CODE="246810"

def exists(item,label="Record"):
 if not item: raise HTTPException(404,f"{label} not found")
 return item

def authorized_code(code):
 if code!=DEMO_CODE: raise HTTPException(400,"Incorrect simulated confirmation code")

def tx_data(con,cid=None):
 sql="""SELECT t.*,i.channel,i.label AS instrument_label,c.name AS customer_name,r.name AS recipient_name,
 a.id AS alert_id,a.status AS alert_status FROM transactions t JOIN instruments i ON i.id=t.instrument_id
 JOIN customers c ON c.id=t.customer_id JOIN recipients r ON r.id=t.recipient_id
 LEFT JOIN alerts a ON a.transaction_id=t.id"""
 data=rows(con,sql+(" WHERE t.customer_id=?" if cid else "")+" ORDER BY t.created_at DESC",(cid,) if cid else ())
 for t in data: t["risk"]=json.loads(t.pop("scores"))
 return data

def active_trust(c):
 return bool(c["trusted_until"] and datetime.fromisoformat(c["trusted_until"])>datetime.now(timezone.utc))

def get_customer(con,cid):
 return exists(one(con,"SELECT * FROM customers WHERE id=?",(cid,)),"Customer")

def normalize_requests(con,cid=None):
 r=rows(con,"SELECT * FROM security_requests"+(" WHERE customer_id=?" if cid else "")+" ORDER BY created_at DESC",(cid,) if cid else ())
 for item in r: item["instrument_ids"]=json.loads(item["instrument_ids"])
 return r

def summary(con,transactions,instruments,customers,requests):
 pending=[t for t in transactions if t["alert_status"]=="Open"]
 return {"transactions":len(transactions),"alerts":len(pending),"critical":sum(t["risk"]["level"]=="Critical" for t in pending),
 "exposure":sum(t["amount"] for t in pending),"protected":len({i["customer_id"] for i in instruments if i["state"]=="Restricted"}),
 "restricted":sum(i["state"]=="Restricted" for i in instruments),"review_requests":sum(r["status"]=="Pending" for r in requests),
 "trusted":sum(active_trust(c) for c in customers),"approved":sum(t["status"] in ("Allowed","Approved") for t in transactions)}

@router.get("/health")
def health():return {"status":"ok","environment":"synthetic","version":"0.6.0"}

@router.get("/bootstrap")
def bootstrap(a:Actor=Depends(actor)):
 with db() as con:
  cid=a.customer_id if a.role=="customer" else None
  if cid: get_customer(con,cid)
  customers=rows(con,"SELECT * FROM customers"+(" WHERE id=?" if cid else ""),(cid,) if cid else ())
  instruments=rows(con,"SELECT * FROM instruments"+(" WHERE customer_id=?" if cid else "")+" ORDER BY id",(cid,) if cid else ())
  transactions=tx_data(con,cid)
  requests=normalize_requests(con,cid)
  recipients=rows(con,"SELECT * FROM recipients ORDER BY id")
  for c in customers:
   c["trusted_active"]=active_trust(c)
   mine=[t for t in transactions if t["customer_id"]==c["id"]]
   c["risk_score"]=max((max((t["risk"]["dimensions"].get(k) or 0) for k in ("Sender","Device","Authentication","Cross-channel")) for t in mine[:8]),default=0)
  if cid:
   # Customer sees beneficiary choices, not private recipient-level institution intelligence.
   recipients=[{"id":r["id"],"name":r["name"],"coverage":r["coverage"]} for r in recipients]
   cases=[]; history=[]
   # Risk explanations are reduced to the customer's own payment-level data.
   for t in transactions:
    if t["risk"]["coverage"]=="Outside network": t["risk"]["dimensions"]["Recipient"]=None
  else:
   for r in recipients: r["profile"]=recipient_profile(r)
   cases=rows(con,"""SELECT c.*,a.transaction_id,t.customer_id,t.recipient_id,t.status AS payment_status FROM cases c JOIN alerts a ON a.id=c.alert_id JOIN transactions t ON t.id=a.transaction_id ORDER BY c.created_at DESC""")
   for c in cases: c["notes"]=rows(con,"SELECT * FROM case_notes WHERE case_id=? ORDER BY created_at",(c["id"],))
   history=rows(con,"SELECT * FROM audit ORDER BY id DESC LIMIT 150")
  return {"actor":{"role":a.role,"customer_id":a.customer_id},"customers":customers,"instruments":instruments,"recipients":recipients,"transactions":transactions,"cases":cases,"requests":requests,"audit":history,"summary":summary(con,transactions,instruments,customers,requests)}

@router.post("/transactions")
def payment(body:Payment,a:Actor=Depends(actor)):
 customer_access(a,body.customer_id)
 with db() as con:
  c=get_customer(con,body.customer_id)
  i=exists(one(con,"SELECT * FROM instruments WHERE id=? AND customer_id=?",(body.instrument_id,body.customer_id)),"Instrument")
  if i["state"]!="Active": raise HTTPException(409,"This instrument is restricted after an authorized demo decision.")
  connector=one(con,"SELECT enabled FROM connectors WHERE channel=?",(i["channel"],))
  if connector and not connector["enabled"]:raise HTTPException(409,"Simulated connector is paused in Administration. No payment was evaluated or initiated.")
  r=exists(one(con,"SELECT * FROM recipients WHERE id=?",(body.recipient_id,)),"Recipient")
  txid,risk,status=create_transaction(con,c,i,r,body.amount,body.device_known,body.auth_failures)
  return {"id":txid,"risk":risk,"status":status}

@router.post("/transactions/{txid}/verify")
def verify(txid:str,body:Verification,a:Actor=Depends(actor)):
 if a.role!="customer":raise HTTPException(403,"Customer verification must be completed by the simulated customer")
 authorized_code(body.confirmation)
 with db() as con:
  t=exists(one(con,"SELECT * FROM transactions WHERE id=?",(txid,)),"Transaction")
  customer_access(a,t["customer_id"])
  if t["status"]=="Declined":raise HTTPException(409,"Declined transaction requires an analyst review.")
  if body.intent=="Dispute":
   verification="Disputed"; status="Under review"
   if not one(con,"SELECT id FROM alerts WHERE transaction_id=?",(txid,)):
    con.execute("INSERT INTO alerts(id,transaction_id,status,created_at,note) VALUES(?,?,?,?,?)",(uid("AL"),txid,"Open",now(),"Customer disputed payment"))
   else: con.execute("UPDATE alerts SET status='Open',note=? WHERE transaction_id=?",("Customer disputed payment",txid))
  else:
   if t["status"] not in ("Verification required","Under review"):
    raise HTTPException(409,"This payment does not have an outstanding verification.")
   verification="Recognized"
   status="Approved" if t["response"]=="Verify" and t["status"]=="Verification required" and t["verification"]!="Disputed" else "Under review"
   if status=="Approved":con.execute("UPDATE alerts SET status='Resolved',note=? WHERE transaction_id=?",("Customer verification completed",txid))
  con.execute("UPDATE transactions SET status=?,verification=?,response=? WHERE id=?",(status,verification,"Review" if body.intent=="Dispute" else t["response"],txid))
  audit(con,a.name,"Customer verification",txid,body.intent+"; "+status)
  return {"status":status,"verification":verification}

@router.post("/transactions/{txid}/review")
def review(txid:str,body:Review,a:Actor=Depends(actor)):
 analyst(a)
 with db() as con:
  t=exists(one(con,"SELECT * FROM transactions WHERE id=?",(txid,)),"Transaction")
  al=exists(one(con,"SELECT * FROM alerts WHERE transaction_id=?",(txid,)),"Alert")
  if al["status"]!="Open":raise HTTPException(409,"Alert already resolved")
  # Approval after high-risk review requires explicit customer recognition; analyst cannot bypass.
  if body.action=="Approve":
   if t["verification"]!="Recognized":raise HTTPException(409,"Customer must complete additional identity and intent verification before approval.")
   status,verification,astatus="Approved","Recognized","Resolved"
  elif body.action=="Decline":
   status,verification,astatus="Declined",t["verification"],"Resolved"
  elif body.action=="Request verification":
   status,verification,astatus="Verification required","Pending","Open"
  else:
   status,verification,astatus="Under review",t["verification"],"Open"
  # A review-level risk is never automatically cleared simply by a verification.
  con.execute("UPDATE transactions SET status=?,verification=?,response=? WHERE id=?",(status,verification,"Review",txid))
  con.execute("UPDATE alerts SET status=?,note=? WHERE id=?",(astatus,body.note,al["id"]))
  audit(con,a.name,"Analyst "+body.action,txid,body.note)
  return {"status":status,"alert_status":astatus}

@router.post("/cases")
def create_case(body:CaseCreate,a:Actor=Depends(actor)):
 analyst(a)
 with db() as con:
  exists(one(con,"SELECT id FROM alerts WHERE id=?",(body.alert_id,)),"Alert")
  prior=one(con,"SELECT id FROM cases WHERE alert_id=?",(body.alert_id,))
  if prior:return prior
  cid=uid("CASE")
  con.execute("INSERT INTO cases VALUES(?,?,?,?,?)",(cid,body.alert_id,body.title,"Open",now()))
  audit(con,a.name,"Case opened",cid,body.title)
  return {"id":cid}

@router.post("/cases/{cid}/update")
def case_update(cid:str,body:CaseUpdate,a:Actor=Depends(actor)):
 analyst(a)
 with db() as con:
  item=exists(one(con,"SELECT * FROM cases WHERE id=?",(cid,)),"Case")
  alert=one(con,"SELECT status FROM alerts WHERE id=?",(item["alert_id"],))
  if body.status=="Resolved" and alert["status"]=="Open":raise HTTPException(409,"Resolve the associated payment review before closing this case.")
  con.execute("UPDATE cases SET status=? WHERE id=?",(body.status,cid))
  con.execute("INSERT INTO case_notes(case_id,note,created_at) VALUES(?,?,?)",(cid,body.note,now()))
  audit(con,a.name,"Case updated",cid,body.status+"; "+body.note)
  return {"status":body.status}

@router.post("/security/requests")
def request_security(body:SecurityRequest,a:Actor=Depends(actor)):
 customer_access(a,body.customer_id)
 # Demo confirmation is intentionally not real authentication.
 if a.role=="customer": authorized_code(body.confirmation)
 with db() as con:
  get_customer(con,body.customer_id)
  ids=list(dict.fromkeys(body.instrument_ids))
  for id in ids:
   inst=exists(one(con,"SELECT * FROM instruments WHERE id=? AND customer_id=?",(id,body.customer_id)),"Instrument")
   if body.action=="Restrict" and inst["state"]!="Active":raise HTTPException(409,"Choose only active instruments for restriction.")
   if body.action=="Restore" and inst["state"]!="Restricted":raise HTTPException(409,"Choose only restricted instruments for restoration.")
  for request in normalize_requests(con,body.customer_id):
   if request["status"] in ("Pending","Awaiting customer") and set(ids)&set(request["instrument_ids"]):raise HTTPException(409,"An overlapping request is already pending analyst review.")
  rid=uid("REQ")
  status="Pending" if a.role=="customer" else "Awaiting customer"
  con.execute("INSERT INTO security_requests VALUES(?,?,?,?,?,?,?,?,?,?)",(rid,body.customer_id,json.dumps(ids),body.action,status,body.reason,int(a.role=="customer"),now(),None,None))
  audit(con,a.name,"Security request submitted",rid,body.action+"; "+body.reason)
  return {"id":rid,"status":status}

@router.post("/security/requests/{rid}/confirm")
def confirm_security(rid:str,body:RequestConfirm,a:Actor=Depends(actor)):
 if a.role!="customer":raise HTTPException(403,"Customer confirmation required")
 authorized_code(body.confirmation)
 with db() as con:
  r=exists(one(con,"SELECT * FROM security_requests WHERE id=?",(rid,)),"Security request")
  customer_access(a,r["customer_id"])
  if r["status"]!="Awaiting customer":raise HTTPException(409,"Request is not awaiting customer confirmation")
  status="Pending" if body.decision=="Confirm" else "Rejected"
  con.execute("UPDATE security_requests SET status=?,verified=? WHERE id=?",(status,int(body.decision=="Confirm"),rid))
  audit(con,a.name,"Protection request customer "+body.decision,rid,status)
  return {"status":status}

@router.post("/security/requests/{rid}/decision")
def decide_security(rid:str,body:SecurityDecision,a:Actor=Depends(actor)):
 analyst(a)
 with db() as con:
  request=exists(one(con,"SELECT * FROM security_requests WHERE id=?",(rid,)),"Security request")
  if request["status"]!="Pending":raise HTTPException(409,"Request already reviewed.")
  if not request["verified"]:raise HTTPException(409,"Verification required.")
  if body.decision=="Approve":
   state="Restricted" if request["action"]=="Restrict" else "Active"
   expected="Active" if state=="Restricted" else "Restricted"
   for inst in json.loads(request["instrument_ids"]):
    result=con.execute("UPDATE instruments SET state=? WHERE id=? AND customer_id=? AND state=?",(state,inst,request["customer_id"],expected))
    if result.rowcount!=1:raise HTTPException(409,"Financial instrument state changed; submit a fresh request.")
   status="Approved"
  else: status="Rejected"
  con.execute("UPDATE security_requests SET status=?,reviewed_at=?,review_note=? WHERE id=?",(status,now(),body.note,rid))
  audit(con,a.name,"Security request "+status,rid,body.note)
  return {"status":status}

@router.post("/trust")
def trust(body:Trust,a:Actor=Depends(actor)):
 if a.role!="customer":raise HTTPException(403,"Only the customer can opt into Trusted Activity Mode.")
 authorized_code(body.confirmation)
 n=datetime.now(timezone.utc)
 if body.duration=="today":
  local=n.astimezone(ZoneInfo("Asia/Kolkata"))
  expiry=(local+timedelta(days=1)).replace(hour=0,minute=0,second=0,microsecond=0).astimezone(timezone.utc)
 else: expiry=n+timedelta(hours=1 if body.duration=="hour" else 6)
 with db() as con:
  get_customer(con,a.customer_id)
  con.execute("UPDATE customers SET trusted_until=? WHERE id=?",(expiry.isoformat(),a.customer_id))
  audit(con,a.name,"Trusted Activity Mode enabled",a.customer_id,"Until "+expiry.isoformat()+"; critical checks remain active.")
 return {"trusted_until":expiry.isoformat()}

@router.delete("/trust")
def cancel_trust(a:Actor=Depends(actor)):
 if a.role!="customer":raise HTTPException(403,"Customer permission required")
 with db() as con:
  get_customer(con,a.customer_id)
  con.execute("UPDATE customers SET trusted_until=NULL WHERE id=?",(a.customer_id,))
  audit(con,a.name,"Trusted Activity Mode cancelled",a.customer_id,"Routine verification restored")
 return {"status":"Cancelled"}

@router.post("/assistant")
def assistant(body:AssistantQuery,a:Actor=Depends(actor)):
 # Intent routing, not an agent. It cannot execute a financial action or bypass identity checks.
 m=body.message.lower().strip()
 if not m:raise HTTPException(400,"Enter a message.")
 with db() as con:
  cid=a.customer_id if a.role=="customer" else None
  if cid:get_customer(con,cid)
  tx=tx_data(con,cid)
  pending=[t for t in tx if t["alert_status"]=="Open"]
  if re.search(r"\b(unfreeze|restore|unrestrict)\b",m):
   return {"text":"I can guide you to a restoration request. Identity confirmation and authorized analyst approval are required.","action":"security","action_label":"Open security controls"}
  if re.search(r"\b(freeze|restrict|block)\b",m):
   return {"text":"You can request protection for specific payment channels. A request does not restrict anything until reviewed and authorized.","action":"security","action_label":"Open security controls"}
  if "trusted" in m or "allow all" in m or "no verification" in m:
   return {"text":"Trusted Activity Mode can reduce routine additional checks for a short time. Critical checks continue; activate it after demo identity confirmation.","action":"security","action_label":"Trusted Activity Mode"}
  if any(x in m for x in ("report","dispute","don't recognize","do not recognize","unrecognized")):
   return {"text":"Open your transactions and select Dispute on the payment you don't recognize. This creates a review alert; it does not automatically declare fraud.","action":"transactions","action_label":"Review transactions"}
  if ("why" in m or "explain" in m or "risk score" in m or "flagged" in m) and pending:
   t=pending[0]; reasons=[s["description"] for s in t["risk"]["signals"][:3]]
   return {"text":"Latest flagged payment: "+t["id"]+". Risk indicator "+str(t["risk"]["score"])+"/100. "+("; ".join(reasons) if reasons else t["reason"])+". This is a review recommendation, not a fraud finding.","items":[_assistant_tx(t)],"action":"transactions","action_label":"Open transaction review"}
  if any(x in m for x in ("verif","alert","unusual","suspicious","risk","safety","safe")):
   if "safety" in m or "account safe" in m:
    return {"text":f"There are {len(pending)} outstanding demo payment reviews. A low risk score does not guarantee safety. Open security controls to see instrument states.","action":"security","action_label":"Open security controls"}
   return {"text":f"{len(pending)} payment(s) have outstanding review or additional verification in the available demo records.","items":[_assistant_tx(t) for t in pending[:5]],"action":"verification" if cid else "alerts","action_label":"Open pending reviews"}
  if any(x in m for x in ("transaction","payment","spent","show","review","credit card","debit card","upi","bank transfer")):
   if "today" in m:
    today=datetime.now(ZoneInfo("Asia/Kolkata")).date()
    tx=[t for t in tx if datetime.fromisoformat(t["created_at"]).astimezone(ZoneInfo("Asia/Kolkata")).date()==today]
   for term in ("credit card","debit card","upi","wallet","bank transfer","internet banking"):
    if term in m:tx=[t for t in tx if t["channel"].lower()==term];break
   match=re.search(r"(?:above|over|greater than|more than|below|under|less than)\s*(?:₹|rs\.?\s*)?([0-9,]+(?:\.[0-9]+)?)",m)
   if match:
    value=float(match.group(1).replace(",","")); under=any(x in match.group(0) for x in ("below","under","less than"))
    tx=[t for t in tx if t["amount"]<value] if under else [t for t in tx if t["amount"]>value]
   return {"text":f"Found {len(tx)} matching synthetic transactions. Showing up to five.","items":[_assistant_tx(t) for t in tx[:5]],"action":"transactions","action_label":"Open transactions"}
  return {"text":"I can review transactions, explain alerts, show pending verification, and guide you to security requests and Trusted Activity Mode. I cannot move money or approve restrictions.","action":"transactions","action_label":"Review transactions"}

def _assistant_tx(t):
 return {key:t[key] for key in ("id","amount","channel","recipient_name","status","created_at")}

@router.post("/demo/reset")
def reset_demo(a:Actor=Depends(actor)):
 analyst(a); reset();return {"status":"Reset"}

# Batch F: isolated, predefined synthetic tests and read-only model evaluation.
def records_json(con,table):
 data=rows(con,f"SELECT * FROM {table} ORDER BY created_at DESC LIMIT 30")
 for item in data:item["result"]=json.loads(item["result"])
 return data

@router.get("/lab")
def lab(a:Actor=Depends(actor)):
 analyst(a)
 with db() as con:
  return {"scenarios":[{"id":key,**{k:v for k,v in spec.items() if k in ("title","description","expected")}} for key,spec in SCENARIOS.items()],"runs":records_json(con,"simulation_runs")}

@router.post("/lab/run")
def simulate(body:SimulationRequest,a:Actor=Depends(actor)):
 analyst(a)
 result=run_scenario(body.scenario)
 with db() as con:
  rid=uid("SIM");at=now()
  con.execute("INSERT INTO simulation_runs VALUES(?,?,?,?)",(rid,body.scenario,json.dumps(result),at))
  audit(con,a.name,"Isolated scenario evaluated",rid,result["title"]+"; "+result["actual"])
 return {"id":rid,"scenario":body.scenario,"result":result,"created_at":at}

@router.get("/ml/evaluations")
def evaluations(a:Actor=Depends(actor)):
 analyst(a)
 with db() as con:
  return {"model":{"name":"Isolation Forest","version":"synthetic-iforest-0.1","training_samples":1400,"features":["Amount relative to baseline","Unrecognized device","Authentication failures","Recent activity count","Unfamiliar recipient","Recipient risk indicator"],"training":"Synthetic normal-behaviour training set; deterministic seed 825"},"runs":records_json(con,"model_evaluations")}

@router.post("/ml/evaluate")
def model_evaluate(a:Actor=Depends(actor)):
 analyst(a)
 result=evaluate_model()
 with db() as con:
  rid=uid("EVAL");at=now()
  con.execute("INSERT INTO model_evaluations VALUES(?,?,?)",(rid,json.dumps(result),at))
  audit(con,a.name,"Synthetic model evaluated",rid,f"{result['total']} labeled synthetic holdout samples")
 return {"id":rid,"result":result,"created_at":at}

@router.get("/admin/connectors")
def connectors(a:Actor=Depends(actor)):
 analyst(a)
 with db() as con:return {"connectors":rows(con,"SELECT * FROM connectors ORDER BY channel"),"mode":"Simulated only"}

@router.post("/admin/connectors/{cid}/state")
def connector_state(cid:str,body:ConnectorState,a:Actor=Depends(actor)):
 analyst(a)
 with db() as con:
  c=exists(one(con,"SELECT * FROM connectors WHERE id=?",(cid,)),"Simulated connector")
  con.execute("UPDATE connectors SET enabled=? WHERE id=?",(int(body.enabled),cid))
  audit(con,a.name,"Simulated connector "+("resumed" if body.enabled else "paused"),cid,c["channel"])
  return {"id":cid,"enabled":body.enabled}

@router.post("/admin/connectors/{cid}/check")
def connector_check(cid:str,a:Actor=Depends(actor)):
 analyst(a)
 with db() as con:
  c=exists(one(con,"SELECT * FROM connectors WHERE id=?",(cid,)),"Simulated connector")
  count=one(con,"SELECT COUNT(*) AS n FROM instruments WHERE channel=?",(c["channel"],))["n"]
  at=now()
  con.execute("UPDATE connectors SET checked_at=? WHERE id=?",(at,cid))
  audit(con,a.name,"Local connector checked",cid,f"{count} fictional instrument records; no external request")
  return {"id":cid,"enabled":bool(c["enabled"]),"instrument_count":count,"checked_at":at,"message":"Local registry check complete; no external connection was attempted."}
