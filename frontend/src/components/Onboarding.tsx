import {useState} from 'react'
import {ShieldCheck,Landmark,ArrowRight,FlaskConical,Link2,LockKeyhole,ChevronLeft} from 'lucide-react'

export function Onboarding({onStart}:{onStart:()=>void}){
 const [linkDetails,setLinkDetails]=useState(false)
 return <main className="welcome"><div className="welcome-top"><div className="brand welcome-brand"><div className="brandmark"><ShieldCheck size={27} strokeWidth={2.6}/></div><div><div className="wordmark">FIDERVUE</div><span>FINANCIAL RISK INTELLIGENCE</span></div></div><span className="welcome-status"><span className="dot"/> Demo environment</span></div>
 <div className="welcome-content">
 <div className="welcome-emblem"><ShieldCheck size={48} strokeWidth={1.6}/></div>
 <h1>Connect. Monitor. Protect.</h1>
 <p className="welcome-desc">Unified visibility across payment accounts and intelligent risk review.</p>
 <div className="welcome-options">
 <button className="welcome-option" onClick={()=>setLinkDetails(true)}><div className="welcome-option-icon"><Landmark size={27}/></div><div className="welcome-option-text"><h2>Connect your financial accounts</h2><p>Link bank accounts, UPI and cards through participating financial providers.</p><span className="welcome-tag">Requires live integration</span></div><ArrowRight size={23}/></button>
 <button className="welcome-option sample" onClick={onStart}><div className="welcome-option-icon"><FlaskConical size={27}/></div><div className="welcome-option-text"><h2>Explore with sample data</h2><p>Experience FIDERVUE with simulated accounts, transactions and risk scenarios.</p><span className="welcome-cta">Launch interactive demo <ArrowRight size={15}/></span></div></button>
 </div>
 {linkDetails&&<section className="welcome-link-details" role="region" aria-label="Account linking information"><div className="between"><h2><Link2 size={18}/> Financial account linking</h2><button className="textlink" onClick={()=>setLinkDetails(false)}><ChevronLeft size={16}/> Back</button></div><div className="welcome-steps"><p><strong>1. Select a participating provider.</strong> An authorized institution connection is required.</p><p><strong>2. Authenticate with the provider.</strong> Never enter banking passwords or payment PINs in FIDERVUE.</p><p><strong>3. Review and grant permission.</strong> Only provider-authorized information and controls would be available.</p></div><div className="notice"><LockKeyhole size={18}/><div>Live linking is not connected in this prototype. No real account details are requested or stored.</div></div><button className="btn primary" onClick={onStart}>Explore with sample data <ArrowRight size={16}/></button></section>}
 <p className="welcome-foot"><LockKeyhole size={15}/> No real financial information is required for the demo.</p>
 </div><footer className="welcome-bottom">FIDERVUE · Carbon edition <span>Simulated financial environment</span></footer>
 </main>
}
