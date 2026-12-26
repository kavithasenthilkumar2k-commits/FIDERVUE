from datetime import datetime, timedelta, timezone
import random
from .db import one, audit
from .services.transactions import create_transaction

def seed(con):
 customers=[
 ("CUS-1048","Aarav (demo)",12000,"Chennai",None,"Device A"),
 ("CUS-2190","Meera (demo)",10000,"Bengaluru",None,"Device B"),
 ("CUS-3842","Nikhil (demo)",16000,"Mumbai",None,"Device C"),
 ("CUS-5721","Diya (demo)",7500,"Pune",None,"Device D"),
 ]
 con.executemany("INSERT INTO customers VALUES(?,?,?,?,?,?)",customers)
 for cid,*_ in customers:
  for suffix,channel,label in [("U","UPI","UPI •••• 4831"),("D","Debit card","Debit •••• 6720"),("C1","Credit card","Credit •••• 1904"),("C2","Credit card","Credit •••• 8275"),("B","Bank transfer","Account •••• 3402"),("W","Wallet","Wallet •••• 0521"),("N","Internet banking","Net banking •••• 0148")]:
   con.execute("INSERT INTO instruments VALUES(?,?,?,?,?)",(f"{cid}-{suffix}",cid,channel,label,"Active"))
 recipients=[
 ("R-0915","Groceries & essentials","Participating institution",1100,1.0,8,.25,0,0,"Established fictional merchant."),
 ("R-1042","Utility services","Participating institution",1400,1.3,12,.20,0,0,"Established fictional service."),
 ("R-2371","Family transfer","Participating institution",800,1.2,5,.2,0,0,"Synthetic personal beneficiary."),
 ("R-8821","Recipient 8821","Participating institution",12,7.2,54,.92,1,1,"Multiple independent risk signals; not a fraud finding."),
 ("R-4072","Recipient 4072","Connected network",120,3.9,31,.70,1,0,"Connected institution; reduced coverage."),
 ("R-6300","External recipient","Outside network",None,None,None,None,None,None,"Limited metadata; unrated."),
 ]
 con.executemany("INSERT INTO recipients VALUES(?,?,?,?,?,?,?,?,?,?)",recipients)
 rng=random.Random(25)
 current=datetime.now(timezone.utc)
 for c in customers:
  cid=c[0]; customer=one(con,"SELECT * FROM customers WHERE id=?",(cid,))
  for i in range(9):
   at=(current-timedelta(days=5-i//3,hours=10-i%3*3)).isoformat()
   instrument=one(con,"SELECT * FROM instruments WHERE id=?",(cid+["-U","-D","-C1"][i%3],))
   recipient=one(con,"SELECT * FROM recipients WHERE id=?",(["R-0915","R-1042","R-2371"][i%3],))
   create_transaction(con,customer,instrument,recipient,round(customer["baseline"]*rng.uniform(.3,.95)),True,0,at,txid=f"TX-{cid[-4:]}-{i:02d}")
 # Twelve initial flags: intentional, reviewable fictional scenarios.
 for i in range(12):
  cid=customers[i%4][0]
  customer=one(con,"SELECT * FROM customers WHERE id=?",(cid,))
  instrument=one(con,"SELECT * FROM instruments WHERE id=?",(cid+["-U","-D","-C1","-B"][i//4],))
  recipient=one(con,"SELECT * FROM recipients WHERE id=?",("R-8821" if i<6 else "R-4072",))
  amount=18500+i*2700 if i<6 else round(customer["baseline"]*(1.3 if i%2 else 1.8))
  known=i%3==0 if i<6 else i%2==1
  failures=(0 if known else 2) if i<6 else (0 if known else 1)
  create_transaction(con,customer,instrument,recipient,amount,known,failures,(current-timedelta(minutes=105-i*7)).isoformat(),txid=f"TX-DEMO-{i+1:02d}")
 # Seed two real case records linked to outstanding alerts.
 for i,alert in enumerate(con.execute("SELECT id FROM alerts ORDER BY created_at DESC LIMIT 2").fetchall()):
  con.execute("INSERT INTO cases VALUES(?,?,?,?,?)",(f"CASE-410{i+1}",alert["id"],"Review flagged payment","Open",current.isoformat()))
 audit(con,"SYSTEM","Demo initialized","FIDERVUE","Fictional accounts, payment history and review queue created")
