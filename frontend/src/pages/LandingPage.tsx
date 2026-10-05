import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Logo, FullLogo, AIBrain } from '../components/Shared'
import { ROUTES } from '../router/routes'

type NavFn = (p: string) => void

// ─── Animated AI sphere for hero ─────────────────────────────────────────────
function HeroBrain() {
  return (
    <div style={{ position: 'relative', display: 'flex', alignItems: 'center', justifyContent: 'center', width: 500, height: 500 }}>
      <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', background: 'radial-gradient(circle,rgba(99,102,241,.13) 0%,rgba(6,182,212,.08) 52%,transparent 72%)', animation: 'pulseG 3s ease-in-out infinite' }} />
      <div style={{ position: 'absolute', width: 440, height: 440, borderRadius: '50%', border: '1.5px solid transparent', borderTopColor: 'rgba(99,102,241,.75)', borderRightColor: 'rgba(6,182,212,.45)', borderBottomColor: 'rgba(99,102,241,.12)', borderLeftColor: 'rgba(6,182,212,.12)', animation: 'spinSlow 20s linear infinite' }} />
      <div style={{ position: 'absolute', width: 370, height: 370, borderRadius: '50%', border: '1px solid transparent', borderBottomColor: 'rgba(6,182,212,.65)', borderLeftColor: 'rgba(139,92,246,.45)', borderTopColor: 'transparent', borderRightColor: 'transparent', animation: 'spinRev 15s linear infinite', transform: 'rotate(45deg)' }} />
      <div style={{ position: 'absolute', width: 295, height: 295, borderRadius: '50%', border: '1px solid rgba(139,92,246,.2)', borderTopColor: 'rgba(139,92,246,.55)', animation: 'spinSlow 12s linear infinite', transform: 'rotate(-30deg)' }} />

      {/* Sphere */}
      <div style={{ position: 'relative', width: 240, height: 240 }}>
        <div style={{ position: 'absolute', inset: 0, borderRadius: '50%', background: 'radial-gradient(circle at 33% 30%,rgba(255,255,255,.88) 0%,rgba(6,182,212,.45) 30%,rgba(99,102,241,.65) 60%,rgba(79,70,229,.88) 100%)', boxShadow: '0 0 60px rgba(99,102,241,.55),0 0 120px rgba(6,182,212,.28),inset 0 0 60px rgba(255,255,255,.18)' }} />
        <div style={{ position: 'absolute', inset: '13%', borderRadius: '50%', background: 'radial-gradient(circle at 28% 28%,rgba(255,255,255,.78) 0%,rgba(147,197,253,.35) 38%,transparent 65%)' }} />
        <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg width="185" height="185" viewBox="0 0 200 200" fill="none">
            <path d="M100 32C72 32 48 55 48 80C48 92 53 103 61 111C58 116 56 122 56 128C56 148 71 164 90 168C90 168 94 174 100 174C106 174 110 168 110 168C129 164 144 148 144 128C144 122 142 116 139 111C147 103 152 92 152 80C152 55 128 32 100 32Z" fill="none" stroke="rgba(255,255,255,.85)" strokeWidth="2" />
            <path d="M100 37 L100 168" stroke="rgba(255,255,255,.4)" strokeWidth="1.5" strokeDasharray="4 3" />
            <path d="M72 62 Q62 73 67 85 Q72 97 66 108 Q60 119 68 128" stroke="rgba(6,182,212,.9)" strokeWidth="1.5" fill="none" />
            <path d="M82 52 Q74 61 77 73 Q80 85 73 95" stroke="rgba(6,182,212,.65)" strokeWidth="1" fill="none" />
            <path d="M58 90 L78 90M60 107 L80 107M62 124 L82 124" stroke="rgba(6,182,212,.55)" strokeWidth="1" />
            <path d="M128 62 Q138 73 133 85 Q128 97 134 108 Q140 119 132 128" stroke="rgba(99,102,241,.9)" strokeWidth="1.5" fill="none" />
            <path d="M118 52 Q126 61 123 73 Q120 85 127 95" stroke="rgba(99,102,241,.65)" strokeWidth="1" fill="none" />
            <path d="M122 90 L142 90M120 107 L140 107M118 124 L138 124" stroke="rgba(99,102,241,.55)" strokeWidth="1" />
            {[[72,62],[82,52],[67,85],[68,128],[73,95],[58,90],[66,108],[128,62],[118,52],[133,85],[132,128],[127,95],[142,90],[134,108],[100,92],[100,112],[100,132]].map(([cx,cy],i)=>(
              <circle key={i} cx={cx} cy={cy} r="3" fill="rgba(255,255,255,.92)" stroke={i<7?'rgba(6,182,212,.8)':i<14?'rgba(99,102,241,.8)':'rgba(255,255,255,.5)'} strokeWidth="1"/>
            ))}
            <rect x="87" y="87" width="26" height="26" rx="6" fill="rgba(255,255,255,.14)" stroke="rgba(255,255,255,.55)" strokeWidth="1"/>
            <text x="100" y="105" textAnchor="middle" fill="white" fontSize="9" fontWeight="700" fontFamily="Inter">EV</text>
            {[[86,46],[114,46],[50,72],[150,72],[49,112],[151,112],[66,148],[134,148]].map(([cx,cy],i)=>(
              <circle key={`d${i}`} cx={cx} cy={cy} r="2.5" fill={i%2===0?'rgba(6,182,212,.9)':'rgba(99,102,241,.9)'}/>
            ))}
          </svg>
        </div>
        <div style={{ position: 'absolute', top: '11%', left: '16%', width: '34%', height: '24%', background: 'radial-gradient(ellipse,rgba(255,255,255,.82) 0%,transparent 70%)', borderRadius: '50%', transform: 'rotate(-20deg)' }} />
      </div>

      {/* Orbit dots */}
      {[0,72,144,216,288].map((deg,i)=>(
        <div key={i} style={{ position:'absolute', width:9, height:9, background:i%2===0?'linear-gradient(135deg,#06b6d4,#3b82f6)':'linear-gradient(135deg,#6366f1,#8b5cf6)', borderRadius:'50%', boxShadow:'0 0 9px rgba(99,102,241,.65)', left:`calc(50% + ${Math.cos(deg*Math.PI/180)*218}px)`, top:`calc(50% + ${Math.sin(deg*Math.PI/180)*218}px)`, transform:'translate(-50%,-50%)' }}/>
      ))}

      {/* Floating cube TL */}
      <div style={{ position:'absolute', top:50, left:30, width:46, height:46, borderRadius:12, background:'linear-gradient(135deg,rgba(6,182,212,.75),rgba(99,102,241,.6))', border:'1px solid rgba(255,255,255,.55)', backdropFilter:'blur(8px)', boxShadow:'0 4px 18px rgba(6,182,212,.35)', display:'flex', alignItems:'center', justifyContent:'center', animation:'floatA 6s ease-in-out infinite' }}>
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M12 2L22 8V16L12 22L2 16V8L12 2Z" stroke="white" strokeWidth="1.5" fill="rgba(255,255,255,.2)"/></svg>
      </div>
      <div style={{ position:'absolute', top:65, right:22, width:36, height:36, borderRadius:9, background:'linear-gradient(135deg,rgba(99,102,241,.75),rgba(139,92,246,.6))', border:'1px solid rgba(255,255,255,.45)', animation:'floatB 8s ease-in-out infinite' }}/>

      {/* Analytics cards */}
      <div style={{ position:'absolute', bottom:80, left:-14, padding:'10px 14px', borderRadius:14, minWidth:132, background:'rgba(255,255,255,.72)', backdropFilter:'blur(18px)', border:'1px solid rgba(255,255,255,.85)', boxShadow:'0 6px 24px rgba(99,102,241,.1)', animation:'floatA 9s ease-in-out infinite reverse' }}>
        <div style={{ fontSize:10, color:'#64748b', marginBottom:4 }}>Performance</div>
        <div style={{ fontSize:20, fontWeight:700, color:'#6366f1' }}>95.2%</div>
        <div style={{ display:'flex', gap:2, marginTop:6 }}>
          {[40,65,50,80,70,90,85].map((h,i)=>(
            <div key={i} style={{ width:6, height:h*.38, background:'linear-gradient(180deg,#06b6d4,#6366f1)', borderRadius:3, opacity:.65+i*.05 }}/>
          ))}
        </div>
      </div>
      <div style={{ position:'absolute', bottom:90, right:-20, padding:'10px 14px', borderRadius:14, minWidth:122, background:'rgba(255,255,255,.72)', backdropFilter:'blur(18px)', border:'1px solid rgba(255,255,255,.85)', boxShadow:'0 6px 24px rgba(6,182,212,.12)', animation:'floatB 7s ease-in-out infinite' }}>
        <div style={{ fontSize:10, color:'#64748b', marginBottom:4 }}>Questions Solved</div>
        <div style={{ fontSize:20, fontWeight:700, color:'#06b6d4' }}>50K+</div>
        <div style={{ fontSize:10, color:'#22c55e', marginTop:2 }}>↑ 12% this week</div>
      </div>
      <div style={{ position:'absolute', top:18, left:'50%', transform:'translateX(-50%)', padding:'5px 14px', borderRadius:20, whiteSpace:'nowrap', background:'rgba(255,255,255,.72)', backdropFilter:'blur(12px)', border:'1px solid rgba(255,255,255,.85)', display:'flex', alignItems:'center', gap:6, animation:'floatA 7s ease-in-out infinite' }}>
        <div style={{ width:7, height:7, background:'#22c55e', borderRadius:'50%', boxShadow:'0 0 6px #22c55e' }}/>
        <span style={{ fontSize:11, fontWeight:600, color:'#374151' }}>AI Powered Learning</span>
      </div>
    </div>
  )
}

const STATS = [
  { value:'10K+', label:'Active Students', icon:'👥', color:'#06b6d4' },
  { value:'50K+', label:'Questions Solved', icon:'📚', color:'#3b82f6' },
  { value:'95%+', label:'Prediction Accuracy', icon:'🎯', color:'#6366f1' },
  { value:'24/7', label:'AI Assistance', icon:'🤖', color:'#8b5cf6' },
]
const FEATURES = [
  { icon:'🧠', title:'AI Chatbot', desc:'Ask anything about your syllabus. Get instant, accurate explanations powered by advanced AI trained on academic content.', color:'#06b6d4' },
  { icon:'📄', title:'RAG Assistant', desc:'Upload your notes, textbooks, and question papers. Our retrieval-augmented AI finds answers from your own materials.', color:'#6366f1' },
  { icon:'📝', title:'Test Generator', desc:'Generate custom MCQ tests by subject, unit, and difficulty. Practice smarter with AI-curated question sets.', color:'#3b82f6' },
  { icon:'📈', title:'Performance Prediction', desc:'Predict your SGPA with 95% accuracy based on internal marks, assignments, and study patterns.', color:'#8b5cf6' },
  { icon:'🗺️', title:'Career Roadmap', desc:'Get a personalized career path with skill recommendations, internship guidance, and placement preparation.', color:'#06b6d4' },
  { icon:'📊', title:'Analytics Dashboard', desc:'Visualize your academic performance with rich charts, subject-wise breakdowns, and streak tracking.', color:'#3b82f6' },
]
const MODULES = [
  { num:'01', title:'Smart Learning', desc:'AI-powered chat and document search', icon:'💡', tags:['Chatbot','RAG','Notes'] },
  { num:'02', title:'Assessment', desc:'Auto-generated tests and instant results', icon:'✅', tags:['MCQ','Analytics','Review'] },
  { num:'03', title:'Performance', desc:'SGPA prediction and progress tracking', icon:'📈', tags:['Predict','SGPA','Reports'] },
  { num:'04', title:'Career Growth', desc:'Roadmaps, internships and placement prep', icon:'🚀', tags:['Career','Roadmap','Jobs'] },
]
const TESTIMONIALS = [
  { name:'Chandan P R', role:'6th Sem · CSE AIM · VTU', avatar:'👨‍💻', rating:5, text:'EDU VISION changed how I study. The RAG Assistant pulled answers from my notes and the SGPA predictor was spot-on — 8.4 predicted, 8.4 achieved!' },
  { name:'Priya Sharma', role:'4th Sem · ECE · VTU', avatar:'👩‍🎓', rating:5, text:'The AI Chatbot explains complex DSA in seconds. The test generator helped me crack my DBMS exam with a perfect score. Absolutely love this platform!' },
  { name:'Rahul Nair', role:'8th Sem · ISE · VTU', avatar:'👨‍🎓', rating:5, text:'Career Roadmap is incredible. It suggested internships, built my skill path and prepped me for interviews. Got placed at a top product company!' },
]
const PLANS = [
  { name:'Free', price:'₹0', period:'/month', desc:'Perfect for getting started', features:['AI Chatbot (50 msgs/day)','Basic Test Generator','Performance Dashboard','Community Support'], cta:'Get Started Free', highlight:false },
  { name:'Premium', price:'₹299', period:'/month', desc:'Everything you need to excel', features:['Unlimited AI Chat','RAG Assistant (PDF Upload)','Advanced Test Generator','SGPA Prediction','Career Roadmap','Priority Support'], cta:'Start Premium', highlight:true, badge:'Most Popular' },
  { name:'Pro', price:'₹599', period:'/month', desc:'For top performers', features:['Everything in Premium','Admin Dashboard Access','Bulk PDF Processing','Custom Study Plans','Interview Prep AI','Dedicated Mentor'], cta:'Go Pro', highlight:false },
]
const FAQS = [
  { q:'What is EDU VISION?', a:'EDU VISION is an AI-powered academic platform for VTU students — learn smarter, predict performance, generate tests, and plan your career with the power of AI.' },
  { q:'How accurate is the SGPA prediction?', a:'Our model achieves 95%+ accuracy based on internal marks, assignment scores, and historical data from thousands of students.' },
  { q:'Can I upload my own notes and textbooks?', a:'Yes! Our RAG Assistant lets you upload PDFs, then ask questions specifically from those documents.' },
  { q:'Is EDU VISION available for all universities?', a:'Currently optimised for VTU students, with expansion underway. The AI Chatbot and Test Generator work for any CS/ECE curriculum.' },
  { q:'How does the Test Generator work?', a:'Select subject, unit, difficulty and question count. Our AI instantly generates MCQs with detailed explanations and tracks your performance.' },
]

function FAQItem({ q, a }: { q:string; a:string }) {
  const [open, setOpen] = useState(false)
  return (
    <div onClick={()=>setOpen(!open)} style={{ borderRadius:16, padding:'20px 24px', marginBottom:10, cursor:'pointer', background:'rgba(255,255,255,.7)', backdropFilter:'blur(20px)', border:'1px solid rgba(255,255,255,.85)', boxShadow:'0 4px 16px rgba(99,102,241,.06)', transition:'transform .2s,box-shadow .2s' }}
      onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-2px)';e.currentTarget.style.boxShadow='0 12px 40px rgba(99,102,241,.12)'}}
      onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 4px 16px rgba(99,102,241,.06)'}}>
      <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', gap:16 }}>
        <span style={{ fontSize:15, fontWeight:600, color:'#0f172a' }}>{q}</span>
        <div style={{ width:28, height:28, borderRadius:'50%', flexShrink:0, background:open?'linear-gradient(135deg,#06b6d4,#6366f1)':'rgba(99,102,241,.1)', display:'flex', alignItems:'center', justifyContent:'center', transition:'all .28s' }}>
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke={open?'white':'#6366f1'} strokeWidth="2.5">
            <path d={open?'M5 15l7-7 7 7':'M19 9l-7 7-7-7'}/>
          </svg>
        </div>
      </div>
      {open && <p style={{ fontSize:14, color:'#64748b', marginTop:12, lineHeight:1.7 }}>{a}</p>}
    </div>
  )
}

function SectionBadge({ label }: { label:string }) {
  return (
    <div style={{ display:'inline-block', background:'linear-gradient(135deg,rgba(6,182,212,.1),rgba(99,102,241,.1))', border:'1px solid rgba(99,102,241,.2)', borderRadius:20, padding:'5px 16px', marginBottom:16 }}>
      <span style={{ fontSize:12, fontWeight:600, color:'#6366f1', letterSpacing:'0.5px', textTransform:'uppercase' }}>{label}</span>
    </div>
  )
}

export default function LandingPage({ onNav }: { onNav?: NavFn }) {
  const navigate = useNavigate()
  const handleNav = (p: string) => {
    if (p === 'login') navigate(ROUTES.LOGIN)
    else if (p === 'register') navigate(ROUTES.REGISTER)
    else if (p === 'chatbot') navigate(ROUTES.STUDENT_CHATBOT)
    else navigate(p)
    if (onNav) onNav(p)
  }
  const [mobileOpen, setMobileOpen] = useState(false)
  const NAV_LINKS = ['Home','Features','Modules','About','Pricing','Contact']

  return (
    <div style={{ fontFamily:'Inter,sans-serif', background:'#fff', minHeight:'100vh' }}>
      {/* ── NAV ── */}
      <nav style={{ position:'fixed', top:0, left:0, right:0, zIndex:50, background:'rgba(255,255,255,.88)', backdropFilter:'blur(20px)', borderBottom:'1px solid rgba(148,163,184,.15)' }}>
        <div style={{ maxWidth:1280, margin:'0 auto', padding:'0 24px', height:64, display:'flex', alignItems:'center', justifyContent:'space-between' }}>
          <Logo/>
          <div style={{ display:'flex', alignItems:'center', gap:28 }} className="hidden-mobile">
            {NAV_LINKS.map(l=>(
              <a key={l} href={`#${l.toLowerCase()}`} style={{ fontSize:14, fontWeight:500, color:'#374151', textDecoration:'none', transition:'color .2s' }}
                onMouseEnter={e=>e.currentTarget.style.color='#6366f1'}
                onMouseLeave={e=>e.currentTarget.style.color='#374151'}>{l}</a>
            ))}
          </div>
          <div style={{ display:'flex', alignItems:'center', gap:12 }}>
            <button onClick={()=>handleNav('login')} style={{ fontSize:14, fontWeight:500, color:'#374151', background:'none', border:'none', cursor:'pointer', fontFamily:'Inter,sans-serif' }}>Sign In</button>
            <button onClick={()=>handleNav('register')} style={{ padding:'9px 20px', borderRadius:22, fontSize:14, fontWeight:600, color:'white', background:'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', border:'none', cursor:'pointer', boxShadow:'0 4px 14px rgba(99,102,241,.35)', transition:'all .25s', animation:'gradShift 4s ease infinite', backgroundSize:'200% 200%' }}>Get Started</button>
          </div>
        </div>
      </nav>

      {/* ── HERO ── */}
      <section id="home" style={{ paddingTop:100, paddingBottom:70, background:'radial-gradient(ellipse at 70% 50%,rgba(99,102,241,.055) 0%,transparent 60%),radial-gradient(ellipse at 30% 80%,rgba(6,182,212,.05) 0%,transparent 50%),#fff', overflow:'hidden' }}>
        <div style={{ maxWidth:1280, margin:'0 auto', padding:'0 24px', display:'grid', gridTemplateColumns:'1fr 1fr', gap:48, alignItems:'center' }}>
          <div style={{ maxWidth:560 }}>
            <div style={{ display:'inline-flex', alignItems:'center', gap:8, background:'linear-gradient(135deg,rgba(6,182,212,.1),rgba(99,102,241,.1))', border:'1px solid rgba(99,102,241,.2)', borderRadius:20, padding:'6px 16px', marginBottom:22 }}>
              <span style={{ fontSize:14 }}>✨</span>
              <span style={{ fontSize:13, fontWeight:600, color:'#6366f1' }}>AI Powered Learning</span>
            </div>
            <h1 style={{ fontSize:'clamp(34px,4.5vw,56px)', fontWeight:900, lineHeight:1.1, letterSpacing:'-1.5px', color:'#0f172a', marginBottom:18 }}>
              Your{' '}
              <span style={{ background:'linear-gradient(270deg,#06b6d4,#3b82f6,#6366f1,#06b6d4)', backgroundSize:'300% 300%', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text', animation:'gradShift 4s ease infinite' }}>AI-Powered</span>
              <br/>Academic Companion
            </h1>
            <p style={{ fontSize:17, lineHeight:1.7, color:'#64748b', marginBottom:34, maxWidth:480 }}>
              EDU VISION is an intelligent platform designed for VTU students to learn, practice, analyze and grow smarter with the power of AI.
            </p>
            <div style={{ display:'flex', gap:14, flexWrap:'wrap' }}>
              <button onClick={()=>handleNav('register')} style={{ padding:'14px 28px', borderRadius:14, fontSize:15, fontWeight:600, color:'white', background:'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', border:'none', cursor:'pointer', boxShadow:'0 6px 20px rgba(99,102,241,.38)', transition:'all .25s', animation:'gradShift 4s ease infinite', backgroundSize:'200% 200%' }}
                onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-2px)';e.currentTarget.style.boxShadow='0 10px 30px rgba(99,102,241,.5)'}}
                onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 6px 20px rgba(99,102,241,.38)'}}>
                Explore Platform
              </button>
              <button onClick={()=>handleNav('chatbot')} style={{ padding:'14px 28px', borderRadius:14, fontSize:15, fontWeight:600, background:'rgba(99,102,241,.06)', border:'1.5px solid rgba(99,102,241,.22)', color:'#374151', cursor:'pointer', display:'flex', alignItems:'center', gap:8, transition:'all .22s' }}
                onMouseEnter={e=>e.currentTarget.style.background='rgba(99,102,241,.1)'}
                onMouseLeave={e=>e.currentTarget.style.background='rgba(99,102,241,.06)'}>
                <div style={{ width:26, height:26, borderRadius:'50%', background:'linear-gradient(135deg,#06b6d4,#6366f1)', display:'flex', alignItems:'center', justifyContent:'center' }}>
                  <svg width="11" height="11" viewBox="0 0 24 24" fill="white"><path d="M8 5v14l11-7z"/></svg>
                </div>
                Try AI Chatbot
              </button>
            </div>
          </div>
          <div style={{ display:'flex', justifyContent:'center' }}><HeroBrain/></div>
        </div>
      </section>

      {/* ── STATS ── */}
      <section style={{ padding:'0 24px 72px', background:'#fff' }}>
        <div style={{ maxWidth:1280, margin:'0 auto', display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(200px,1fr))', gap:18 }}>
          {STATS.map((s,i)=>(
            <div key={i} style={{ borderRadius:20, padding:'22px 26px', display:'flex', alignItems:'center', gap:14, background:'rgba(255,255,255,.7)', backdropFilter:'blur(20px)', border:'1px solid rgba(255,255,255,.85)', boxShadow:'0 6px 24px rgba(99,102,241,.07)', transition:'transform .25s,box-shadow .25s', cursor:'default' }}
              onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-3px)';e.currentTarget.style.boxShadow='0 16px 48px rgba(99,102,241,.14)'}}
              onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 6px 24px rgba(99,102,241,.07)'}}>
              <div style={{ width:48, height:48, borderRadius:14, background:`linear-gradient(135deg,${s.color}22,${s.color}11)`, border:`1.5px solid ${s.color}33`, display:'flex', alignItems:'center', justifyContent:'center', fontSize:22, flexShrink:0 }}>{s.icon}</div>
              <div>
                <div style={{ fontSize:28, fontWeight:800, color:s.color, letterSpacing:'-0.5px' }}>{s.value}</div>
                <div style={{ fontSize:13, color:'#64748b', fontWeight:500 }}>{s.label}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ── FEATURES ── */}
      <section id="features" style={{ padding:'72px 24px', background:'linear-gradient(180deg,#fff 0%,#f0f9ff 30%,#eff6ff 70%,#fff 100%)' }}>
        <div style={{ maxWidth:1280, margin:'0 auto' }}>
          <div style={{ textAlign:'center', marginBottom:52 }}>
            <SectionBadge label="Platform Features"/>
            <h2 style={{ fontSize:'clamp(26px,3.5vw,42px)', fontWeight:800, color:'#0f172a', letterSpacing:'-1px', marginBottom:12 }}>
              Everything You Need to{' '}
              <span style={{ background:'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text' }}>Excel Academically</span>
            </h2>
            <p style={{ fontSize:16, color:'#64748b', maxWidth:500, margin:'0 auto', lineHeight:1.7 }}>Six powerful AI modules designed to transform how you learn, practice, and grow.</p>
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(290px,1fr))', gap:18 }}>
            {FEATURES.map((f,i)=>(
              <div key={i} style={{ borderRadius:24, padding:'26px', background:`linear-gradient(135deg,${f.color}12,${f.color}07)`, border:`1px solid ${f.color}22`, backdropFilter:'blur(20px)', boxShadow:`0 4px 20px ${f.color}0d`, transition:'transform .25s,box-shadow .25s', cursor:'default' }}
                onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-4px)';e.currentTarget.style.boxShadow=`0 20px 55px ${f.color}22`}}
                onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow=`0 4px 20px ${f.color}0d`}}>
                <div style={{ width:50, height:50, borderRadius:14, marginBottom:16, background:`linear-gradient(135deg,${f.color}22,${f.color}11)`, border:`1.5px solid ${f.color}33`, display:'flex', alignItems:'center', justifyContent:'center', fontSize:22 }}>{f.icon}</div>
                <h3 style={{ fontSize:17, fontWeight:700, color:'#0f172a', marginBottom:9 }}>{f.title}</h3>
                <p style={{ fontSize:13.5, color:'#64748b', lineHeight:1.7 }}>{f.desc}</p>
                <div style={{ marginTop:16, display:'flex', alignItems:'center', gap:5, color:f.color, fontSize:13, fontWeight:600, cursor:'pointer' }}>
                  Learn more <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M5 12h14M12 5l7 7-7 7"/></svg>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── MODULES ── */}
      <section id="modules" style={{ padding:'72px 24px', background:'#fff' }}>
        <div style={{ maxWidth:1280, margin:'0 auto' }}>
          <div style={{ textAlign:'center', marginBottom:52 }}>
            <SectionBadge label="Core Modules"/>
            <h2 style={{ fontSize:'clamp(26px,3.5vw,42px)', fontWeight:800, color:'#0f172a', letterSpacing:'-1px' }}>
              Four Pillars of{' '}
              <span style={{ background:'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text' }}>Smart Learning</span>
            </h2>
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(240px,1fr))', gap:18 }}>
            {MODULES.map((m,i)=>(
              <div key={i} style={{ borderRadius:24, padding:'30px 26px', position:'relative', overflow:'hidden', background:'rgba(255,255,255,.7)', backdropFilter:'blur(20px)', border:'1px solid rgba(255,255,255,.85)', boxShadow:'0 6px 24px rgba(99,102,241,.07)', transition:'transform .25s,box-shadow .25s' }}
                onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-4px)';e.currentTarget.style.boxShadow='0 20px 55px rgba(99,102,241,.14)'}}
                onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 6px 24px rgba(99,102,241,.07)'}}>
                <div style={{ position:'absolute', top:18, right:20, fontSize:13, fontWeight:700, background:'linear-gradient(135deg,#06b6d4,#6366f1)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text' }}>{m.num}</div>
                <div style={{ fontSize:34, marginBottom:14 }}>{m.icon}</div>
                <h3 style={{ fontSize:19, fontWeight:700, color:'#0f172a', marginBottom:7 }}>{m.title}</h3>
                <p style={{ fontSize:13.5, color:'#64748b', marginBottom:18, lineHeight:1.6 }}>{m.desc}</p>
                <div style={{ display:'flex', gap:7, flexWrap:'wrap' }}>
                  {m.tags.map(t=>(
                    <span key={t} style={{ fontSize:11, fontWeight:600, padding:'3px 10px', borderRadius:20, background:'linear-gradient(135deg,rgba(6,182,212,.1),rgba(99,102,241,.1))', color:'#6366f1', border:'1px solid rgba(99,102,241,.2)' }}>{t}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── TESTIMONIALS ── */}
      <section style={{ padding:'72px 24px', background:'linear-gradient(180deg,#f0f9ff,#eff6ff)' }}>
        <div style={{ maxWidth:1280, margin:'0 auto' }}>
          <div style={{ textAlign:'center', marginBottom:52 }}>
            <SectionBadge label="Student Stories"/>
            <h2 style={{ fontSize:'clamp(26px,3.5vw,42px)', fontWeight:800, color:'#0f172a', letterSpacing:'-1px' }}>
              Loved by{' '}
              <span style={{ background:'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text' }}>10,000+ Students</span>
            </h2>
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(290px,1fr))', gap:18 }}>
            {TESTIMONIALS.map((t,i)=>(
              <div key={i} style={{ borderRadius:24, padding:'26px', background:'rgba(255,255,255,.7)', backdropFilter:'blur(20px)', border:'1px solid rgba(255,255,255,.85)', boxShadow:'0 6px 24px rgba(99,102,241,.07)', transition:'transform .25s,box-shadow .25s' }}
                onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-4px)';e.currentTarget.style.boxShadow='0 20px 55px rgba(99,102,241,.13)'}}
                onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)';e.currentTarget.style.boxShadow='0 6px 24px rgba(99,102,241,.07)'}}>
                <div style={{ display:'flex', gap:3, marginBottom:14 }}>{[...Array(t.rating)].map((_,j)=><span key={j} style={{ color:'#f59e0b', fontSize:14 }}>★</span>)}</div>
                <p style={{ fontSize:14, color:'#374151', lineHeight:1.75, marginBottom:18, fontStyle:'italic' }}>"{t.text}"</p>
                <div style={{ display:'flex', alignItems:'center', gap:11 }}>
                  <div style={{ width:42, height:42, borderRadius:'50%', fontSize:20, background:'linear-gradient(135deg,rgba(6,182,212,.15),rgba(99,102,241,.15))', display:'flex', alignItems:'center', justifyContent:'center', border:'2px solid rgba(99,102,241,.18)' }}>{t.avatar}</div>
                  <div><div style={{ fontSize:14, fontWeight:700, color:'#0f172a' }}>{t.name}</div><div style={{ fontSize:12, color:'#64748b' }}>{t.role}</div></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── PRICING ── */}
      <section id="pricing" style={{ padding:'72px 24px', background:'#fff' }}>
        <div style={{ maxWidth:1100, margin:'0 auto' }}>
          <div style={{ textAlign:'center', marginBottom:52 }}>
            <SectionBadge label="Simple Pricing"/>
            <h2 style={{ fontSize:'clamp(26px,3.5vw,42px)', fontWeight:800, color:'#0f172a', letterSpacing:'-1px', marginBottom:12 }}>
              Start Free,{' '}
              <span style={{ background:'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text' }}>Scale as You Grow</span>
            </h2>
            <p style={{ fontSize:16, color:'#64748b', maxWidth:400, margin:'0 auto' }}>Affordable plans for every student. No hidden fees, cancel anytime.</p>
          </div>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(280px,1fr))', gap:22 }}>
            {PLANS.map((p,i)=>(
              <div key={i} style={{ borderRadius:28, padding:'30px', position:'relative', overflow:'hidden', background:p.highlight?'linear-gradient(160deg,#0f172a 0%,#1e1b4b 100%)':'rgba(255,255,255,.7)', border:p.highlight?'1px solid rgba(99,102,241,.4)':'1px solid rgba(148,163,184,.2)', backdropFilter:'blur(20px)', boxShadow:p.highlight?'0 20px 60px rgba(99,102,241,.3)':'0 4px 20px rgba(0,0,0,.04)', transition:'transform .25s,box-shadow .25s' }}
                onMouseEnter={e=>{e.currentTarget.style.transform='translateY(-4px)'}}
                onMouseLeave={e=>{e.currentTarget.style.transform='translateY(0)'}}>
                {p.badge && <div style={{ position:'absolute', top:18, right:18, background:'linear-gradient(135deg,#06b6d4,#6366f1)', color:'white', fontSize:11, fontWeight:700, padding:'3px 12px', borderRadius:20 }}>{p.badge}</div>}
                {p.highlight && <div style={{ position:'absolute', top:0, left:0, right:0, height:3, background:'linear-gradient(90deg,#06b6d4,#3b82f6,#6366f1)' }}/>}
                <div style={{ marginBottom:6, fontSize:14, fontWeight:600, color:p.highlight?'#94a3b8':'#64748b' }}>{p.name}</div>
                <div style={{ marginBottom:5 }}>
                  <span style={{ fontSize:40, fontWeight:900, color:p.highlight?'#fff':'#0f172a', letterSpacing:'-1px' }}>{p.price}</span>
                  <span style={{ fontSize:14, color:p.highlight?'#94a3b8':'#64748b', marginLeft:4 }}>{p.period}</span>
                </div>
                <p style={{ fontSize:13, color:p.highlight?'#94a3b8':'#64748b', marginBottom:24 }}>{p.desc}</p>
                <div style={{ marginBottom:24 }}>
                  {p.features.map((f,j)=>(
                    <div key={j} style={{ display:'flex', alignItems:'center', gap:9, marginBottom:11 }}>
                      <div style={{ width:19, height:19, borderRadius:'50%', flexShrink:0, background:'linear-gradient(135deg,#06b6d4,#6366f1)', display:'flex', alignItems:'center', justifyContent:'center' }}>
                        <svg width="9" height="9" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3"><path d="M5 13l4 4L19 7"/></svg>
                      </div>
                      <span style={{ fontSize:13.5, color:p.highlight?'#cbd5e1':'#374151' }}>{f}</span>
                    </div>
                  ))}
                </div>
                <button onClick={()=>handleNav('register')} style={{ width:'100%', padding:'13px', borderRadius:13, fontSize:14, fontWeight:600, cursor:'pointer', fontFamily:'Inter,sans-serif', background:p.highlight?'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)':'rgba(99,102,241,.08)', border:p.highlight?'none':'1.5px solid rgba(99,102,241,.22)', color:p.highlight?'white':'#6366f1', transition:'all .25s', backgroundSize:'200% 200%', animation:p.highlight?'gradShift 4s ease infinite':'none' }}>
                  {p.cta}
                </button>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── FAQ ── */}
      <section id="contact" style={{ padding:'72px 24px', background:'linear-gradient(180deg,#f0f9ff,#eff6ff)' }}>
        <div style={{ maxWidth:760, margin:'0 auto' }}>
          <div style={{ textAlign:'center', marginBottom:44 }}>
            <SectionBadge label="FAQ"/>
            <h2 style={{ fontSize:'clamp(26px,3.5vw,40px)', fontWeight:800, color:'#0f172a', letterSpacing:'-1px' }}>
              Frequently Asked{' '}
              <span style={{ background:'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text' }}>Questions</span>
            </h2>
          </div>
          {FAQS.map((f,i)=><FAQItem key={i} {...f}/>)}
        </div>
      </section>

      {/* ── CTA BANNER ── */}
      <section style={{ padding:'72px 24px', background:'#fff' }}>
        <div style={{ maxWidth:1100, margin:'0 auto' }}>
          <div style={{ borderRadius:32, padding:'56px 44px', textAlign:'center', background:'linear-gradient(135deg,#0f172a 0%,#1e1b4b 60%,#0c4a6e 100%)', position:'relative', overflow:'hidden' }}>
            <div style={{ position:'absolute', top:-40, right:-40, width:200, height:200, background:'radial-gradient(circle,rgba(99,102,241,.3),transparent)', borderRadius:'50%', pointerEvents:'none' }}/>
            <div style={{ position:'absolute', bottom:-40, left:-40, width:200, height:200, background:'radial-gradient(circle,rgba(6,182,212,.3),transparent)', borderRadius:'50%', pointerEvents:'none' }}/>
            <div style={{ position:'relative' }}>
              <h2 style={{ fontSize:'clamp(24px,3.5vw,40px)', fontWeight:800, color:'#fff', letterSpacing:'-0.5px', marginBottom:14 }}>
                Ready to Transform Your{' '}
                <span style={{ background:'linear-gradient(135deg,#06b6d4,#3b82f6,#a78bfa)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text' }}>Academic Journey?</span>
              </h2>
              <p style={{ fontSize:16, color:'#94a3b8', marginBottom:32, maxWidth:460, margin:'0 auto 32px' }}>Join 10,000+ students already learning smarter with EDU VISION.</p>
              <div style={{ display:'flex', gap:14, justifyContent:'center', flexWrap:'wrap' }}>
                <button onClick={()=>handleNav('register')} style={{ padding:'14px 30px', borderRadius:14, fontSize:15, fontWeight:600, color:'white', background:'linear-gradient(135deg,#06b6d4,#3b82f6,#6366f1)', border:'none', cursor:'pointer', animation:'gradShift 4s ease infinite', backgroundSize:'200% 200%' }}>Start for Free →</button>
                <button onClick={()=>handleNav('chatbot')} style={{ padding:'14px 26px', borderRadius:14, fontSize:15, fontWeight:600, background:'rgba(255,255,255,.09)', border:'1.5px solid rgba(255,255,255,.22)', color:'white', cursor:'pointer' }}>Try AI Chatbot</button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ── FOOTER ── */}
      <footer style={{ background:'#0f172a', padding:'56px 24px 28px' }}>
        <div style={{ maxWidth:1280, margin:'0 auto' }}>
          <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit,minmax(170px,1fr))', gap:36, marginBottom:44 }}>
            <div>
              <div style={{ marginBottom: 16 }}>
                <FullLogo dark height={44} />
              </div>
              <p style={{ fontSize: 13, color: '#94a3b8', lineHeight: 1.7, maxWidth: 220 }}>
                AI-powered academic platform for the next generation of VTU learners.
              </p>
              <div style={{ display:'flex', gap:9, marginTop:18 }}>
                {['𝕏','in','📘','📷'].map((s,i)=>(
                  <div key={i} style={{ width:33, height:33, borderRadius:9, fontSize:13, background:'rgba(255,255,255,.07)', border:'1px solid rgba(255,255,255,.1)', display:'flex', alignItems:'center', justifyContent:'center', cursor:'pointer', color:'#94a3b8' }}>{s}</div>
                ))}
              </div>
            </div>
            {[
              { title:'Platform', links:['AI Chatbot','RAG Assistant','Test Generator','Performance','Career Roadmap'] },
              { title:'Company', links:['About Us','Blog','Careers','Press','Contact'] },
              { title:'Support', links:['Documentation','Help Center','Privacy Policy','Terms of Service','Status'] },
            ].map(col=>(
              <div key={col.title}>
                <h4 style={{ fontSize:12, fontWeight:700, color:'#fff', marginBottom:14, letterSpacing:'0.4px', textTransform:'uppercase' }}>{col.title}</h4>
                {col.links.map(l=>(
                  <div key={l} style={{ marginBottom:9 }}>
                    <a href="#" style={{ fontSize:13.5, color:'#64748b', textDecoration:'none', transition:'color .2s' }}
                      onMouseEnter={e=>e.currentTarget.style.color='#06b6d4'}
                      onMouseLeave={e=>e.currentTarget.style.color='#64748b'}>{l}</a>
                  </div>
                ))}
              </div>
            ))}
          </div>
          <div style={{ borderTop:'1px solid rgba(255,255,255,.08)', paddingTop:24, display:'flex', justifyContent:'space-between', alignItems:'center', flexWrap:'wrap', gap:10 }}>
            <span style={{ fontSize:13, color:'#475569' }}>© 2026 EDU VISION. All rights reserved.</span>
            <span style={{ fontSize:13, color:'#475569' }}>Built for VTU students · Powered by <span style={{ background:'linear-gradient(135deg,#06b6d4,#6366f1)', WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent', backgroundClip:'text', fontWeight:600 }}>AI</span></span>
          </div>
        </div>
      </footer>
    </div>
  )
}
