"""Deterministic, isolated synthetic scenarios and holdout evaluation. No attack bot, no real transactions."""
import sqlite3
from datetime import datetime, timedelta, timezone
import numpy as np
from ..db import SCHEMA, one
from .transactions import create_transaction
from .risk import anomaly_model

SCENARIOS = {
 "routine": {"title":"Everyday payment","description":"Established beneficiary, familiar device and routine payment.","expected":"Allow"},
 "recipient":{"title":"Recipient risk signals","description":"Recipient with multiple independent synthetic inbound and network signals.","expected":"Review"},
 "device":{"title":"Unrecognized device","description":"Routine payment from a device not recognized by the fictional provider.","expected":"Verify"},
 "cross_channel":{"title":"Cross-channel activity","description":"Several synthetic transactions across linked instruments with a reported authentication concern.","expected":"Review"},
 "external":{"title":"Limited recipient coverage","description":"Unrated external recipient; no conclusion from missing data.","expected":"Allow"},
 "trusted_critical":{"title":"Trusted mode with critical signals","description":"Active trusted mode does not override serious recipient review.","expected":"Review"},
}

def run_scenario(scenario):
 spec=SCENARIOS[scenario]
 con=sqlite3.connect(":memory:")
 con.row_factory=sqlite3.Row
 try:
  con.executescript(SCHEMA)
  at=datetime(2026,1,15,12,0,tzinfo=timezone.utc)
  trusted=(at+timedelta(hours=1)).isoformat() if scenario=="trusted_critical" else None
  con.execute("INSERT INTO customers VALUES(?,?,?,?,?,?)",("SIM-C","Synthetic test customer",12000,"Demo",trusted,"Synthetic device"))
  for key,channel in [("U","UPI"),("D","Debit card"),("C","Credit card"),("B","Bank transfer")]:
   con.execute("INSERT INTO instruments VALUES(?,?,?,?,?)",(key,"SIM-C",channel,"Test "+channel,"Active"))
  for r in [
   ("KNOWN","Established test beneficiary","Participating institution",1100,1.0,8,.25,0,0,"Synthetic fixture"),
   ("RISK","Test recipient with independent signals","Participating institution",12,7.2,54,.92,1,1,"Synthetic fixture"),
   ("EXT","External test beneficiary","Outside network",None,None,None,None,None,None,"Unrated")
  ]:con.execute("INSERT INTO recipients VALUES(?,?,?,?,?,?,?,?,?,?)",r)
  customer=one(con,"SELECT * FROM customers")
  def add(inst,rec,amount,known=True,fail=0,offset=0):
   i=one(con,"SELECT * FROM instruments WHERE id=?",(inst,))
   r=one(con,"SELECT * FROM recipients WHERE id=?",(rec,))
   tx,risk,status=create_transaction(con,customer,i,r,amount,known,fail,(at+timedelta(minutes=offset)).isoformat())
   return {"channel":i["channel"],"recipient":r["name"],"amount":amount,"status":status,"risk":risk}
  # Establish a normal history independent of each scenario.
  add("U","KNOWN",4000,offset=-1440)
  if scenario=="routine":results=[add("U","KNOWN",5000)]
  elif scenario in ("recipient","trusted_critical"):results=[add("U","RISK",25000)]
  elif scenario=="device":results=[add("U","KNOWN",7000,known=False)]
  elif scenario=="cross_channel":results=[add("U","KNOWN",6000,offset=-8),add("D","KNOWN",6000,offset=-5),add("C","KNOWN",6000,offset=-2),add("B","KNOWN",6000,known=False,fail=1)]
  else:results=[add("U","EXT",3000)]
  actual=results[-1]["risk"]["response"]
  return {"title":spec["title"],"description":spec["description"],"expected":spec["expected"],"actual":actual,"matched":actual==spec["expected"],"steps":results,"restricted":0,"mode":"Isolated synthetic scenario"}
 finally:con.close()

def evaluate_model():
 # Independent deterministic holdout, distinct RNG seed from training.
 # Labels mean generated normal/anomalous feature distributions, not fraud.
 rng=np.random.default_rng(2026)
 normal_n, anomalous_n=240,120
 normal=np.column_stack([
  np.clip(rng.lognormal(-.1,.47,normal_n),.05,3.8),
  rng.binomial(1,.035,normal_n),rng.binomial(2,.025,normal_n),
  rng.poisson(.65,normal_n),rng.binomial(1,.05,normal_n),
  np.clip(rng.normal(12,8,normal_n),0,45)/100
 ])
 abnormal=np.column_stack([
  np.clip(rng.lognormal(.85,.60,anomalous_n),.05,15),
  rng.binomial(1,.55,anomalous_n),rng.integers(0,6,anomalous_n),
  rng.poisson(4,anomalous_n),rng.binomial(1,.6,anomalous_n),
  np.clip(rng.normal(60,24,anomalous_n),0,100)/100
 ])
 x=np.concatenate([normal,abnormal]); y=np.concatenate([np.zeros(normal_n,dtype=int),np.ones(anomalous_n,dtype=int)])
 predicted=(anomaly_model().predict(x)==-1).astype(int)
 tn=int(((y==0)&(predicted==0)).sum());fp=int(((y==0)&(predicted==1)).sum())
 fn=int(((y==1)&(predicted==0)).sum());tp=int(((y==1)&(predicted==1)).sum())
 def div(a,b):return round(a/b,4) if b else 0.0
 return {"total":len(y),"normal":normal_n,"anomalous":anomalous_n,"tp":tp,"tn":tn,"fp":fp,"fn":fn,"precision":div(tp,tp+fp),"recall":div(tp,tp+fn),"accuracy":div(tp+tn,len(y)),"false_positive_rate":div(fp,fp+tn),"model_version":"synthetic-iforest-0.1","dataset":"Synthetic holdout seed 2026; generated labels, not real fraud","method":"Isolation Forest native novelty decision; separate from combined risk response"}
