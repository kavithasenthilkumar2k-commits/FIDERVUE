import {useEffect,useRef, type ReactNode} from 'react'
import {X,ChevronRight,AlertTriangle,Search} from 'lucide-react'
import type {Transaction,Risk,Page} from '../types'
export const money=(n:number)=>'₹'+n.toLocaleString('en-IN',{maximumFractionDigits:2})
export const date=(v:string)=>new Date(v).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'})
export function Badge({value}:{value:string}){
 const v=value.toLowerCase()
 const color=/critical|high|restricted|declined|disputed/.test(v)?'red':/review|pending|medium|verification|required|open|progress/.test(v)?'amber':/allowed|approved|active|low|resolved|recognized|healthy/.test(v)?'green':'blue'
 return <span className={'badge '+color}><i/>{value}</span>
}
export function PageTitle({title,desc,eyebrow,children}:{title:string;desc:string;eyebrow?:string;children?:ReactNode}){
 return <header className="pagehead"><div>{eyebrow&&<div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1><p className="subtitle">{desc}</p></div><div className="toolbar">{children}</div></header>
}
export function Panel({title,sub,action,children,className=''}:{title?:string;sub?:string;action?:ReactNode;children:ReactNode;className?:string}){
 return <section className={'panel '+className}>{title&&<div className="panelhead"><div><h2>{title}</h2>{sub&&<p>{sub}</p>}</div>{action}</div>}{children}</section>
}
export function Metric({label,value,note,color='amber'}:{label:string;value:ReactNode;note:string;color?:string}){
 return <div className={'metric panel '+color}><div className="metric-label">{label}</div><div className="metric-value">{value}</div><div className="metric-foot">{note}</div></div>
}
export function Pair({label,value}:{label:string;value:ReactNode}){return <div className="pair"><span>{label}</span><strong>{value}</strong></div>}
export function Notice({children}:{children:ReactNode}){return <div className="notice"><AlertTriangle size={17}/><div>{children}</div></div>}
export function Empty({text='No matching records.'}:{text?:string}){return <div className="empty">{text}</div>}
export function Tabs({current,items,go}:{current:Page;items:{id:Page;label:string;count?:number}[];go:(p:Page)=>void}){return <nav aria-label="Section tabs" className="tabs">{items.map(x=><button key={x.id} className={current===x.id?'selected':''} onClick={()=>go(x.id)}>{x.label}{x.count!==undefined&&<span className="count">{x.count}</span>}</button>)}</nav>}
export function SearchBox({value,onChange,placeholder='Search records'}:{value:string;onChange:(s:string)=>void;placeholder?:string}){return <div className="search"><Search size={16}/><input value={value} onChange={e=>onChange(e.target.value)} placeholder={placeholder} aria-label={placeholder}/></div>}
export function RiskSummary({risk}:{risk:Risk}){return <div className="risk-summary">
 <div className="risk-top"><div><span className="micro">COMBINED RISK INDICATOR</span><div className={'score '+(risk.score>=85?'redtext':risk.score>=45?'ambertext':'greentext')}>{risk.score}<small>/100</small></div></div><Badge value={risk.level}/></div>
 <div className="risk-bars">{Object.entries(risk.dimensions).map(([name,val])=><div key={name} className="risk-row"><div><span>{name}</span><strong>{val===null?'Unrated':val+'/100'}</strong></div><div className="bar"><span className={val===null?'':val>=80?'redbar':val>=45?'amberbar':'greenbar'} style={{width:(val??0)+'%'}}/></div></div>)}</div>
 <Notice>Risk indicators are not fraud determinations or calibrated probabilities. {risk.reason}</Notice>
 </div>}
export function TxTable({items,onOpen,customer=false}:{items:Transaction[];onOpen:(id:string)=>void;customer?:boolean}){
 if(!items.length)return <Empty text="No transactions match your filters."/>
 return <div className="table-wrap"><table><thead><tr><th>Transaction</th>{!customer&&<th>Customer</th>}<th>Channel</th><th>Recipient</th><th>Amount</th><th>Risk</th><th>Status</th><th>Action</th></tr></thead><tbody>{items.map(t=><tr key={t.id}><td><strong>{t.id}</strong><span className="cell-sub">{date(t.created_at)}</span></td>{!customer&&<td>{t.customer_id}</td>}<td>{t.channel}</td><td>{t.recipient_name}</td><td className="numeric">{money(t.amount)}</td><td><span className={t.risk.score>=85?'redtext':t.risk.score>=45?'ambertext':'greentext'}>{t.risk.score}</span><span className="micro"> / 100</span></td><td><Badge value={t.status}/></td><td><button className="textlink" onClick={()=>onOpen(t.id)}>Review <ChevronRight size={13}/></button></td></tr>)}</tbody></table></div>
}
export function Modal({title,children,onClose,wide=false}:{title:string;children:ReactNode;onClose:()=>void;wide?:boolean}){
 const close=useRef<HTMLButtonElement>(null)
 useEffect(()=>{const before=document.activeElement as HTMLElement|null;close.current?.focus();function key(e:KeyboardEvent){if(e.key==='Escape'){e.preventDefault();onClose()}}document.addEventListener('keydown',key);const overflow=document.body.style.overflow;document.body.style.overflow='hidden';return()=>{document.removeEventListener('keydown',key);document.body.style.overflow=overflow;before?.focus()}},[onClose])
 return <div className="modal-overlay" onMouseDown={e=>{if(e.target===e.currentTarget)onClose()}}><section className={'modal '+(wide?'wide':'')} role="dialog" aria-modal="true" aria-label={title}><div className="modal-head"><h2>{title}</h2><button className="iconbtn" ref={close} onClick={onClose} aria-label="Close"><X size={21}/></button></div><div className="modal-body">{children}</div></section></div>
}
