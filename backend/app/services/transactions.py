import json
from ..db import now,uid,audit,one
from .risk import assess

def create_transaction(con,customer,instrument,recipient,amount,device_known,auth_failures,at=None,txid=None):
 at=at or now(); txid=txid or uid("TX")
 risk=assess(con,customer,recipient,amount,instrument["channel"],device_known,auth_failures,at)
 response=risk["response"]
 status={"Allow":"Allowed","Verify":"Verification required","Review":"Under review"}[response]
 con.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(txid,customer["id"],instrument["id"],recipient["id"],amount,int(device_known),auth_failures,at,json.dumps(risk),status,"Not required" if response=="Allow" else "Pending",response,risk["reason"]))
 if response!="Allow":
  alert_id=uid("AL")
  con.execute("INSERT INTO alerts(id,transaction_id,status,created_at,note) VALUES(?,?,?,?,?)",(alert_id,txid,"Open",at,""))
 audit(con,customer["id"],"Payment evaluated",txid,f"{response}; synthetic risk score {risk['score']}")
 return txid,risk,status
