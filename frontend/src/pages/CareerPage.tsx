import { useState } from 'react'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'

type NavFn = (p: string) => void

type Milestone = {
  sem: number
  title: string
  period: string
  skills: string[]
  certs: string[]
  projects: string[]
  status: 'done' | 'active' | 'upcoming'
  highlight?: string
}

function Chip({ label, color }: { label: string; color: string }) {
  return (
    <span style={{
      padding: '3px 10px', borderRadius: 20, background: `${color}15`,
      border: `1.5px solid ${color}30`, fontSize: 11.5, fontWeight: 600,
      color, whiteSpace: 'nowrap', display: 'inline-block', margin: '2px',
    }}>
      {label}
    </span>
  )
}

export default function CareerPage({ onNav }: { onNav: NavFn }) {
  const { user } = useAuth()
  const role = user?.role || 'student'

  const currentSem = user?.semester || 4
  const branchName = user?.branch || 'Computer Science & Engineering'

  // Student 8-Semester Roadmap dynamically calculated from enrolled semester
  const studentMilestones: Milestone[] = [
    {
      sem: 1, title: 'Engineering Foundations', period: 'Semester 1 (Year 1)',
      skills: ['C Programming', 'Engineering Mathematics I', 'Problem Solving with Logic'],
      certs: ['VTU Induction Program', 'NPTEL: Programming in C'],
      projects: ['Basic Computation Engine in C', 'Number Pattern Logic'],
      status: currentSem > 1 ? 'done' : currentSem === 1 ? 'active' : 'upcoming',
      highlight: currentSem > 1 ? 'Completed &bull; Foundation Cleared' : undefined,
    },
    {
      sem: 2, title: 'Applied Computational Basics', period: 'Semester 2 (Year 1)',
      skills: ['Python Fundamentals', 'Digital Electronics', 'Mathematics II'],
      certs: ['HackerRank: Python Basics'],
      projects: ['Data Parsing Tool', 'Logic Circuit Simulation'],
      status: currentSem > 2 ? 'done' : currentSem === 2 ? 'active' : 'upcoming',
      highlight: currentSem > 2 ? 'Completed &bull; Credits Earned' : undefined,
    },
    {
      sem: 3, title: 'Core Data Structures & Systems', period: 'Semester 3 (Year 2)',
      skills: ['Data Structures (C/C++)', 'Object-Oriented Programming (Java)', 'Discrete Maths'],
      certs: ['NPTEL: Data Structures & Algorithms'],
      projects: ['Student Academic Record System', 'Custom Tree & Graph Visualizer'],
      status: currentSem > 3 ? 'done' : currentSem === 3 ? 'active' : 'upcoming',
      highlight: currentSem > 3 ? 'Completed &bull; Core CS Foundation' : undefined,
    },
    {
      sem: 4, title: 'Systems & Algorithms Mastery', period: 'Semester 4 (Year 2)',
      skills: ['Design & Analysis of Algorithms', 'Operating Systems', 'DBMS & SQL', 'Computer Networks'],
      certs: ['AWS Certified Cloud Practitioner', 'MongoDB University SQL Basics'],
      projects: ['Relational Database Management System', 'Mini Process Scheduler (C)'],
      status: currentSem > 4 ? 'done' : currentSem === 4 ? 'active' : 'upcoming',
      highlight: currentSem === 4 ? 'Current Enrolled Semester 📍 Focus on CIE & Algo Projects' : undefined,
    },
    {
      sem: 5, title: 'Full-Stack & Applied AI Specialization', period: 'Semester 5 (Year 3)',
      skills: ['React.js / Next.js', 'FastAPI / Node.js Backend', 'Machine Learning Foundations'],
      certs: ['Meta Front-End Developer', 'Google Machine Learning Crash Course'],
      projects: ['AI-Powered Academic Intelligence Portal', 'Distributed Web API'],
      status: currentSem > 5 ? 'done' : currentSem === 5 ? 'active' : 'upcoming',
      highlight: 'Target: Technical Summer Internship 🚀',
    },
    {
      sem: 6, title: 'Enterprise Cloud & System Architecture', period: 'Semester 6 (Year 3)',
      skills: ['System Design', 'Docker & Kubernetes', 'Cloud Deployment (AWS/Azure)'],
      certs: ['Docker Certified Associate', 'AWS Solutions Architect Associate'],
      projects: ['Microservices E-Commerce Pipeline', 'High-Throughput Vector Search Engine'],
      status: currentSem > 6 ? 'done' : currentSem === 6 ? 'active' : 'upcoming',
      highlight: 'Internship Season & Pre-Placement Assessments',
    },
    {
      sem: 7, title: 'Pre-Placement & Industry Readiness', period: 'Semester 7 (Year 4)',
      skills: ['Advanced DSA (LeetCode 300+)', 'Low-Level & High-Level System Design', 'Technical Interviews'],
      certs: ['GATE Preparation / Industry Specialist Cert'],
      projects: ['Industry Capstone Project Stage I', 'Open Source Package Contribution'],
      status: currentSem > 7 ? 'done' : currentSem === 7 ? 'active' : 'upcoming',
      highlight: 'Campus Placement Season &bull; Target Tier-1 Tech Offer',
    },
    {
      sem: 8, title: 'Graduation & Professional Career Launch', period: 'Semester 8 (Year 4)',
      skills: ['Production Engineering', 'DevOps CI/CD', 'Engineering Leadership'],
      certs: ['VTU B.E. Degree with Honors'],
      projects: ['Final Major Project Defense', 'Research Paper Publication in IEEE/Springer'],
      status: currentSem === 8 ? 'active' : 'upcoming',
      highlight: 'Full-Time Corporate Onboarding 🎓',
    },
  ]

  const COLOR = {
    done: { bg: 'rgba(34,197,94,.08)', border: 'rgba(34,197,94,.3)', dot: '#22c55e', text: '#16a34a' },
    active: { bg: 'rgba(99,102,241,.09)', border: 'rgba(99,102,241,.4)', dot: '#6366f1', text: '#6366f1' },
    upcoming: { bg: 'rgba(148,163,184,.06)', border: 'rgba(148,163,184,.2)', dot: '#cbd5e1', text: '#94a3b8' },
  }

  return (
    <AppShell active="career" onNav={onNav} title="Academic & Career Roadmap">
      <div>

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 1. STUDENT VIEW: Personalized 8-Semester Curriculum & Career Path  */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {role === 'student' && (
          <div>
            {/* Header */}
            <div style={{
              background: 'linear-gradient(135deg,#0f172a 0%,#1e1b4b 50%,#0c4a6e 100%)',
              borderRadius: 20, padding: '24px 28px', color: '#fff', marginBottom: 24,
              display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 16,
              boxShadow: '0 8px 30px rgba(15,23,42,.25)',
            }}>
              <div>
                <div style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 9999, background: 'rgba(6,182,212,.2)', border: '1px solid rgba(6,182,212,.4)', fontSize: 11, fontWeight: 700, letterSpacing: '0.8px', color: '#38bdf8', textTransform: 'uppercase', marginBottom: 8 }}>
                  VTU Engineering Curriculum Progression
                </div>
                <h2 style={{ fontSize: 24, fontWeight: 800, margin: 0 }}>
                  {branchName} &bull; 4-Year Academic Roadmap
                </h2>
                <div style={{ fontSize: 13, color: '#94a3b8', marginTop: 6 }}>
                  Student: <strong>{user?.full_name}</strong>{user?.usn ? ` • USN: ${user.usn}` : ''} &bull; Current Status: <strong style={{ color: '#38bdf8' }}>Semester {currentSem} Active</strong>
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ fontSize: 11, color: '#94a3b8', textTransform: 'uppercase', fontWeight: 600 }}>Degree Program</div>
                <div style={{ fontSize: 15, fontWeight: 700, color: '#f1f5f9', marginTop: 2 }}>Bachelor of Engineering (B.E.)</div>
                <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>VTU 2022/2026 Scheme</div>
              </div>
            </div>

            {/* Timeline Milestones */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
              {studentMilestones.map(m => {
                const c = COLOR[m.status]
                return (
                  <div
                    key={m.sem}
                    style={{
                      background: '#ffffff', borderRadius: 18, border: `1.5px solid ${c.border}`,
                      padding: '22px 24px', boxShadow: '0 4px 16px rgba(0,0,0,.03)',
                      position: 'relative', overflow: 'hidden',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 14 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                        <div style={{ width: 34, height: 34, borderRadius: '50%', background: c.bg, border: `2px solid ${c.dot}`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13, fontWeight: 800, color: c.text }}>
                          S{m.sem}
                        </div>
                        <div>
                          <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: 0 }}>{m.title}</h3>
                          <div style={{ fontSize: 12, color: '#64748b', marginTop: 2 }}>{m.period}</div>
                        </div>
                      </div>
                      <div>
                        <span style={{ padding: '4px 12px', borderRadius: 999, background: c.bg, border: `1px solid ${c.border}`, color: c.text, fontWeight: 700, fontSize: 11, textTransform: 'uppercase' }}>
                          {m.status === 'done' ? 'Completed' : m.status === 'active' ? 'Current Semester' : 'Upcoming'}
                        </span>
                      </div>
                    </div>

                    {m.highlight && (
                      <div style={{ padding: '8px 14px', borderRadius: 10, background: c.bg, border: `1px solid ${c.border}`, fontSize: 12, fontWeight: 600, color: c.text, marginBottom: 14 }}>
                        {m.highlight}
                      </div>
                    )}

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 14, fontSize: 12.5 }}>
                      <div>
                        <div style={{ fontSize: 11, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', marginBottom: 6 }}>Key Subjects & Skills</div>
                        {m.skills.map((s, idx) => <Chip key={idx} label={s} color="#2563eb" />)}
                      </div>
                      <div>
                        <div style={{ fontSize: 11, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', marginBottom: 6 }}>Certifications / Badges</div>
                        {m.certs.map((cr, idx) => <Chip key={idx} label={cr} color="#059669" />)}
                      </div>
                      <div>
                        <div style={{ fontSize: 11, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', marginBottom: 6 }}>Recommended Project</div>
                        {m.projects.map((p, idx) => <Chip key={idx} label={p} color="#7c3aed" />)}
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 2. TEACHER VIEW: Faculty Academic Milestones & Delivery Roadmap    */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {role === 'teacher' && (
          <div>
            <div style={{
              background: 'linear-gradient(135deg,#065f46 0%,#0f172a 100%)',
              borderRadius: 20, padding: '24px 28px', color: '#fff', marginBottom: 24,
              display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              boxShadow: '0 8px 30px rgba(6,95,70,.25)',
            }}>
              <div>
                <div style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 9999, background: 'rgba(52,211,153,.2)', border: '1px solid rgba(52,211,153,.4)', fontSize: 11, fontWeight: 700, letterSpacing: '0.8px', color: '#a7f3d0', textTransform: 'uppercase', marginBottom: 8 }}>
                  Faculty Semester Delivery Governance
                </div>
                <h2 style={{ fontSize: 24, fontWeight: 800, margin: 0 }}>
                  Academic Term Milestones & Syllabus Roadmap
                </h2>
                <div style={{ fontSize: 13, color: '#a7f3d0', marginTop: 6 }}>
                  Professor <strong>{user?.full_name}</strong> &bull; Department: {user?.branch || 'Computer Science & Engineering'} &bull; Term: Even Semester 2026
                </div>
              </div>
              <button
                onClick={() => onNav('testgen')}
                style={{ padding: '10px 18px', borderRadius: 10, border: 'none', background: '#fff', color: '#065f46', fontSize: 13, fontWeight: 700, cursor: 'pointer' }}
              >
                Schedule Assessment &rarr;
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              {[
                { phase: 1, title: 'Curriculum Orientation & Course Outcomes (CO) Mapping', period: 'Weeks 1 – 3', status: 'done', tasks: ['Upload Syllabus & Course Handout', 'Establish CO-PO Articulation Matrix', 'Formulate Baseline Diagnostic Test'], highlight: 'Completed &bull; Verified by Department HOD' },
                { phase: 2, title: 'Continuous Internal Evaluation (CIE-1) & Quiz 1', period: 'Weeks 4 – 7', status: 'done', tasks: ['Administer CIE-1 Theory Paper', 'Evaluate Module 1 & 2 Course Outcomes', 'Identify At-Risk Students for Mentoring'], highlight: 'Completed &bull; Scores Published to Portal' },
                { phase: 3, title: 'Mid-Term Lab Examinations & Remedial Interventions', period: 'Weeks 8 – 11', status: 'active', tasks: ['Conduct Lab Mid-Term Practicals', 'Deploy Targeted Question Papers for Weak Areas', 'Review Student SGPA Improvement Trends'], highlight: 'Current Active Teaching Phase 📍' },
                { phase: 4, title: 'Continuous Internal Evaluation (CIE-2) & Assignment Evaluation', period: 'Weeks 12 – 14', status: 'upcoming', tasks: ['Generate Bloom\'s Taxonomy L3-L4 CIE-2 Paper', 'Finalize Assignment Marks & Seminar Reviews', 'Document Causal Outcomes of Interventions'], highlight: 'Target: Next Assessment Cycle' },
                { phase: 5, title: 'Semester End Dossier & University Portal Submission', period: 'Weeks 15 – 16', status: 'upcoming', tasks: ['Compute Cumulative CIE Marks (50 Marks)', 'Finalize Lab Marks & Viva Outcomes', 'Submit Official IA Marks to VTU Portal'], highlight: 'VTU Exam Readiness Target' },
              ].map(item => {
                const c = COLOR[item.status as 'done' | 'active' | 'upcoming']
                return (
                  <div key={item.phase} style={{ background: '#fff', borderRadius: 16, border: `1.5px solid ${c.border}`, padding: '20px 24px', boxShadow: '0 4px 14px rgba(0,0,0,.03)' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <span style={{ width: 28, height: 28, borderRadius: '50%', background: c.bg, color: c.text, display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: 13 }}>{item.phase}</span>
                        <div>
                          <h4 style={{ margin: 0, fontSize: 15, fontWeight: 700, color: '#0f172a' }}>{item.title}</h4>
                          <span style={{ fontSize: 12, color: '#64748b' }}>{item.period}</span>
                        </div>
                      </div>
                      <span style={{ padding: '3px 10px', borderRadius: 999, background: c.bg, color: c.text, fontWeight: 700, fontSize: 11, textTransform: 'uppercase' }}>
                        {item.status}
                      </span>
                    </div>

                    <div style={{ padding: '8px 12px', borderRadius: 8, background: c.bg, fontSize: 12, fontWeight: 600, color: c.text, marginBottom: 12 }}>
                      {item.highlight}
                    </div>

                    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                      {item.tasks.map((t, idx) => <Chip key={idx} label={`✓ ${t}`} color="#059669" />)}
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════════════════════ */}
        {/* 3. ADMIN VIEW: Institutional Career & Placement Strategic Roadmap   */}
        {/* ═══════════════════════════════════════════════════════════════════ */}
        {(role === 'admin' || role === 'super_admin') && (
          <div>
            <div style={{
              background: 'linear-gradient(135deg,#1e1b4b 0%,#0f172a 100%)',
              borderRadius: 20, padding: '24px 28px', color: '#fff', marginBottom: 24,
              display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              boxShadow: '0 8px 30px rgba(30,27,75,.35)',
            }}>
              <div>
                <div style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 9999, background: 'rgba(129,140,248,.2)', border: '1px solid rgba(129,140,248,.4)', fontSize: 11, fontWeight: 700, letterSpacing: '0.8px', color: '#c7d2fe', textTransform: 'uppercase', marginBottom: 8 }}>
                  Institutional Strategy & Career Enablement
                </div>
                <h2 style={{ fontSize: 24, fontWeight: 800, margin: 0 }}>
                  Institutional Career & Placement Governance Framework
                </h2>
                <div style={{ fontSize: 13, color: '#94a3b8', marginTop: 6 }}>
                  Institution: <strong style={{ color: '#fff' }}>{user?.college_name || 'Affiliated Institution'}{user?.college_code ? ` (${user.college_code})` : ''}</strong> &bull; Goal: 100% Industry Alignment
                </div>
              </div>
              <button
                onClick={() => onNav('admin-dashboard')}
                style={{ padding: '10px 18px', borderRadius: 10, border: 'none', background: 'linear-gradient(135deg,#06b6d4,#6366f1)', color: '#fff', fontSize: 13, fontWeight: 700, cursor: 'pointer' }}
              >
                Governance Center &rarr;
              </button>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 18 }}>
              {[
                { year: 'Year 1 (Semesters 1–2)', title: 'Foundational Problem Solving & Algorithmic Thinking', desc: 'Mandatory C/Python programming literacy, engineering mathematics rigor, and academic diagnostic profiling.', kpis: ['100% Student Profile Verification', 'Basic Diagnostic Testing', 'Remedial Math Bridge Courses'] },
                { year: 'Year 2 (Semesters 3–4)', title: 'Core Engineering Competence & Technical Hackathons', desc: 'In-depth mastery of Data Structures, Database Systems, Computer Networks, and initial cloud platform certifications.', kpis: ['DSA Benchmark > 75%', 'Hackathon Participation', 'AWS Cloud Foundations'] },
                { year: 'Year 3 (Semesters 5–6)', title: 'Industry Internships & Enterprise Technology Tracks', desc: 'Full-stack development, AI/ML specialization, corporate guest masterclasses, and summer internship deployments.', kpis: ['Internship Placement > 85%', 'Capstone Project Selection', 'Technical Paper Drafts'] },
                { year: 'Year 4 (Semesters 7–8)', title: 'Campus Recruitment Drives & Corporate Onboarding', desc: 'Pre-placement aptitude marathons, technical mock interviews, Tier-1 corporate hiring drives, and PPO conversions.', kpis: ['Placement Rate > 90%', 'Average Package &ge; 7.5 LPA', 'Alumni Network Linkage'] },
              ].map((card, idx) => (
                <div key={idx} style={{ background: '#fff', borderRadius: 18, border: '1px solid #e2e8f0', padding: '22px 24px', boxShadow: '0 4px 16px rgba(0,0,0,.03)' }}>
                  <div style={{ display: 'inline-block', padding: '3px 10px', borderRadius: 6, background: '#eff6ff', color: '#2563eb', fontWeight: 700, fontSize: 11, marginBottom: 8 }}>
                    {card.year}
                  </div>
                  <h3 style={{ fontSize: 16, fontWeight: 700, color: '#0f172a', margin: '4px 0 8px' }}>{card.title}</h3>
                  <p style={{ fontSize: 13, color: '#64748b', lineHeight: 1.6, marginBottom: 14 }}>{card.desc}</p>
                  <div style={{ borderTop: '1px solid #f1f5f9', paddingTop: 12 }}>
                    <div style={{ fontSize: 11, fontWeight: 700, color: '#94a3b8', textTransform: 'uppercase', marginBottom: 6 }}>Institutional Deliverables</div>
                    {card.kpis.map((kpi, kIdx) => <Chip key={kIdx} label={`✓ ${kpi}`} color="#4f46e5" />)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

      </div>
    </AppShell>
  )
}
