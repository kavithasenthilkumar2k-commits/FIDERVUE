"""Explainable, demo-only hybrid risk scoring. Not a calibrated fraud probability."""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import numpy as np
from sklearn.ensemble import IsolationForest
from ..db import one, rows

def bounded(v):
 return int(round(max(0,min(100,v))))

@lru_cache(maxsize=1)
def anomaly_model():
 # Deterministic synthetic normal-behaviour training data. No personal data.
 rng=np.random.default_rng(825)
 n=1400
 x=np.column_stack([
   np.clip(rng.lognormal(-.1,.47,n),.05,3.8),
   rng.binomial(1,.035,n),
   rng.binomial(2,.025,n),
   rng.poisson(.65,n),
   rng.binomial(1,.05,n),
   np.clip(rng.normal(12,8,n),0,45)/100
 ])
 return IsolationForest(n_estimators=85,random_state=825,contamination=.06).fit(x)

def assess(con, customer, recipient, amount, channel, device_known, auth_failures, at):
 dt=datetime.fromisoformat(at)
 if dt.tzinfo is None: dt=dt.replace(tzinfo=timezone.utc)
 start=(dt-timedelta(minutes=20)).isoformat()
 recent=rows(con,"SELECT t.amount,i.channel,t.recipient_id FROM transactions t JOIN instruments i ON i.id=t.instrument_id WHERE t.customer_id=? AND t.created_at>=? AND t.created_at<=?",(customer["id"],start,at))
 channels={r["channel"] for r in recent}|{channel}
 ratio=amount/max(100,customer["baseline"])
 same=one(con,"SELECT COUNT(*) AS n FROM transactions WHERE customer_id=? AND recipient_id=? AND created_at<? AND status IN ('Allowed','Approved')",(customer["id"],recipient["id"],at))["n"]
 unfamiliar=same==0
 coverage=recipient["coverage"]
 known=coverage!="Outside network"
 signals=[]
 def signal(category, description, points):
  signals.append({"category":category,"description":description,"strength":bounded(points)})
 sender=bounded(max(8, (ratio-1)*10)+(12 if unfamiliar else 0))
 if ratio>=2: signal("Sender","Payment is above the customer's synthetic spending baseline",sender)
 if unfamiliar: signal("Transaction","No prior completed payment to this recipient in the demo",22)
 tx=bounded(8 + max(0,ratio-1)*12 + len(recent)*7 + (12 if unfamiliar else 0))
 device=8 if device_known else 65
 if not device_known: signal("Device","Unrecognized device reported by the simulated provider",device)
 auth=bounded(5+auth_failures*22)
 if auth_failures: signal("Authentication","Recent unsuccessful authentication attempts",auth)
 cross=bounded(8 + max(0,len(channels)-1)*24 + max(0,len(recent)-1)*9)
 if len(channels)>1: signal("Cross-channel","Recent payment activity spans multiple instruments",cross)
 recipient_score=None
 network=None
 if known:
  # Multiple independent observations, not account age or volume alone.
  rs=8
  if recipient["age_days"] is not None and recipient["age_days"]<30:
   rs+=12; signal("Recipient","Recently established account history",12)
  if recipient["inbound_ratio"] is not None and recipient["inbound_ratio"]>3:
   rs+=22; signal("Recipient","Inbound funds exceed observed baseline",22)
  if recipient["sender_count"] is not None and recipient["sender_count"]>25:
   rs+=13; signal("Recipient","Unusual diversity of observed senders",13)
  if recipient["onward_ratio"] is not None and recipient["onward_ratio"]>.8:
   rs+=18; signal("Recipient","Elevated onward-fund activity signal",18)
  if recipient["linked_risk"]:
   rs+=12; signal("Network","Associated entities have outstanding risk signals",12)
  if recipient["reported"]:
   rs+=28; signal("Recipient","Prior report requiring further review",28)
  recipient_score=bounded(rs)
  network=bounded(10+recipient["linked_risk"]*44+recipient["reported"]*25)
 else:
  signal("Coverage","Recipient outside the simulated institution network; insufficient data to rate",0)
 model_raw=float(anomaly_model().decision_function([[min(ratio,15),int(not device_known),auth_failures,len(recent),int(unfamiliar),(recipient_score or 12)/100]])[0])
 ml=bounded(min(79,max(4,35-model_raw*150)))
 if ml>=45: signal("ML anomaly","Synthetic anomaly model detected unusual combined behaviour",ml)
 dimensions={"Sender":sender,"Recipient":recipient_score,"Transaction":tx,"Device":device,"Authentication":auth,"Cross-channel":cross,"Network":network,"ML anomaly":ml}
 # Maximum retains a serious signal rather than averaging it away. A model alone cannot activate protection.
 score=max(v for v in dimensions.values() if v is not None)
 critical_recipient=recipient_score is not None and recipient_score>=80
 possible_compromise=(not device_known and auth_failures>=2) or (cross>=75 and (not device_known or auth>=49))
 if critical_recipient or possible_compromise or score>=85:
  response="Review"; reason="Analyst review recommended; no account restrictions applied automatically."
 elif score>=45 or (not known and (unfamiliar and ratio>=2)):
  response="Verify"; reason="Additional identity and transaction-intent verification recommended."
 else:
  response="Allow"; reason="No material review signals in available demo data."
 trust=customer.get("trusted_until")
 trusted=bool(trust and datetime.fromisoformat(trust)>dt)
 # Trust reduces routine friction only; no bypass of recipient, authentication or device risk.
 suppressed=False
 if trusted and response=="Verify" and known and (recipient_score or 0)<45 and device_known and auth_failures==0 and cross<45 and score<68:
  response="Allow"; reason="Routine additional check reduced by time-limited Trusted Activity Mode; core checks still active."; suppressed=True
 return {"score":score,"dimensions":dimensions,"signals":sorted(signals,key=lambda s:s["strength"],reverse=True),"response":response,"reason":reason,"coverage":coverage,"possible_compromise":possible_compromise,"trusted_mode_used":suppressed,"model_version":"synthetic-iforest-0.1","level":"Critical" if score>=85 else "High" if score>=65 else "Medium" if score>=45 else "Low"}

def recipient_profile(recipient):
 # Standalone recipient reputation uses same components, with no invented missing-data score.
 if recipient["coverage"]=="Outside network":
  return {"score":None,"level":"Insufficient data","signals":["Outside network: only limited payment metadata available."]}
 checks=[
 (recipient["age_days"] is not None and recipient["age_days"]<30,12,"Recently established account"),
 (recipient["inbound_ratio"] is not None and recipient["inbound_ratio"]>3,22,"Elevated incoming activity"),
 (recipient["sender_count"] is not None and recipient["sender_count"]>25,13,"Unusual sender diversity"),
 (recipient["onward_ratio"] is not None and recipient["onward_ratio"]>.8,18,"Onward-fund activity signal"),
 (recipient["linked_risk"],12,"Linked entity risk signals"),
 (recipient["reported"],28,"Prior report under review")]
 score=bounded(8+sum(p for active,p,_ in checks if active))
 return {"score":score,"level":"Critical" if score>=85 else "High" if score>=65 else "Medium" if score>=45 else "Low","signals":[text for active,_,text in checks if active] or ["No material adverse signals in available synthetic records."]}
