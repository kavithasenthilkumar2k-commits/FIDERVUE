from pydantic import BaseModel, Field
from typing import Literal

class Payment(BaseModel):
 customer_id:str
 instrument_id:str
 recipient_id:str
 amount:float=Field(gt=0,le=10000000,allow_inf_nan=False)
 device_known:bool=True
 auth_failures:int=Field(default=0,ge=0,le=5)

class Verification(BaseModel):
 intent:Literal["Recognize","Dispute"]
 confirmation:str=Field(max_length=12)

class Review(BaseModel):
 action:Literal["Approve","Decline","Request verification","Keep reviewing"]
 note:str=Field(min_length=3,max_length=1000)

class CaseCreate(BaseModel):
 alert_id:str
 title:str=Field(min_length=3,max_length=160)

class CaseUpdate(BaseModel):
 status:Literal["Open","In progress","Resolved"]
 note:str=Field(min_length=3,max_length=1000)

class SecurityRequest(BaseModel):
 customer_id:str
 instrument_ids:list[str]=Field(min_length=1,max_length=7)
 action:Literal["Restrict","Restore"]
 reason:str=Field(min_length=3,max_length=500)
 confirmation:str=Field(default="",max_length=12)

class RequestConfirm(BaseModel):
 decision:Literal["Confirm","Deny"]
 confirmation:str=Field(max_length=12)

class SecurityDecision(BaseModel):
 decision:Literal["Approve","Reject"]
 note:str=Field(min_length=3,max_length=1000)

class Trust(BaseModel):
 duration:Literal["hour","six","today"]
 confirmation:str=Field(max_length=12)

class AssistantQuery(BaseModel):
 message:str=Field(min_length=1,max_length=500)

class SimulationRequest(BaseModel):
 scenario:Literal["routine","recipient","device","cross_channel","external","trusted_critical"]

class ConnectorState(BaseModel):
 enabled:bool
