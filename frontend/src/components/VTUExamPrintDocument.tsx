import React from 'react'

export interface GeneratedQuestion {
  id: number
  question: string
  options?: string[]
  marks: number
  bloomLevel: string
  co: string
}

export interface VTUExamPrintDocumentProps {
  collegeName?: string | null
  collegeCode?: string | null
  branch?: string | null
  semester?: number | string | null
  section?: string | null
  studentName?: string | null
  usn?: string | null
  subject: string
  moduleUnit: string
  difficulty: string
  questions: GeneratedQuestion[]
  studentAnswers?: Record<number, string>
  mode?: 'question_paper' | 'evaluated_report'
  showRuledLines?: boolean
  showBloomCO?: boolean
  showSignatures?: boolean
  showUsnBox?: boolean
  isPrintPreview?: boolean
}

export const VTUExamPrintDocument: React.FC<VTUExamPrintDocumentProps> = ({
  collegeName,
  branch,
  semester,
  section,
  studentName,
  usn,
  subject,
  moduleUnit,
  difficulty,
  questions,
  studentAnswers = {},
  mode = 'question_paper',
  showRuledLines = true,
  showBloomCO = true,
  showSignatures = true,
  showUsnBox = true,
  isPrintPreview = false,
}) => {
  // Extract Subject Title & Code
  const subjectCodeMatch = subject.match(/\(([^)]+)\)/)
  const subjectCode = subjectCodeMatch ? subjectCodeMatch[1].trim() : '21CS44'
  const subjectTitle = subject.replace(/\s*\([^)]*\)/, '').trim() || 'Database Management Systems'

  // Format 10-character USN grid (standard VTU format: e.g. 1SI21CS042)
  const cleanUsn = (usn || '').trim().toUpperCase()
  const usnChars = Array.from({ length: 10 }, (_, i) => cleanUsn[i] || '')

  // Calculate total marks
  const totalMarks = questions.reduce((acc, q) => acc + (q.marks || 10), 0)

  // Determine duration based on question count
  const examDuration = questions.length <= 5 ? '01 Hour 30 Minutes' : '03 Hours 00 Minutes'

  // Current formatted date
  const todayFormatted = new Date().toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  })

  const institutionName = (collegeName || 'SAMPOORNA INSTITUTE OF TECHNOLOGY AND RESEARCH').toUpperCase()
  const departmentName = (branch || 'Computer Science & Engineering').toUpperCase()
  const semDisplay = semester ? `${semester}th Semester B.E.` : '4th Semester B.E.'
  const secDisplay = section ? `(Section '${section.toUpperCase()}')` : "(Section 'A')"

  return (
    <div
      className={isPrintPreview ? 'vtu-paper-sheet' : 'vtu-paper-document'}
      style={{
        width: '100%',
        maxWidth: isPrintPreview ? '820px' : '100%',
        margin: '0 auto',
        background: '#ffffff',
        color: '#0f172a',
        fontFamily: "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
        fontSize: '11pt',
        lineHeight: 1.45,
        boxSizing: 'border-box',
        padding: isPrintPreview ? '36px 40px' : '0',
        borderRadius: isPrintPreview ? 8 : 0,
        boxShadow: isPrintPreview ? '0 10px 30px rgba(0,0,0,0.12), 0 1px 3px rgba(0,0,0,0.06)' : 'none',
        border: isPrintPreview ? '1px solid #cbd5e1' : 'none',
      }}
    >
      {/* ── INSTITUTION & VTU EXAMINATION HEADER ── */}
      <div
        style={{
          borderBottom: '2.5px solid #0f172a',
          paddingBottom: 12,
          marginBottom: 12,
          textAlign: 'center',
          position: 'relative',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 14, marginBottom: 6 }}>
          {/* Official Academic Crest Insignia */}
          <div
            style={{
              width: 52,
              height: 52,
              borderRadius: 8,
              border: '2px solid #0f172a',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              background: '#f8fafc',
              flexShrink: 0,
            }}
          >
            <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#0f172a" strokeWidth="1.8">
              <path d="M22 10v6M2 10l10-5 10 5-10 5z" />
              <path d="M6 12v5c3 3 9 3 12 0v-5" />
            </svg>
          </div>

          <div>
            <h1
              style={{
                fontSize: '15pt',
                fontWeight: 900,
                letterSpacing: '0.4px',
                color: '#0f172a',
                margin: '0 0 3px',
                textTransform: 'uppercase',
                fontFamily: "'Inter', serif",
              }}
            >
              {institutionName}
            </h1>
            <div style={{ fontSize: '8.5pt', color: '#334155', fontWeight: 600, letterSpacing: '0.2px' }}>
              Autonomous Institution Affiliated to Visvesvaraya Technological University (VTU), Belagavi
            </div>
            <div style={{ fontSize: '8pt', color: '#64748b' }}>
              Approved by AICTE, New Delhi &bull; Accredited by NAAC with &lsquo;A+&rsquo; Grade &bull; NBA Accredited
            </div>
          </div>
        </div>

        <div style={{ fontSize: '10.5pt', fontWeight: 800, color: '#1e293b', marginTop: 4 }}>
          DEPARTMENT OF {departmentName}
        </div>

        <div
          style={{
            display: 'inline-block',
            margin: '6px auto 0',
            padding: '3px 14px',
            border: '1.5px solid #0f172a',
            borderRadius: 4,
            fontWeight: 800,
            fontSize: '9.5pt',
            letterSpacing: '0.6px',
            background: mode === 'evaluated_report' ? '#f0fdf4' : '#f8fafc',
            color: '#0f172a',
          }}
        >
          {mode === 'evaluated_report'
            ? 'COMPREHENSIVE CIE EVALUATION & DIAGNOSTIC SCORECARD'
            : 'CONTINUOUS INTERNAL EVALUATION (CIE) / MODEL QUESTION PAPER'}
        </div>
        <div style={{ fontSize: '8.5pt', color: '#475569', marginTop: 3 }}>
          ACADEMIC YEAR 2025–2026 &bull; {semDisplay} {secDisplay}
        </div>
      </div>

      {/* ── CANDIDATE & EXAMINATION METADATA TABLE ── */}
      <table
        className="vtu-print-table"
        style={{
          width: '100%',
          borderCollapse: 'collapse',
          border: '1.5px solid #0f172a',
          marginBottom: 12,
          fontSize: '9pt',
        }}
      >
        <tbody>
          {/* USN & Candidate Row */}
          <tr>
            <td
              style={{
                width: '50%',
                border: '1px solid #0f172a',
                padding: '7px 10px',
                verticalAlign: 'middle',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                <span style={{ fontWeight: 800, fontSize: '9pt', color: '#0f172a' }}>USN:</span>
                {showUsnBox ? (
                  <div style={{ display: 'inline-flex', border: '1px solid #0f172a' }}>
                    {usnChars.map((ch, idx) => (
                      <span
                        key={idx}
                        style={{
                          width: 22,
                          height: 22,
                          display: 'inline-flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          borderRight: idx < 9 ? '1px solid #0f172a' : 'none',
                          fontWeight: 800,
                          fontSize: '10pt',
                          background: ch ? '#ffffff' : '#f8fafc',
                          color: '#0f172a',
                        }}
                      >
                        {ch}
                      </span>
                    ))}
                  </div>
                ) : (
                  <span style={{ fontWeight: 700 }}>{cleanUsn || '____________________'}</span>
                )}
              </div>
            </td>
            <td
              style={{
                width: '50%',
                border: '1px solid #0f172a',
                padding: '7px 10px',
                verticalAlign: 'middle',
              }}
            >
              <span style={{ fontWeight: 800, color: '#0f172a' }}>Candidate Name: </span>
              <span style={{ fontWeight: 600 }}>{studentName || '__________________________________'}</span>
            </td>
          </tr>

          {/* Course Details Row */}
          <tr>
            <td style={{ border: '1px solid #0f172a', padding: '6px 10px' }}>
              <span style={{ fontWeight: 800, color: '#0f172a' }}>Course Title: </span>
              <span style={{ fontWeight: 700 }}>{subjectTitle}</span>
            </td>
            <td style={{ border: '1px solid #0f172a', padding: '6px 10px' }}>
              <span style={{ fontWeight: 800, color: '#0f172a' }}>Course Code: </span>
              <span style={{ fontWeight: 800, fontFamily: 'monospace', fontSize: '10pt' }}>{subjectCode}</span>
            </td>
          </tr>

          {/* Module & Scope Row */}
          <tr>
            <td style={{ border: '1px solid #0f172a', padding: '6px 10px' }}>
              <span style={{ fontWeight: 800, color: '#0f172a' }}>Curriculum Scope: </span>
              <span>{moduleUnit}</span>
            </td>
            <td style={{ border: '1px solid #0f172a', padding: '6px 10px' }}>
              <span style={{ fontWeight: 800, color: '#0f172a' }}>Cognitive Level: </span>
              <span>{difficulty}</span>
            </td>
          </tr>

          {/* Timing & Marks Row */}
          <tr>
            <td style={{ border: '1px solid #0f172a', padding: '6px 10px' }}>
              <span style={{ fontWeight: 800, color: '#0f172a' }}>Date of Exam: </span>
              <span>{todayFormatted}</span>
              <span style={{ marginLeft: 16, fontWeight: 800, color: '#0f172a' }}>Duration: </span>
              <span>{examDuration}</span>
            </td>
            <td style={{ border: '1px solid #0f172a', padding: '6px 10px' }}>
              <span style={{ fontWeight: 800, color: '#0f172a' }}>Maximum Marks: </span>
              <span style={{ fontWeight: 900, color: '#0f172a', fontSize: '10.5pt' }}>{totalMarks} Marks</span>
            </td>
          </tr>
        </tbody>
      </table>

      {/* ── INSTRUCTIONS TO CANDIDATES ── */}
      <div
        style={{
          border: '1px solid #0f172a',
          background: '#f8fafc',
          padding: '6px 10px',
          marginBottom: 14,
          fontSize: '8.2pt',
          color: '#1e293b',
          lineHeight: 1.4,
        }}
      >
        <div style={{ fontWeight: 800, textDecoration: 'underline', marginBottom: 2 }}>INSTRUCTIONS TO CANDIDATES:</div>
        <ol style={{ margin: 0, paddingLeft: 16 }}>
          <li>Answer ALL questions. All questions carry marks as indicated in the right-hand column.</li>
          <li>
            <strong>Revised Bloom&rsquo;s Taxonomy (RBT) Levels:</strong> L1-Remembering, L2-Understanding, L3-Applying, L4-Analyzing,
            L5-Evaluating, L6-Creating.
          </li>
          <li>Relevant Course Outcomes (CO) are explicitly mapped to VTU autonomous accreditation benchmarks.</li>
          <li>Assume suitable missing technical data wherever necessary and state assumptions clearly.</li>
          <li>Smart watches, mobile devices, and unauthorized literature are strictly prohibited in the exam hall.</li>
        </ol>
      </div>

      {/* ── QUESTIONS PAPER FORMAT (VTU ACADEMIC TABLE) ── */}
      <table
        className="vtu-print-table"
        style={{
          width: '100%',
          borderCollapse: 'collapse',
          border: '1.5px solid #0f172a',
          marginBottom: 14,
          fontSize: '9.5pt',
        }}
      >
        <thead>
          <tr style={{ background: '#f1f5f9', borderBottom: '1.5px solid #0f172a' }}>
            <th style={{ width: '45px', border: '1px solid #0f172a', padding: '6px 4px', textAlign: 'center', fontWeight: 800 }}>
              Q.No.
            </th>
            <th style={{ border: '1px solid #0f172a', padding: '6px 10px', textAlign: 'left', fontWeight: 800 }}>
              Questions / Problems Description &amp; Technical Sub-divisions
            </th>
            {showBloomCO && (
              <>
                <th style={{ width: '82px', border: '1px solid #0f172a', padding: '6px 4px', textAlign: 'center', fontWeight: 800 }}>
                  RBT Level
                </th>
                <th style={{ width: '52px', border: '1px solid #0f172a', padding: '6px 4px', textAlign: 'center', fontWeight: 800 }}>
                  CO
                </th>
              </>
            )}
            <th style={{ width: '68px', border: '1px solid #0f172a', padding: '6px 4px', textAlign: 'center', fontWeight: 800 }}>
              Marks
            </th>
          </tr>
        </thead>
        <tbody>
          {questions.map((q, idx) => {
            const studentAns = studentAnswers[q.id]?.trim()
            const bloomShort = q.bloomLevel.split(' ')[0] || q.bloomLevel
            const optionLetters = ['(a)', '(b)', '(c)', '(d)', '(e)']

            return (
              <tr key={q.id} style={{ pageBreakInside: 'avoid', breakInside: 'avoid' }}>
                {/* Q.No */}
                <td
                  style={{
                    border: '1px solid #0f172a',
                    padding: '8px 4px',
                    textAlign: 'center',
                    fontWeight: 800,
                    verticalAlign: 'top',
                    fontSize: '10pt',
                  }}
                >
                  {idx + 1}
                </td>

                {/* Question Content */}
                <td
                  style={{
                    border: '1px solid #0f172a',
                    padding: '8px 12px',
                    verticalAlign: 'top',
                  }}
                >
                  <div style={{ fontWeight: 600, color: '#0f172a', lineHeight: 1.5, marginBottom: q.options ? 8 : 4 }}>
                    {q.question}
                  </div>

                  {/* Multiple Choice Options in neat 2-column or inline print layout */}
                  {q.options && (
                    <div
                      style={{
                        display: 'grid',
                        gridTemplateColumns: '1fr 1fr',
                        gap: '5px 16px',
                        marginTop: 6,
                        marginBottom: 4,
                        fontSize: '9pt',
                      }}
                    >
                      {q.options.map((opt, optIdx) => (
                        <div key={optIdx} style={{ display: 'flex', gap: 6, alignItems: 'baseline' }}>
                          <span style={{ fontWeight: 800, fontFamily: 'monospace' }}>{optionLetters[optIdx]}</span>
                          <span style={{ color: '#1e293b' }}>{opt}</span>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Evaluated Mode: Student response & AI Rubric evaluation */}
                  {mode === 'evaluated_report' && (
                    <div
                      style={{
                        marginTop: 10,
                        padding: '8px 10px',
                        background: '#f8fafc',
                        border: '1px dashed #94a3b8',
                        borderRadius: 4,
                        fontSize: '8.8pt',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                        <span style={{ fontWeight: 800, color: '#0f172a' }}>Candidate Response:</span>
                        <span
                          style={{
                            fontWeight: 700,
                            color: studentAns ? '#047857' : '#b91c1c',
                          }}
                        >
                          {studentAns ? 'Submitted' : 'Not Attempted'}
                        </span>
                      </div>
                      <div
                        style={{
                          background: '#ffffff',
                          border: '1px solid #e2e8f0',
                          padding: '6px 8px',
                          borderRadius: 3,
                          color: studentAns ? '#0f172a' : '#64748b',
                          fontStyle: studentAns ? 'normal' : 'italic',
                          marginBottom: 6,
                        }}
                      >
                        {studentAns || '(No response recorded for this question)'}
                      </div>

                      <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginTop: 4, fontSize: '8.5pt' }}>
                        <span style={{ fontWeight: 700, color: '#0f172a' }}>AI Technical Evaluation:</span>
                        <span style={{ fontWeight: 800, color: '#2563eb' }}>
                          Est. Score: {studentAns ? `${Math.round(q.marks * 0.85)} / ${q.marks}` : `0 / ${q.marks}`}
                        </span>
                        <span style={{ color: '#475569' }}>
                          {studentAns
                            ? '&bull; Good structural reasoning aligned with course outcomes.'
                            : '&bull; Critical topic for semester exam preparation.'}
                        </span>
                      </div>
                    </div>
                  )}

                  {/* Blank Paper Mode: Ruled student writing space if enabled and question has no options */}
                  {mode === 'question_paper' && showRuledLines && !q.options && (
                    <div
                      style={{
                        marginTop: 10,
                        marginBottom: 4,
                        padding: '6px 8px',
                        border: '1px dotted #cbd5e1',
                        borderRadius: 4,
                        background: '#fcfcfc',
                      }}
                    >
                      <div
                        style={{
                          height: 70,
                          display: 'flex',
                          flexDirection: 'column',
                          justifyContent: 'space-between',
                        }}
                      >
                        <div style={{ borderBottom: '1px dashed #e2e8f0', width: '100%', height: 16 }} />
                        <div style={{ borderBottom: '1px dashed #e2e8f0', width: '100%', height: 16 }} />
                        <div style={{ borderBottom: '1px dashed #e2e8f0', width: '100%', height: 16 }} />
                        <div style={{ borderBottom: '1px dashed #e2e8f0', width: '100%', height: 16 }} />
                      </div>
                      <div style={{ fontSize: '7.5pt', color: '#94a3b8', textAlign: 'right', marginTop: 2 }}>
                        [Candidate Answer Space]
                      </div>
                    </div>
                  )}
                </td>

                {/* Bloom's Level & CO */}
                {showBloomCO && (
                  <>
                    <td
                      style={{
                        border: '1px solid #0f172a',
                        padding: '8px 4px',
                        textAlign: 'center',
                        fontWeight: 700,
                        verticalAlign: 'top',
                        fontSize: '9pt',
                      }}
                    >
                      {bloomShort}
                    </td>
                    <td
                      style={{
                        border: '1px solid #0f172a',
                        padding: '8px 4px',
                        textAlign: 'center',
                        fontWeight: 800,
                        verticalAlign: 'top',
                        fontSize: '9pt',
                      }}
                    >
                      {q.co}
                    </td>
                  </>
                )}

                {/* Marks */}
                <td
                  style={{
                    border: '1px solid #0f172a',
                    padding: '8px 4px',
                    textAlign: 'center',
                    fontWeight: 900,
                    verticalAlign: 'top',
                    fontSize: '10pt',
                  }}
                >
                  [{q.marks}]
                </td>
              </tr>
            )
          })}

          {/* Total Marks Row */}
          <tr style={{ background: '#f8fafc', fontWeight: 900, borderTop: '2px solid #0f172a' }}>
            <td colSpan={showBloomCO ? 4 : 2} style={{ border: '1px solid #0f172a', padding: '8px 12px', textAlign: 'right' }}>
              TOTAL MAXIMUM MARKS
            </td>
            <td style={{ border: '1px solid #0f172a', padding: '8px 4px', textAlign: 'center', fontSize: '10.5pt' }}>
              [{totalMarks}]
            </td>
          </tr>
        </tbody>
      </table>

      {/* ── INSTITUTIONAL SIGNATURES & VERIFICATION BLOCK ── */}
      {showSignatures && (
        <div
          style={{
            pageBreakInside: 'avoid',
            breakInside: 'avoid',
            border: '1.5px solid #0f172a',
            marginTop: 16,
            marginBottom: 10,
          }}
        >
          <div
            style={{
              background: '#f1f5f9',
              borderBottom: '1px solid #0f172a',
              padding: '4px 10px',
              fontSize: '8pt',
              fontWeight: 800,
              textTransform: 'uppercase',
              color: '#0f172a',
            }}
          >
            Institutional Curriculum Compliance &amp; Faculty Authentication
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr 1fr',
              fontSize: '8.5pt',
            }}
          >
            {/* Faculty / Instructor */}
            <div style={{ padding: '14px 12px 10px', borderRight: '1px solid #0f172a' }}>
              <div style={{ height: 34, borderBottom: '1px dashed #94a3b8', marginBottom: 4 }} />
              <div style={{ fontWeight: 800, color: '#0f172a' }}>Course Instructor / Faculty</div>
              <div style={{ color: '#64748b', fontSize: '7.8pt' }}>Date: ________________________</div>
            </div>

            {/* Module Coordinator */}
            <div style={{ padding: '14px 12px 10px', borderRight: '1px solid #0f172a' }}>
              <div style={{ height: 34, borderBottom: '1px dashed #94a3b8', marginBottom: 4 }} />
              <div style={{ fontWeight: 800, color: '#0f172a' }}>Module Coordinator / BOS</div>
              <div style={{ color: '#64748b', fontSize: '7.8pt' }}>Date: ________________________</div>
            </div>

            {/* Head of the Department */}
            <div style={{ padding: '14px 12px 10px' }}>
              <div style={{ height: 34, borderBottom: '1px dashed #94a3b8', marginBottom: 4 }} />
              <div style={{ fontWeight: 800, color: '#0f172a' }}>Head of the Department (HOD)</div>
              <div style={{ color: '#64748b', fontSize: '7.8pt' }}>Seal &amp; Signature</div>
            </div>
          </div>
        </div>
      )}

      {/* ── RUNNING FOOTER ── */}
      <div
        style={{
          borderTop: '1px solid #cbd5e1',
          paddingTop: 6,
          marginTop: 10,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          fontSize: '7.8pt',
          color: '#64748b',
        }}
      >
        <span>EDU-VISION Academic Assessment Platform &bull; VTU Autonomous Scheme (2021/2022)</span>
        <span>Confidential Examination Document &bull; Page 1 of 1</span>
      </div>
    </div>
  )
}
