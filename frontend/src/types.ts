export type Role = 'analyst' | 'customer'
export type Page = 'overview'|'transactions'|'alerts'|'customers'|'recipients'|'cases'|'network'|'safe'|'engines'|'ml'|'lab'|'admin'|'verification'|'security'
export interface Signal { category:string; description:string; strength:number }
export interface Risk { score:number; dimensions:Record<string,number|null>; signals:Signal[]; response:string; reason:string; coverage:string; possible_compromise:boolean; trusted_mode_used:boolean; model_version:string; level:string }
export interface Transaction { id:string; customer_id:string; customer_name:string; instrument_id:string; instrument_label:string; channel:string; recipient_id:string; recipient_name:string; amount:number; device_known:number; auth_failures:number; created_at:string; risk:Risk; status:string; verification:string; response:string; reason:string; alert_id:string|null; alert_status:string|null }
export interface Customer { id:string; name:string; baseline:number; city:string; trusted_until:string|null; trusted_active:boolean; trusted_device:string; risk_score:number }
export interface Instrument { id:string;customer_id:string;channel:string;label:string;state:string }
export interface Recipient {id:string;name:string;coverage:string;age_days?:number|null;inbound_ratio?:number|null;sender_count?:number|null;onward_ratio?:number|null;linked_risk?:number|null;reported?:number|null;notes?:string;profile?:{score:number|null;level:string;signals:string[]}}
export interface Case {id:string;alert_id:string;transaction_id:string;customer_id:string;recipient_id:string;title:string;status:string;created_at:string;payment_status:string;notes:{id:number;note:string;created_at:string}[]}
export interface SecurityRequest {id:string;customer_id:string;instrument_ids:string[];action:string;status:string;reason:string;verified:number;created_at:string;review_note:string|null;reviewed_at:string|null}
export interface Audit {id:number;actor:string;action:string;entity:string;detail:string;created_at:string}
export interface Data {actor:{role:Role;customer_id:string};customers:Customer[];instruments:Instrument[];recipients:Recipient[];transactions:Transaction[];cases:Case[];requests:SecurityRequest[];audit:Audit[];summary:{transactions:number;alerts:number;critical:number;exposure:number;protected:number;restricted:number;review_requests:number;trusted:number;approved:number}}
export interface AssistantItem {id:string;amount:number;channel:string;recipient_name:string;status:string;created_at:string}
export interface AssistantReply {text:string;items?:AssistantItem[];action?:string;action_label?:string}
export interface UI {
 data:Data; role:Role; customerId:string;
 go:(page:Page)=>void; openTx:(id:string)=>void; openPayment:()=>void;
 mutate:(path:string,body?:unknown,method?:string)=>Promise<boolean>;
 request:<T>(path:string,body?:unknown,method?:string)=>Promise<T>;
 busy:boolean; refresh:()=>Promise<void>;
}
export interface Scenario {id:string;title:string;description:string;expected:string}
export interface SimStep {channel:string;recipient:string;amount:number;status:string;risk:Risk}
export interface SimRun {id:string;scenario:string;created_at:string;result:{title:string;description:string;expected:string;actual:string;matched:boolean;steps:SimStep[];restricted:number;mode:string}}
export interface LabData {scenarios:Scenario[];runs:SimRun[]}
export interface Evaluation {id:string;created_at:string;result:{total:number;normal:number;anomalous:number;tp:number;tn:number;fp:number;fn:number;precision:number;recall:number;accuracy:number;false_positive_rate:number;model_version:string;dataset:string;method:string}}
export interface MLData {model:{name:string;version:string;training_samples:number;features:string[];training:string};runs:Evaluation[]}
export interface Connector {id:string;channel:string;enabled:number;checked_at:string|null}
export interface ConnectorsData {connectors:Connector[];mode:string}
