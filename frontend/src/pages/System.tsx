import {useEffect,useState} from 'react'
import {Play,CheckCircle2,RefreshCw,ShieldCheck,Download,FlaskConical} from 'lucide-react'
import type {UI,Page,LabData,SimRun,MLData,Evaluation,ConnectorsData,Connector} from '../types'
import {PageTitle,Panel,Pair,Notice,Tabs,Metric,date,Empty,RiskSummary,Badge,money,SearchBox} from '../components/Shared'

function LoadState({error,retry}:{error:string;retry:()=>void}){return <Panel><div className="panel-body">{error?<><Notice>{error}</Notice><button className="btn" onClick={retry}>Retry</button></>:<p className="subtitle">Loading local records…</p>}</div></Panel>}

function SimulationLab({ui}:{ui:UI}){
 const [data,setData]=useState<LabData|null>(null),[selected,setSelected]=useState('routine'),[active,setActive]=useState<SimRun|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[suite,setSuite]=useState<SimRun[]>([])
 const load=async()=>{try{setData(await ui.request<LabData>('/lab'));setError('')}catch(e){setError((e as Error).message)}}
 useEffect(()=>{void load()},[ui.request])
 async function execute(ids:string[]){
  setBusy(true);setError('');setSuite([])
  try{const completed:SimRun[]=[];for(const scenario of ids){const r=await ui.request<SimRun>('/lab/run',{scenario});completed.push(r);setActive(r);setSuite([...completed])}
   await load();await ui.refresh()
  }catch(e){setError((e as Error).message);await load()}finally{setBusy(false)}
 }
 const choice=data?.scenarios.find(s=>s.id===selected),result=active?.result
 return <><PageTitle eyebrow="SYSTEM" title="Simulation Lab" desc="Run predefined, isolated synthetic scenarios through the actual hybrid risk engine."/>
 <Notice>Scenario records are generated in a separate, temporary test database. They cannot change customer transactions, instruments or review alerts. These are controlled demonstrations, not proof of real-world fraud detection.</Notice>
 {!data?<LoadState error={error} retry={()=>void load()}/>:<>
 <div className="split"><Panel title="Scenario library" sub="Choose one scenario or run the entire fixed test suite"><div className="panel-body"><div className="scenario-list">{data.scenarios.map(s=><button className={'scenario-choice '+(selected===s.id?'selected':'')} key={s.id} onClick={()=>setSelected(s.id)} disabled={busy}><div><strong>{s.title}</strong><span>{s.description}</span></div><Badge value={s.expected}/></button>)}</div></div></Panel>
 <Panel title="Run scenario" sub={choice?.title}><div className="panel-body form"><Pair label="Expected recommendation" value={choice?.expected||'—'}/><p className="subtitle">{choice?.description}</p><button className="btn primary" disabled={busy||!choice} onClick={()=>void execute([selected])}><Play size={17}/>{busy?'Running…':'Run selected scenario'}</button><button className="btn" disabled={busy} onClick={()=>void execute(data.scenarios.map(s=>s.id))}><FlaskConical size={17}/>Run all scenarios</button>{suite.length>0&&<><Pair label="Scenarios completed" value={suite.length}/><Pair label="Recommendations matched" value={suite.filter(s=>s.result.matched).length+' / '+suite.length}/></>}{error&&<Notice>{error}</Notice>}</div></Panel></div>
 {result&&<Panel title={result.title} sub={active?.id} action={<Badge value={result.matched?'Matched expectation':'Unexpected result'}/>}><div className="panel-body"><div className="stats"><Metric label="Expected" value={result.expected} note="Predefined test expectation"/><Metric label="Actual" value={result.actual} note="Real scoring response" color={result.matched?'green':'red'}/><Metric label="Test payments" value={result.steps.length} note="Isolated records"/><Metric label="Automatic restrictions" value={result.restricted} note="No account changes" color="green"/></div><div className="split"><div><h3>Scenario sequence</h3>{result.steps.map((s,i)=><div className="lab-step" key={i}><div className="between"><strong>{i+1}. {s.channel} · {money(s.amount)}</strong><Badge value={s.status}/></div><span className="subtitle">{s.recipient}</span><div className="between"><span className="micro">Risk indicator {s.risk.score}/100</span><Badge value={s.risk.level}/></div></div>)}<h3>Final assessment signals</h3><ul className="signals">{result.steps.at(-1)?.risk.signals.map((s,i)=><li key={i}><strong>{s.category}</strong> — {s.description}</li>)}</ul></div><RiskSummary risk={result.steps[result.steps.length-1].risk}/></div></div></Panel>}
 <Panel title="Scenario history" sub="Select a completed run to inspect its evidence">{data.runs.length?<div className="table-wrap"><table><thead><tr><th>Run</th><th>Scenario</th><th>Expected</th><th>Actual</th><th>Result</th><th>Time</th><th>Action</th></tr></thead><tbody>{data.runs.map(r=><tr key={r.id}><td>{r.id}</td><td>{r.result.title}</td><td>{r.result.expected}</td><td>{r.result.actual}</td><td><Badge value={r.result.matched?'Matched':'Mismatch'}/></td><td>{date(r.created_at)}</td><td><button className="textlink" onClick={()=>setActive(r)}>Inspect</button></td></tr>)}</tbody></table></div>:<Empty text="Run a scenario to populate this history."/>}</Panel>
 </>}</>
}

function MLControl({ui}:{ui:UI}){
 const [data,setData]=useState<MLData|null>(null),[active,setActive]=useState<Evaluation|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const load=async()=>{try{const x=await ui.request<MLData>('/ml/evaluations');setData(x);setActive(old=>old||x.runs[0]||null);setError('')}catch(e){setError((e as Error).message)}}
 useEffect(()=>{void load()},[ui.request])
 async function evaluate(){setBusy(true);setError('');try{const run=await ui.request<Evaluation>('/ml/evaluate',{});setActive(run);await load();await ui.refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 const r=active?.result,pct=(n:number)=>Math.round(n*1000)/10+'%'
 return <><PageTitle eyebrow="SYSTEM" title="ML Control Center" desc="Inspect and evaluate the synthetic anomaly model."><button className="btn primary" disabled={busy||!data} onClick={()=>void evaluate()}><Play size={16}/>{busy?'Evaluating…':'Run model evaluation'}</button></PageTitle><Tabs current="ml" items={[{id:'engines',label:'Risk Engines'},{id:'ml',label:'ML Control Center'}]} go={ui.go}/>
 <Notice>This model uses synthetic data only. Metrics describe detection of generated anomaly examples, not real fraud or the complete hybrid decision policy. No model is automatically retrained or deployed.</Notice>{!data?<LoadState error={error} retry={()=>void load()}/>:<>
 <div className="split"><Panel title="Current model"><div className="panel-body"><Pair label="Technique" value={data.model.name}/><Pair label="Version" value={data.model.version}/><Pair label="Training samples" value={data.model.training_samples.toLocaleString('en-IN')}/><Pair label="Status" value={<Badge value="Active"/>}/><p className="subtitle">{data.model.training}</p></div></Panel><Panel title="Model inputs"><div className="panel-body"><ul className="signals">{data.model.features.map(s=><li key={s}>{s}</li>)}</ul></div></Panel></div>
 {error&&<Notice>{error}</Notice>}
 {r?<><div className="stats"><Metric label="Precision" value={pct(r.precision)} note="Flagged samples labeled anomalous" color="green"/><Metric label="Recall" value={pct(r.recall)} note="Synthetic anomalies detected"/><Metric label="Accuracy" value={pct(r.accuracy)} note={r.total+' labeled holdout samples'}/><Metric label="False positive rate" value={pct(r.false_positive_rate)} note="Normal samples flagged" color="red"/></div><Panel title="Confusion matrix" sub={r.dataset}><div className="panel-body"><div className="confusion-grid"><span/><strong>Predicted normal</strong><strong>Predicted anomaly</strong><strong>Actual normal</strong><div className="matrix-cell valid">{r.tn}<span>True negatives</span></div><div className="matrix-cell warning">{r.fp}<span>False positives</span></div><strong>Actual anomaly</strong><div className="matrix-cell warning">{r.fn}<span>False negatives</span></div><div className="matrix-cell valid">{r.tp}<span>True positives</span></div></div><p className="subtitle">{r.method}</p></div></Panel></>:<Panel title="Evaluation results"><Empty text="Run model evaluation to calculate metrics on the separate synthetic holdout dataset."/></Panel>}
 <Panel title="Evaluation history">{data.runs.length?<div className="table-wrap"><table><thead><tr><th>Run</th><th>Time</th><th>Samples</th><th>Precision</th><th>Recall</th><th>False positive rate</th><th>Action</th></tr></thead><tbody>{data.runs.map(e=><tr key={e.id}><td>{e.id}</td><td>{date(e.created_at)}</td><td>{e.result.total}</td><td>{pct(e.result.precision)}</td><td>{pct(e.result.recall)}</td><td>{pct(e.result.false_positive_rate)}</td><td><button className="textlink" onClick={()=>setActive(e)}>Inspect</button></td></tr>)}</tbody></table></div>:<Empty text="No model evaluations recorded yet."/>}</Panel>
 </>}</>
}

function Administration({ui}:{ui:UI}){
 const [data,setData]=useState<ConnectorsData|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState(''),[search,setSearch]=useState('')
 const load=async()=>{try{setData(await ui.request<ConnectorsData>('/admin/connectors'));setError('')}catch(e){setError((e as Error).message)}}
 useEffect(()=>{void load()},[ui.request])
 async function action(c:Connector,op:'state'|'check'){setBusy(true);setError('');setMessage('');try{
  if(op==='state'){await ui.request('/admin/connectors/'+c.id+'/state',{enabled:!c.enabled});setMessage(c.channel+(c.enabled?' simulator paused':' simulator resumed'))}
  else {const r=await ui.request<{instrument_count:number;message:string}>('/admin/connectors/'+c.id+'/check',{});setMessage(c.channel+': '+r.instrument_count+' instruments. '+r.message)}
  await load();await ui.refresh()
 }catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 async function reset(){if(window.confirm('Reset all local FIDERVUE demo data, scenario history and model evaluations?')){setBusy(true);if(await ui.mutate('/demo/reset',{})){setMessage('Demo records and simulated connectors restored.');await load()}setBusy(false)}}
 const logs=ui.data.audit.filter(a=>[a.actor,a.action,a.entity,a.detail].join(' ').toLowerCase().includes(search.toLowerCase()))
 function download(){const quote=(s:unknown)=>{let v=String(s??'');if(/^[=+\-@]/.test(v))v="'"+v;return '"'+v.replaceAll('"','""')+'"'};const csv=[['Time','Actor','Action','Entity','Details'],...logs.map(a=>[a.created_at,a.actor,a.action,a.entity,a.detail])].map(row=>row.map(quote).join(',')).join('\r\n');const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));let link=document.createElement('a');link.href=url;link.download='FIDERVUE-audit.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 return <><PageTitle eyebrow="SYSTEM" title="Administration" desc="Manage local simulated integrations, review audit records and reset the demo."/>
 <Notice>No live banking APIs are connected. Connector controls govern only the demo's local payment-evaluation input; they do not block real payments or restrict accounts.</Notice>
 <div className="split"><Panel title="Local integration status"><div className="panel-body"><Pair label="FastAPI service" value={<Badge value="Healthy"/>}/><Pair label="SQLite persistence" value={<Badge value="Active"/>}/><Pair label="Banking connections" value="Simulated only"/><Pair label="Authentication" value="Demo role switching"/></div></Panel><Panel title="Reset demo records"><div className="panel-body"><p className="subtitle">Restore the initial 12-alert dataset and clear local workflow, scenario and model evaluation history.</p><button className="btn danger" disabled={busy||ui.busy} onClick={()=>void reset()}>Reset demo data</button></div></Panel></div>
 <Panel title="Simulated connector registry" sub="Check local instrument coverage or pause/resume simulated ingestion">{!data?<LoadState error={error} retry={()=>void load()}/>:<><div className="table-wrap"><table><thead><tr><th>Payment channel</th><th>Mode</th><th>State</th><th>Last local check</th><th>Controls</th></tr></thead><tbody>{data.connectors.map(c=><tr key={c.id}><td><strong>{c.channel}</strong></td><td>Simulated</td><td><Badge value={c.enabled?'Active':'Paused'}/></td><td>{c.checked_at?date(c.checked_at):'Not checked'}</td><td><div className="toolbar left"><button className="btn" disabled={busy} onClick={()=>void action(c,'check')}><RefreshCw size={14}/> Check</button><button className="btn" disabled={busy} onClick={()=>void action(c,'state')}>{c.enabled?'Pause':'Resume'}</button></div></td></tr>)}</tbody></table></div>{(message||error)&&<div className="panel-body"><Notice>{error||message}</Notice></div>}</>}</Panel>
 <Panel title="Audit history" sub="Latest local workflow and system events" action={<button className="btn" onClick={download} disabled={!logs.length}><Download size={16}/> Export CSV</button>}><div className="panel-body"><SearchBox value={search} onChange={setSearch} placeholder="Filter audit records"/></div>{logs.length?<div className="table-wrap"><table><thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Entity</th><th>Details</th></tr></thead><tbody>{logs.map(a=><tr key={a.id}><td>{date(a.created_at)}</td><td>{a.actor}</td><td>{a.action}</td><td>{a.entity}</td><td>{a.detail}</td></tr>)}</tbody></table></div>:<Empty text="No audit records match your search."/>}</Panel></>
}

const engines=[
 ['Sender behaviour','Compare the payment with the customer’s normal amount and previously observed beneficiaries.'],
 ['Recipient reputation','Independent account age, inbound activity and sender diversity signals; limited coverage is unrated.'],
 ['Transaction patterns','Review value, unfamiliar beneficiaries and recent activity in context.'],
 ['Device and authentication','Separate indicators flag unfamiliar devices and unsuccessful authentication events.'],
 ['Cross-channel activity','Correlate observed activity across linked instruments for the same customer.'],
 ['Network intelligence','Review synthetic links to recipients with outstanding risk signals.'],
 ['ML anomaly detection','Combine the trained synthetic anomaly model with explainable rules.'],
]
export function SystemPage({ui,page}:{ui:UI;page:Page}){
 if(page==='ml')return <MLControl ui={ui}/>
 if(page==='lab')return <SimulationLab ui={ui}/>
 if(page==='engines')return <><PageTitle eyebrow="SYSTEM" title="Risk Intelligence" desc="Explainable hybrid risk assessment across independent signals."/><Tabs current="engines" items={[{id:'engines',label:'Risk Engines'},{id:'ml',label:'ML Control Center'}]} go={ui.go}/><div className="feature-grid">{engines.map(([name,description])=><Panel title={name} key={name}><div className="panel-body"><Badge value="Active"/><p className="subtitle">{description}</p></div></Panel>)}</div><Notice>Scores recommend allowance, additional verification or human review. Risk indicators are not fraud findings, and no score automatically restricts an instrument.</Notice></>
 return <Administration ui={ui}/>
}
