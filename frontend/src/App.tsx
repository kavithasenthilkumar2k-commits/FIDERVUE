import {useState,useEffect,useCallback,useRef} from 'react'
import {LayoutDashboard,Activity,Users,Search,Network,ShieldAlert,Brain,FlaskConical,Settings,Menu,ShieldCheck,RefreshCw,UserRound,Monitor,Smartphone,Bell,Wallet,X,AlertTriangle} from 'lucide-react'
import type {Data,Role,Page,UI} from './types'
import {call} from './services/api'
import {Overview,Monitoring,EntityIntelligence,Investigations,NetworkIntelligence} from './pages/Operations'
import {SecurityCenter} from './pages/Security'
import {CustomerOverview,CustomerTransactions} from './pages/Customer'
import {SystemPage} from './pages/System'
import {Assistant} from './components/Assistant'
import {Onboarding} from './components/Onboarding'
import {PaymentDialog,TransactionDialog} from './components/Dialogs'

const demoUsers=[['CUS-1048','Aarav'],['CUS-2190','Meera'],['CUS-3842','Nikhil'],['CUS-5721','Diya']]
const labels:Record<Page,string>={overview:'Overview',transactions:'Transaction Monitor',alerts:'Fraud Alerts',customers:'Entity Intelligence',recipients:'Recipient Intelligence',cases:'Investigations',network:'Network Intelligence',safe:'Adaptive Safe Mode',engines:'Risk Intelligence',ml:'ML Control Center',lab:'Simulation Lab',admin:'Administration',verification:'Verification & alerts',security:'Security controls'}
const analystItems=[{group:'',items:[{id:'overview',label:'Overview',icon:LayoutDashboard}]},{group:'OPERATIONS',items:[{id:'transactions',label:'Transaction Monitor',icon:Activity},{id:'customers',label:'Entity Intelligence',icon:Users},{id:'cases',label:'Investigations',icon:Search},{id:'network',label:'Network Intelligence',icon:Network},{id:'safe',label:'Adaptive Safe Mode',icon:ShieldAlert}]},{group:'SYSTEM',items:[{id:'engines',label:'Risk Intelligence',icon:Brain},{id:'lab',label:'Simulation Lab',icon:FlaskConical},{id:'admin',label:'Administration',icon:Settings}]}] as const
const customerItems=[{group:'MY BANKING',items:[{id:'overview',label:'Overview',icon:LayoutDashboard},{id:'transactions',label:'My transactions',icon:Wallet},{id:'verification',label:'Verification & alerts',icon:Bell},{id:'security',label:'Security controls',icon:ShieldCheck}]}] as const
const parent=(p:Page)=>p==='alerts'?'transactions':p==='recipients'?'customers':p==='ml'?'engines':p

function Dashboard({onExit}:{onExit:()=>void}){
 const [role,setRole]=useState<Role>('analyst'),[customerId,setCustomerId]=useState('CUS-1048'),[page,setPage]=useState<Page>('overview'),[data,setData]=useState<Data|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false),[drawer,setDrawer]=useState(false),[txId,setTxId]=useState<string|null>(null),[payment,setPayment]=useState(false),[toast,setToast]=useState<{message:string;error:boolean}|null>(null)
 const sequence=useRef(0),refresh=useCallback(async()=>{const n=++sequence.current;try{const x=await call<Data>(role,customerId,'/bootstrap');if(n===sequence.current){setData(x);setError('')}}catch(e){if(n===sequence.current)setError((e as Error).message);throw e}},[role,customerId])
 useEffect(()=>{setData(null);setError('');void refresh().catch(()=>{})},[refresh])
 useEffect(()=>{if(!toast)return;const t=setTimeout(()=>setToast(null),4200);return()=>clearTimeout(t)},[toast])
 const request=useCallback(<T,>(path:string,body?:unknown,method?:string)=>call<T>(role,customerId,path,body,method),[role,customerId])
 async function mutate(path:string,body?:unknown,method?:string){setBusy(true);try{await request(path,body,method);await refresh();setToast({message:'Demo record updated',error:false});return true}catch(e){setToast({message:(e as Error).message,error:true});return false}finally{setBusy(false)}}
 function go(p:Page){if(role==='customer'&&!['overview','transactions','verification','security'].includes(p))p=p==='safe'?'security':p==='alerts'?'verification':'overview';setPage(p);setDrawer(false);setTxId(null);window.scrollTo({top:0,behavior:'instant'})}
 function switchRole(r:Role){if(role===r)return;setRole(r);setPage('overview');setDrawer(false);setTxId(null);setPayment(false);setData(null)}
 const closeTx=useCallback(()=>setTxId(null),[]),closePayment=useCallback(()=>setPayment(false),[])
 const current=data&&data.actor.role===role&&(role==='analyst'||data.actor.customer_id===customerId)?data:null
 const ui: UI|null=current?{data:current,role,customerId,go,openTx:setTxId,openPayment:()=>setPayment(true),mutate,request,busy,refresh}:null
 const nav=role==='analyst'?analystItems:customerItems
 return <div className="shell"><aside className={'sidebar '+(drawer?'open':'')}><div className="brand"><div className="brandmark"><ShieldCheck size={25} strokeWidth={2.6}/></div><div><div className="wordmark">FIDERVUE</div><span>FINANCIAL SECURITY</span></div><button className="mobile-close iconbtn" onClick={()=>setDrawer(false)} aria-label="Close navigation"><X size={20}/></button></div>
 <nav className="nav-main" aria-label="Main navigation">{nav.map((group,gi)=><div key={gi}>{group.group&&<div className="nav-label">{group.group}</div>}{group.items.map(item=>{const Icon=item.icon;const selected=parent(page)===item.id;return <div key={item.id}><button className={'nav-item '+(selected?'active':'')} onClick={()=>go(item.id)} aria-current={page===item.id?'page':undefined}><Icon size={18}/><span>{item.label}</span>{item.id==='verification'&&<span className="count">{current?.summary.alerts??'–'}</span>}</button>{role==='analyst'&&item.id==='transactions'&&<button className={'nav-item sublink '+(page==='alerts'?'sub-active':'')} onClick={()=>go('alerts')} aria-current={page==='alerts'?'page':undefined}><Bell size={14}/><span>Fraud Alerts</span><span className="count">{current?.summary.alerts??'–'}</span></button>}</div>})}</div>)}</nav>
 <div className="sidefoot"><span className="dot"/> Local demo environment<p>Fictional data · No live connections</p><span className="micro">v0.6 · Batches A–F</span><button className="textlink welcome-return" onClick={onExit}>Return to welcome</button></div></aside>{drawer&&<button className="mobile-overlay" aria-label="Close navigation" onClick={()=>setDrawer(false)}/>}
 <div className="workspace"><header className="topbar"><div className="top-left"><button className="mobile-menu iconbtn" aria-label="Open navigation" onClick={()=>setDrawer(true)}><Menu size={23}/></button><span className="mobile-brand">FIDERVUE</span><span className="breadcrumb">{role==='analyst'?'Risk operations':'My banking'} <span>›</span> <strong>{role==='customer'&&page==='transactions'?'My transactions':labels[page]}</strong></span></div><div className="header-actions"><div className="mode-switch" aria-label="Switch demo interface"><button className={role==='analyst'?'selected':''} onClick={()=>switchRole('analyst')} disabled={busy} title="Institution view"><Monitor size={15}/><span>Institution</span></button><button className={role==='customer'?'selected':''} onClick={()=>switchRole('customer')} disabled={busy} title="Customer view"><UserRound size={15}/><span>Customer</span></button></div>{role==='customer'&&<select className="persona" aria-label="Choose demo customer" value={customerId} onChange={e=>{setCustomerId(e.target.value);setTxId(null);setPayment(false);setData(null)}} disabled={busy}>{demoUsers.map(([id,name])=><option key={id} value={id}>{name}</option>)}</select>}<button className="iconbtn refresh-btn" title="Refresh data" aria-label="Refresh data" onClick={()=>void refresh().catch(()=>{})} disabled={busy}><RefreshCw size={17}/></button></div></header>
 <main className="content">
 {!ui?<div className="loading-panel">{error?<><AlertTriangle size={32}/><h2>Unable to connect to FIDERVUE</h2><p>{error}</p><button className="btn primary" onClick={()=>void refresh().catch(()=>{})}>Retry connection</button></>:<><div className="spinner"/><h2>Loading local financial records</h2></>}</div>:<>
 {role==='analyst'?(page==='overview'?<Overview ui={ui}/>:page==='transactions'||page==='alerts'?<Monitoring ui={ui} page={page}/>:page==='customers'||page==='recipients'?<EntityIntelligence ui={ui} page={page}/>:page==='cases'?<Investigations ui={ui}/>:page==='network'?<NetworkIntelligence ui={ui}/>:page==='safe'?<SecurityCenter ui={ui}/>:<SystemPage ui={ui} page={page}/>):(page==='overview'?<CustomerOverview ui={ui}/>:page==='transactions'||page==='verification'?<CustomerTransactions ui={ui} verification={page==='verification'}/>:<SecurityCenter ui={ui}/>)}
 <footer className="footer"><span>FIDERVUE • Carbon edition</span><span>Simulated financial environment · Risk indicators are not fraud findings</span></footer></>}
 </main></div>
 {ui&&<Assistant key={role+'-'+customerId} ui={ui}/>}
 {ui&&payment&&<PaymentDialog ui={ui} close={closePayment}/>}
 {ui&&txId&&<TransactionDialog ui={ui} id={txId} close={closeTx}/>}
 {toast&&<div role="status" className={'toast '+(toast.error?'error':'success')}>{toast.message}<button className="iconbtn" aria-label="Dismiss notification" onClick={()=>setToast(null)}><X size={17}/></button></div>}
 </div>
}
function App(){
 const [started,setStarted]=useState(false)
 return started?<Dashboard onExit={()=>{setStarted(false);window.scrollTo(0,0)}}/>:<Onboarding onStart={()=>{setStarted(true);window.scrollTo(0,0)}}/>
}
export default App
