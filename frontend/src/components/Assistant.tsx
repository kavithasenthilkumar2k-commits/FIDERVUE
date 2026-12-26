import {useState,useEffect,useRef} from 'react'
import {Bot,Mic,MicOff,Volume2,VolumeX,Send,X,ArrowRight} from 'lucide-react'
import type {AssistantReply,UI,Page} from '../types'
import {Badge,money} from './Shared'
type Message={role:'bot'|'user';text:string;reply?:AssistantReply}
const institution=['Review transactions','Show alerts','Explain risk score','Account safety','Show UPI transactions',"Show today's transactions"]
const customer=['Review transactions','Why was my payment flagged?','Pending verification','Account safety','Trusted Activity Mode','Request freeze','Request unfreeze','Report suspicious activity',"Show today's transactions",'Show credit card transactions']
function followUps(ui:UI,messages:Message[]){
 const menu=ui.role==='customer'?customer:institution
 if(messages.length===1)return menu.slice(0,ui.role==='customer'?8:4)
 const previous=[...messages].reverse().find(m=>m.role==='user')?.text.toLowerCase()
 const last=messages[messages.length-1]?.reply
 const preferred=last?.action==='transactions'?(ui.role==='customer'?['Pending verification',"Show today's transactions",'Show credit card transactions','Account safety']:['Show alerts','Explain risk score','Show UPI transactions',"Show today's transactions"]):last?.action==='alerts'||last?.action==='verification'?(ui.role==='customer'?['Why was my payment flagged?','Review transactions','Report suspicious activity','Account safety']:['Explain risk score','Review transactions','Account safety',"Show today's transactions"]):last?.action==='security'?(ui.role==='customer'?['Trusted Activity Mode','Request freeze','Request unfreeze','Review transactions']:['Show alerts','Review transactions','Explain risk score','Account safety']):menu
 return [...new Set([...preferred,...menu])].filter(q=>q.toLowerCase()!==previous).slice(0,4)
}
export function Assistant({ui}:{ui:UI}){
 const [open,setOpen]=useState(false),[input,setInput]=useState(''),[loading,setLoading]=useState(false),[listening,setListening]=useState(false),[voice,setVoice]=useState(false),[voiceError,setVoiceError]=useState(''),[more,setMore]=useState(false)
 const [messages,setMessages]=useState<Message[]>([{role:'bot',text:ui.role==='customer'?'Hi! I can help you review payments, understand alerts and manage security requests.':'Hi! I can help you review synthetic transactions and navigate FIDERVUE. How can I help?'}])
 const end=useRef<HTMLDivElement>(null),recognizer=useRef<any>(null),inputRef=useRef<HTMLInputElement>(null)
 const SpeechRecognition=(window as any).SpeechRecognition||(window as any).webkitSpeechRecognition
 const synth=typeof window.speechSynthesis!=='undefined'
 useEffect(()=>{if(open){end.current?.scrollIntoView({block:'nearest'});inputRef.current?.focus()}},[open])
 useEffect(()=>{if(open)end.current?.scrollIntoView({block:'end',behavior:'smooth'})},[messages,loading,open,more])
 useEffect(()=>()=>{recognizer.current?.abort?.();if(synth)window.speechSynthesis.cancel()},[])
 function speak(text:string){if(!synth){setVoiceError('Read aloud is not supported in this browser.');return}window.speechSynthesis.cancel();let u=new SpeechSynthesisUtterance(text);u.lang='en-IN';u.rate=.95;window.speechSynthesis.speak(u)}
 function talk(){
  setVoiceError('')
  if(listening){recognizer.current?.stop();setListening(false);return}
  if(!SpeechRecognition){setVoiceError('Speech input is unavailable in this browser. Please type your message.');return}
  try{const recognition=new SpeechRecognition();recognition.lang='en-IN';recognition.interimResults=false;recognition.continuous=false;recognition.onstart=()=>setListening(true);recognition.onend=()=>setListening(false);recognition.onerror=(e:any)=>{setListening(false);setVoiceError('Microphone or speech service unavailable: '+(e.error||'try typing.'))};recognition.onresult=(e:any)=>{const value=e.results[0]?.[0]?.transcript||'';setInput(value);inputRef.current?.focus()};recognizer.current=recognition;recognition.start()}catch{setVoiceError('Unable to start speech recognition. Please type instead.')}
 }
 async function send(text:string){
  const value=text.trim();if(!value||loading)return
  setMore(false);setInput('');setMessages(v=>[...v,{role:'user',text:value}]);setLoading(true)
  try{const reply=await ui.request<AssistantReply>('/assistant',{message:value});setMessages(v=>[...v,{role:'bot',text:reply.text,reply}]);if(voice)speak(reply.text)}
  catch(e){setMessages(v=>[...v,{role:'bot',text:'Unable to retrieve the information: '+(e as Error).message}])}
  finally{setLoading(false)}
 }
 function go(action:string){
  const page=(action==='security'?(ui.role==='analyst'?'safe':'security'):action==='verification'?(ui.role==='analyst'?'alerts':'verification'):action) as Page
  ui.go(page);setOpen(false);recognizer.current?.abort?.();setListening(false)
 }
 function close(){setOpen(false);recognizer.current?.abort?.();setListening(false);if(synth)window.speechSynthesis.cancel()}
 const suggested=followUps(ui,messages),allOptions=ui.role==='customer'?customer:institution,visibleOptions=more?[...new Set([...suggested,...allOptions])]:suggested
 return <><button aria-label={open?'Close FIDERVUE Assistant':'Open FIDERVUE Assistant'} className={'assistant-launch '+(open?'is-open':'')} title="FIDERVUE Assistant" onClick={()=>open?close():setOpen(true)}>{open?<X size={26}/>:<Bot size={28}/>}<span className="assistant-launch-label">Assistant</span></button>
 {open&&<section className="assistant-panel" aria-label="FIDERVUE Assistant"><header className="assistant-head"><div className="assistant-icon"><Bot size={24}/></div><div><strong>FIDERVUE Assistant</strong><span>Smart bot · {ui.role==='customer'?'Customer':'Institution'}</span></div><button className={'iconbtn '+(voice?'ambertext':'')} aria-label={voice?'Turn off automatic read aloud':'Turn on automatic read aloud'} title="Listen to responses" onClick={()=>{setVoice(v=>!v);if(voice&&synth)window.speechSynthesis.cancel()}}>{voice?<Volume2 size={19}/>:<VolumeX size={19}/>}</button><button className="iconbtn" aria-label="Close assistant" onClick={close}><X size={19}/></button></header>
 <div className="assistant-body">{messages.map((m,i)=><div className={'message '+m.role} key={i}><p>{m.text}</p>{m.role==='bot'&&<button className="small-read" onClick={()=>speak(m.text)} aria-label="Read message aloud"><Volume2 size={13}/> Listen</button>}{m.reply?.items?.map(t=><button key={t.id} className="assistant-tx" onClick={()=>{ui.openTx(t.id);close()}}><div><strong>{money(t.amount)}</strong><span>{t.channel} · {t.recipient_name}</span></div><Badge value={t.status}/></button>)}{m.reply?.action&&<button className="assistant-action" onClick={()=>go(m.reply!.action!)}>{m.reply.action_label||'Open workflow'} <ArrowRight size={14}/></button>}</div>)}{!loading&&messages[messages.length-1]?.role==='bot'&&<div className="assistant-followups" aria-label="Suggested next steps">{messages.length>1&&<p>What would you like to do next?</p>}<div className="assistant-quick">{visibleOptions.map(q=><button key={q} onClick={()=>void send(q)}>{q}<ArrowRight size={13}/></button>)}</div>{visibleOptions.length<allOptions.length&&<button className="textlink assistant-more" onClick={()=>setMore(true)}>More options</button>}{more&&<button className="textlink assistant-more" onClick={()=>setMore(false)}>Fewer options</button>}</div>}{loading&&<p className="micro">Retrieving demo records…</p>}<div ref={end}/></div>
 {voiceError&&<div className="assistant-error">{voiceError}</div>}
 <form className="assistant-input" onSubmit={e=>{e.preventDefault();void send(input)}}><input ref={inputRef} value={input} maxLength={500} onChange={e=>setInput(e.target.value)} placeholder="Ask or speak…" aria-label="Message FIDERVUE"/><button type="button" className={'iconbtn '+(listening?'redtext':'')} aria-label={listening?'Stop listening':'Talk to FIDERVUE'} onClick={talk} title="Talk">{listening?<MicOff size={20}/>:<Mic size={20}/>}</button><button className="send-button" disabled={loading||!input.trim()} aria-label="Send message"><Send size={18}/></button></form><footer className="assistant-foot">Voice depends on browser support and microphone permission. No financial actions are executed by the bot.</footer></section>}
 </>}
