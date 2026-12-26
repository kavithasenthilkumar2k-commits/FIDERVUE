from fastapi import Header, HTTPException
from dataclasses import dataclass

@dataclass(frozen=True)
class Actor:
 role:str
 customer_id:str
 @property
 def name(self): return "DEMO-ANALYST" if self.role=="analyst" else self.customer_id

def actor(x_demo_role: str=Header("analyst"), x_demo_customer:str=Header("CUS-1048")):
 if x_demo_role not in ("analyst","customer"):
  raise HTTPException(403,"Invalid simulated role")
 return Actor(x_demo_role,x_demo_customer)

def analyst(a):
 if a.role!="analyst": raise HTTPException(403,"Demo analyst permission required")

def customer_access(a,cid):
 if a.role=="customer" and a.customer_id!=cid: raise HTTPException(403,"Cannot access another customer's data")
