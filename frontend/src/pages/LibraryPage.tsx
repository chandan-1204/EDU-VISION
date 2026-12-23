/**
 * src/pages/LibraryPage.tsx
 * -------------------------
 * Phase 32 — Institution-Aware Notes & Resource Access Control UI
 *
 * Displays study documents and resources strictly scoped to the authenticated
 * user's institution, role, branch, semester, and access permissions.
 *
 * Features:
 * - Real-time filtering by search query, subject, semester, branch, and access scope.
 * - Role-tailored views: students see authorized notes; teachers/admins get upload & metadata controls.
 * - Upload & Edit Metadata modals with granular access scope configuration.
 */

import React, { useCallback, useEffect, useMemo, useState } from 'react'
import { useParams } from 'react-router-dom'
import { AppShell } from '../components/AppShell'
import { useAuth } from '../context/AuthContext'
import {
  listDocuments,
  updateDocumentMetadata,
  deleteDocument,
  uploadDocument,
  downloadDocumentFile,
  type DocumentItem,
  type DocumentFilterParams,
  type DocumentMetadataUpdatePayload,
} from '../services/api'

interface LibraryPageProps {
  onNav: (page: string) => void
}

const SCOPE_CONFIG: Record<
  string,
  { label: string; icon: string; bg: string; text: string; border: string }
> = {
  public: {
    label: 'Public Reference',
    icon: '🌐',
    bg: 'rgba(16, 185, 129, 0.08)',
    text: '#059669',
    border: 'rgba(16, 185, 129, 0.25)',
  },
  institution: {
    label: 'Institution-Wide',
    icon: '🏛️',
    bg: 'rgba(99, 102, 241, 0.08)',
    text: '#4f46e5',
    border: 'rgba(99, 102, 241, 0.25)',
  },
  branch: {
    label: 'Branch-Specific',
    icon: '🌿',
    bg: 'rgba(6, 182, 212, 0.08)',
    text: '#0891b2',
    border: 'rgba(6, 182, 212, 0.25)',
  },
  semester: {
    label: 'Semester-Specific',
    icon: '🎯',
    bg: 'rgba(245, 158, 11, 0.08)',
    text: '#d97706',
    border: 'rgba(245, 158, 11, 0.25)',
  },
  subject: {
    label: 'Subject-Specific',
    icon: '📚',
    bg: 'rgba(139, 92, 246, 0.08)',
    text: '#7c3aed',
    border: 'rgba(139, 92, 246, 0.25)',
  },
  module: {
    label: 'Module-Specific',
    icon: '📑',
    bg: 'rgba(236, 72, 153, 0.08)',
    text: '#db2777',
    border: 'rgba(236, 72, 153, 0.25)',
  },
  private: {
    label: 'Private Draft',
    icon: '🔒',
    bg: 'rgba(100, 116, 139, 0.08)',
    text: '#475569',
    border: 'rgba(100, 116, 139, 0.25)',
  },
}

export default function LibraryPage({ onNav }: LibraryPageProps) {
  const { user } = useAuth()
  const { documentId: routeDocumentId } = useParams<{ documentId?: string }>()

  const [documents, setDocuments] = useState<DocumentItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Filter state
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedSubject, setSelectedSubject] = useState<string>('all')
  const [selectedSemester, setSelectedSemester] = useState<string>('all')
  const [selectedBranch, setSelectedBranch] = useState<string>('all')
  const [selectedScope, setSelectedScope] = useState<string>('all')
  const [mineOnly, setMineOnly] = useState(false)

  // Upload Modal State
  const [showUploadModal, setShowUploadModal] = useState(false)
  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [uploadTitle, setUploadTitle] = useState('')
  const [uploadSubject, setUploadSubject] = useState('')
  const [uploadSemester, setUploadSemester] = useState(user?.semester ? String(user.semester) : '')
  const [uploadBranch, setUploadBranch] = useState(user?.branch || '')
  const [uploadModule, setUploadModule] = useState<string>('')
  const [uploadYear, setUploadYear] = useState('2025-2026')
  const [uploadScope, setUploadScope] = useState(user?.role === 'student' ? 'private' : 'institution')
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [uploadSuccessDoc, setUploadSuccessDoc] = useState<{ id: string; title: string; chunks?: number } | null>(null)

  // Download State
  const [downloadingDocId, setDownloadingDocId] = useState<string | null>(null)

  // Edit Modal State
  const [editingDoc, setEditingDoc] = useState<DocumentItem | null>(null)
  const [editTitle, setEditTitle] = useState('')
  const [editSubject, setEditSubject] = useState('')
  const [editSemester, setEditSemester] = useState('')
  const [editBranch, setEditBranch] = useState('')
  const [editModule, setEditModule] = useState<string>('')
  const [editYear, setEditYear] = useState('')
  const [editScope, setEditScope] = useState('institution')
  const [editVisibility, setEditVisibility] = useState('shared')
  const [savingEdit, setSavingEdit] = useState(false)

  const isFacultyOrAdmin = user?.role === 'teacher' || user?.role === 'admin' || user?.role === 'super_admin'

  // Fetch documents from backend
  const fetchDocs = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params: DocumentFilterParams = {}
      if (mineOnly) params.mine_only = true
      if (selectedSemester !== 'all') params.semester = selectedSemester
      if (selectedBranch !== 'all') params.branch = selectedBranch
      if (selectedScope !== 'all') params.access_scope = selectedScope

      const data = await listDocuments(params)
      setDocuments(data.documents || [])
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load study resources.')
    } finally {
      setLoading(false)
    }
  }, [mineOnly, selectedSemester, selectedBranch, selectedScope])

  useEffect(() => {
    fetchDocs()
  }, [fetchDocs])

  // Extract unique subjects for dropdown
  const availableSubjects = useMemo(() => {
    const set = new Set<string>()
    documents.forEach((d) => {
      if (d.subject) set.add(d.subject)
    })
    return Array.from(set).sort()
  }, [documents])

  // Filter documents (honors deep-link /documents/:documentId when navigated directly)
  const filteredDocuments = useMemo(() => {
    if (routeDocumentId) {
      return documents.filter((doc) => doc.id === routeDocumentId)
    }
    return documents.filter((doc) => {
      if (selectedSubject !== 'all' && doc.subject !== selectedSubject) {
        return false
      }
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase()
        const matchTitle = (doc.title || '').toLowerCase().includes(q)
        const matchFile = (doc.filename || '').toLowerCase().includes(q)
        const matchSub = (doc.subject || '').toLowerCase().includes(q)
        const matchBranch = (doc.branch || '').toLowerCase().includes(q)
        if (!matchTitle && !matchFile && !matchSub && !matchBranch) return false
      }
      return true
    })
  }, [documents, selectedSubject, searchQuery, routeDocumentId])

  // Handle Upload
  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!uploadFile) {
      setUploadError('Please select a PDF file.')
      return
    }

    setUploading(true)
    setUploadError(null)

    try {
      const formData = new FormData()
      formData.append('file', uploadFile)
      if (uploadTitle) formData.append('title', uploadTitle)
      if (uploadSubject) formData.append('subject', uploadSubject)
      if (uploadSemester) formData.append('semester', uploadSemester)
      if (uploadBranch) formData.append('branch', uploadBranch)
      if (uploadModule) formData.append('module', uploadModule)
      if (uploadYear) formData.append('academic_year', uploadYear)
      if (uploadScope) formData.append('access_scope', uploadScope)
      formData.append('visibility', uploadScope === 'private' ? 'private' : 'shared')

      const res = await uploadDocument(formData)
      setUploadSuccessDoc({
        id: res.document_id,
        title: uploadTitle || uploadFile.name,
        chunks: res.total_chunks,
      })
      setUploadFile(null)
      setUploadTitle('')
      setUploadSubject('')
      setUploadModule('')
      fetchDocs()
    } catch (err: unknown) {
      setUploadError(err instanceof Error ? err.message : 'Upload failed.')
    } finally {
      setUploading(false)
    }
  }

  // Handle Download
  const handleDownload = async (doc: DocumentItem) => {
    try {
      setDownloadingDocId(doc.id)
      await downloadDocumentFile(doc.id, doc.filename || `${doc.title || 'document'}.pdf`)
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to download document.')
    } finally {
      setDownloadingDocId(null)
    }
  }

  // Open Edit Modal
  const openEditModal = (doc: DocumentItem) => {
    setEditingDoc(doc)
    setEditTitle(doc.title || doc.filename || '')
    setEditSubject(doc.subject || '')
    setEditSemester(doc.semester || '')
    setEditBranch(doc.branch || '')
    setEditModule(doc.module !== undefined && doc.module !== null ? String(doc.module) : '')
    setEditYear(doc.academic_year || '')
    setEditScope(doc.access_scope || 'institution')
    setEditVisibility(doc.visibility || 'shared')
  }

  // Handle Edit Submit
  const handleEditSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingDoc) return

    setSavingEdit(true)
    try {
      const payload: DocumentMetadataUpdatePayload = {
        title: editTitle,
        subject: editSubject,
        semester: editSemester,
        branch: editBranch,
        academic_year: editYear,
        access_scope: editScope,
        visibility: editVisibility,
      }
      if (editModule) {
        payload.module = parseInt(editModule, 10)
      }

      await updateDocumentMetadata(editingDoc.id, payload)
      setEditingDoc(null)
      fetchDocs()
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to update document.')
    } finally {
      setSavingEdit(false)
    }
  }

  // Handle Delete
  const handleDeleteDoc = async (doc: DocumentItem) => {
    if (!window.confirm(`Are you sure you want to delete "${doc.title || doc.filename}"?`)) {
      return
    }
    try {
      await deleteDocument(doc.id)
      fetchDocs()
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to delete document.')
    }
  }

  return (
    <AppShell active="library" onNav={onNav} title="Study Notes & Library">
      <div style={{ maxWidth: 1280, margin: '0 auto', padding: '0 8px 40px' }}>
        {/* Header Hero */}
        <div
          style={{
            background: 'linear-gradient(135deg, rgba(255,255,255,0.95), rgba(248,250,252,0.9))',
            backdropFilter: 'blur(20px)',
            borderRadius: 20,
            border: '1px solid rgba(226, 232, 240, 0.8)',
            padding: '24px 28px',
            marginBottom: 24,
            boxShadow: '0 4px 20px rgba(0,0,0,0.04)',
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 16,
          }}
        >
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
              <span style={{ fontSize: 26 }}>📚</span>
              <h1 style={{ fontSize: 22, fontWeight: 800, color: '#0f172a', margin: 0 }}>
                Study Notes & Curricular Library
              </h1>
            </div>
            <p style={{ fontSize: 13.5, color: '#64748b', margin: 0 }}>
              Access-controlled academic textbooks, faculty notes, and syllabus resources scoped to your institution.
            </p>
            {user && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 12 }}>
                {user.college_name && (
                  <span
                    style={{
                      fontSize: 12,
                      fontWeight: 600,
                      background: 'rgba(99,102,241,0.08)',
                      color: '#4f46e5',
                      padding: '4px 10px',
                      borderRadius: 20,
                      border: '1px solid rgba(99,102,241,0.2)',
                    }}
                  >
                    🏛️ {user.college_name}
                  </span>
                )}
                {user.branch && (
                  <span
                    style={{
                      fontSize: 12,
                      fontWeight: 600,
                      background: 'rgba(6,182,212,0.08)',
                      color: '#0891b2',
                      padding: '4px 10px',
                      borderRadius: 20,
                      border: '1px solid rgba(6,182,212,0.2)',
                    }}
                  >
                    🌿 {user.branch}
                  </span>
                )}
                {user.semester && (
                  <span
                    style={{
                      fontSize: 12,
                      fontWeight: 600,
                      background: 'rgba(245,158,11,0.08)',
                      color: '#d97706',
                      padding: '4px 10px',
                      borderRadius: 20,
                      border: '1px solid rgba(245,158,11,0.2)',
                    }}
                  >
                    🎯 Semester {user.semester}
                  </span>
                )}
                <span
                  style={{
                    fontSize: 12,
                    fontWeight: 600,
                    background: 'rgba(100,116,139,0.08)',
                    color: '#475569',
                    padding: '4px 10px',
                    borderRadius: 20,
                    border: '1px solid rgba(100,116,139,0.2)',
                    textTransform: 'uppercase',
                  }}
                >
                  Role: {user.role}
                </span>
              </div>
            )}
          </div>

          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            <button
              onClick={() => {
                setUploadSuccessDoc(null)
                setUploadError(null)
                setShowUploadModal(true)
              }}
              style={{
                background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                color: '#fff',
                border: 'none',
                padding: '10px 20px',
                borderRadius: 12,
                fontSize: 13.5,
                fontWeight: 600,
                cursor: 'pointer',
                boxShadow: '0 4px 14px rgba(99,102,241,0.25)',
                display: 'flex',
                alignItems: 'center',
                gap: 8,
              }}
            >
              <span>📤</span> {user?.role === 'student' ? 'Upload PDF / Notes' : 'Upload Study Material'}
            </button>
            <button
              onClick={() => onNav('rag')}
              style={{
                background: 'rgba(99,102,241,0.08)',
                color: '#4f46e5',
                border: '1px solid rgba(99,102,241,0.25)',
                padding: '10px 18px',
                borderRadius: 12,
                fontSize: 13.5,
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: 6,
              }}
            >
              <span>🤖</span> Ask RAG AI
            </button>
          </div>
        </div>

        {/* Filter Toolbar */}
        <div
          style={{
            background: 'rgba(255,255,255,0.85)',
            backdropFilter: 'blur(16px)',
            borderRadius: 16,
            border: '1px solid rgba(226, 232, 240, 0.7)',
            padding: '16px 20px',
            marginBottom: 20,
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            gap: 12,
          }}
        >
          {/* Search Box */}
          <div style={{ flex: '1 1 240px', minWidth: 200, position: 'relative' }}>
            <span style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }}>
              🔍
            </span>
            <input
              type="text"
              placeholder="Search notes by title, topic, or keyword..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{
                width: '100%',
                padding: '9px 12px 9px 36px',
                borderRadius: 10,
                border: '1px solid #e2e8f0',
                fontSize: 13,
                outline: 'none',
                background: '#f8fafc',
              }}
            />
          </div>

          {/* Subject Filter */}
          <select
            value={selectedSubject}
            onChange={(e) => setSelectedSubject(e.target.value)}
            style={{
              padding: '9px 12px',
              borderRadius: 10,
              border: '1px solid #e2e8f0',
              fontSize: 13,
              background: '#f8fafc',
              color: '#334155',
            }}
          >
            <option value="all">All Subjects ({availableSubjects.length})</option>
            {availableSubjects.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>

          {/* Semester Filter */}
          <select
            value={selectedSemester}
            onChange={(e) => setSelectedSemester(e.target.value)}
            style={{
              padding: '9px 12px',
              borderRadius: 10,
              border: '1px solid #e2e8f0',
              fontSize: 13,
              background: '#f8fafc',
              color: '#334155',
            }}
          >
            <option value="all">All Semesters</option>
            {[1, 2, 3, 4, 5, 6, 7, 8].map((sem) => (
              <option key={sem} value={String(sem)}>
                Semester {sem}
              </option>
            ))}
          </select>

          {/* Branch Filter */}
          <select
            value={selectedBranch}
            onChange={(e) => setSelectedBranch(e.target.value)}
            style={{
              padding: '9px 12px',
              borderRadius: 10,
              border: '1px solid #e2e8f0',
              fontSize: 13,
              background: '#f8fafc',
              color: '#334155',
            }}
          >
            <option value="all">All Branches</option>
            {['CSE', 'ISE', 'AIML', 'ECE', 'ME', 'CV', 'EEE'].map((b) => (
              <option key={b} value={b}>
                {b}
              </option>
            ))}
          </select>

          {/* Access Scope Filter */}
          <select
            value={selectedScope}
            onChange={(e) => setSelectedScope(e.target.value)}
            style={{
              padding: '9px 12px',
              borderRadius: 10,
              border: '1px solid #e2e8f0',
              fontSize: 13,
              background: '#f8fafc',
              color: '#334155',
            }}
          >
            <option value="all">All Access Scopes</option>
            <option value="institution">🏛️ Institution-Wide</option>
            <option value="branch">🌿 Branch-Specific</option>
            <option value="semester">🎯 Semester-Specific</option>
            <option value="subject">📚 Subject-Specific</option>
            <option value="module">📑 Module-Specific</option>
            <option value="public">🌐 Public Reference</option>
            <option value="private">🔒 Private Only</option>
          </select>

          {/* Mine Only Toggle */}
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13, color: '#475569', cursor: 'pointer', marginLeft: 4 }}>
            <input
              type="checkbox"
              checked={mineOnly}
              onChange={(e) => setMineOnly(e.target.checked)}
              style={{ cursor: 'pointer' }}
            />
            My Uploads
          </label>
        </div>

        {/* Error Message */}
        {error && (
          <div
            style={{
              background: 'rgba(239, 68, 68, 0.08)',
              border: '1px solid rgba(239, 68, 68, 0.25)',
              borderRadius: 12,
              padding: '12px 18px',
              color: '#dc2626',
              fontSize: 13.5,
              marginBottom: 16,
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              gap: 12,
            }}
          >
            <span>
              {error === '__401__'
                ? '⚠️ Your session has expired. Please log in again to view and upload study materials.'
                : `⚠️ ${error}`}
            </span>
            {error === '__401__' ? (
              <button
                onClick={() => onNav('login')}
                style={{
                  background: '#dc2626',
                  color: '#ffffff',
                  border: 'none',
                  padding: '6px 14px',
                  borderRadius: 8,
                  fontWeight: 600,
                  fontSize: 12.5,
                  cursor: 'pointer',
                  flexShrink: 0,
                }}
              >
                Log In Again
              </button>
            ) : (
              <button
                onClick={fetchDocs}
                style={{
                  background: 'none',
                  border: 'none',
                  color: '#dc2626',
                  fontWeight: 600,
                  cursor: 'pointer',
                  textDecoration: 'underline',
                  flexShrink: 0,
                }}
              >
                Retry
              </button>
            )}
          </div>
        )}

        {/* Document Grid */}
        {loading ? (
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
              gap: 16,
            }}
          >
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div
                key={i}
                style={{
                  height: 180,
                  borderRadius: 16,
                  background: '#f1f5f9',
                  animation: 'pulse 1.5s infinite',
                }}
              />
            ))}
          </div>
        ) : filteredDocuments.length === 0 ? (
          <div
            style={{
              background: 'rgba(255,255,255,0.7)',
              borderRadius: 20,
              border: '1px dashed #cbd5e1',
              padding: '48px 24px',
              textAlign: 'center',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: 12,
            }}
          >
            <span style={{ fontSize: 44 }}>📂</span>
            <h3 style={{ fontSize: 16, fontWeight: 700, color: '#334155', margin: 0 }}>
              No study resources found
            </h3>
            <p style={{ fontSize: 13, color: '#64748b', maxWidth: 460, margin: 0 }}>
              No documents matched your active filters. You can upload your own textbooks, module notes, or question papers to start studying with AI!
            </p>
            <button
              onClick={() => {
                setUploadSuccessDoc(null)
                setUploadError(null)
                setShowUploadModal(true)
              }}
              style={{
                marginTop: 8,
                background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                color: '#fff',
                border: 'none',
                padding: '9px 18px',
                borderRadius: 10,
                fontSize: 13,
                fontWeight: 600,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: 6,
              }}
            >
              <span>📤</span> {user?.role === 'student' ? 'Upload PDF / Study Notes' : 'Upload First Document'}
            </button>
          </div>
        ) : (
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))',
              gap: 16,
            }}
          >
            {filteredDocuments.map((doc) => {
              const scopeInfo = SCOPE_CONFIG[doc.access_scope || 'institution'] || SCOPE_CONFIG.institution
              const isOwner = !!(user?.id && String(doc.owner_id) === String(user.id))
              const canManageDoc =
                user?.role === 'super_admin' ||
                isOwner ||
                (user?.role === 'admin' && doc.college_id === user?.college_id)

              return (
                <div
                  key={doc.id}
                  style={{
                    background: '#ffffff',
                    borderRadius: 16,
                    border: '1px solid rgba(226, 232, 240, 0.9)',
                    boxShadow: '0 2px 10px rgba(0,0,0,0.03)',
                    padding: '20px',
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'space-between',
                    transition: 'all 0.2s ease',
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.boxShadow = '0 8px 24px rgba(99,102,241,0.08)'
                    e.currentTarget.style.borderColor = 'rgba(99,102,241,0.3)'
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.boxShadow = '0 2px 10px rgba(0,0,0,0.03)'
                    e.currentTarget.style.borderColor = 'rgba(226, 232, 240, 0.9)'
                  }}
                >
                  <div>
                    {/* Top Badges */}
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 8, marginBottom: 12 }}>
                      <span
                        style={{
                          fontSize: 11,
                          fontWeight: 700,
                          background: scopeInfo.bg,
                          color: scopeInfo.text,
                          border: `1px solid ${scopeInfo.border}`,
                          padding: '3px 9px',
                          borderRadius: 12,
                          display: 'flex',
                          alignItems: 'center',
                          gap: 4,
                        }}
                      >
                        <span>{scopeInfo.icon}</span>
                        {scopeInfo.label}
                      </span>

                      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        {isOwner && (
                          <span
                            style={{
                              fontSize: 10.5,
                              fontWeight: 700,
                              background: 'rgba(99, 102, 241, 0.12)',
                              color: '#4f46e5',
                              border: '1px solid rgba(99, 102, 241, 0.25)',
                              padding: '2px 8px',
                              borderRadius: 10,
                            }}
                          >
                            👤 My Upload
                          </span>
                        )}
                        {doc.owner_type && (
                          <span
                            style={{
                              fontSize: 10.5,
                              fontWeight: 600,
                              color: '#64748b',
                              background: '#f1f5f9',
                              padding: '2px 8px',
                              borderRadius: 10,
                              textTransform: 'uppercase',
                            }}
                          >
                            {doc.owner_type}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Title & Filename */}
                    <h4
                      style={{
                        fontSize: 15,
                        fontWeight: 700,
                        color: '#0f172a',
                        margin: '0 0 6px',
                        lineHeight: 1.35,
                      }}
                    >
                      {doc.title || doc.filename}
                    </h4>
                    <div
                      style={{
                        fontSize: 11.5,
                        color: '#94a3b8',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap',
                        marginBottom: 14,
                      }}
                    >
                      📄 {doc.filename}
                    </div>

                    {/* Curricular Metadata Pills */}
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 14 }}>
                      {doc.subject && (
                        <span
                          style={{
                            fontSize: 11,
                            fontWeight: 600,
                            background: 'rgba(139, 92, 246, 0.08)',
                            color: '#7c3aed',
                            padding: '2px 8px',
                            borderRadius: 8,
                          }}
                        >
                          {doc.subject}
                        </span>
                      )}
                      {doc.semester && (
                        <span
                          style={{
                            fontSize: 11,
                            fontWeight: 600,
                            background: 'rgba(245, 158, 11, 0.08)',
                            color: '#d97706',
                            padding: '2px 8px',
                            borderRadius: 8,
                          }}
                        >
                          Sem {doc.semester}
                        </span>
                      )}
                      {doc.branch && (
                        <span
                          style={{
                            fontSize: 11,
                            fontWeight: 600,
                            background: 'rgba(6, 182, 212, 0.08)',
                            color: '#0891b2',
                            padding: '2px 8px',
                            borderRadius: 8,
                          }}
                        >
                          {doc.branch}
                        </span>
                      )}
                      {doc.module !== null && doc.module !== undefined && (
                        <span
                          style={{
                            fontSize: 11,
                            fontWeight: 600,
                            background: 'rgba(236, 72, 153, 0.08)',
                            color: '#db2777',
                            padding: '2px 8px',
                            borderRadius: 8,
                          }}
                        >
                          Module {doc.module}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Footer & Actions */}
                  <div style={{ borderTop: '1px solid #f1f5f9', paddingTop: 12, marginTop: 6 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                      <span style={{ fontSize: 11, color: '#94a3b8' }}>
                        {doc.file_size ? `${Math.round(doc.file_size / 1024)} KB` : ''}
                        {doc.total_pages ? ` • ${doc.total_pages} pages` : ''}
                      </span>
                      {doc.college_name && (
                        <span style={{ fontSize: 10.5, color: '#64748b' }}>
                          🏛️ {doc.college_name}
                        </span>
                      )}
                    </div>

                    <div style={{ display: 'flex', gap: 7, alignItems: 'center' }}>
                      <button
                        onClick={() => onNav(`rag?docId=${doc.id}`)}
                        style={{
                          flex: 1,
                          background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                          color: '#fff',
                          border: 'none',
                          padding: '7px 12px',
                          borderRadius: 8,
                          fontSize: 12,
                          fontWeight: 600,
                          cursor: 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          gap: 6,
                          boxShadow: '0 2px 6px rgba(99,102,241,0.2)',
                        }}
                      >
                        <span>🤖</span> Study with AI
                      </button>

                      <button
                        onClick={() => handleDownload(doc)}
                        disabled={downloadingDocId === doc.id}
                        style={{
                          background: '#f8fafc',
                          color: '#334155',
                          border: '1px solid #e2e8f0',
                          padding: '7px 10px',
                          borderRadius: 8,
                          fontSize: 12,
                          fontWeight: 600,
                          cursor: downloadingDocId === doc.id ? 'not-allowed' : 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          gap: 4,
                        }}
                        title="Download original PDF"
                      >
                        {downloadingDocId === doc.id ? '⏳' : '⬇️'} PDF
                      </button>

                      {canManageDoc && (
                        <>
                          <button
                            onClick={() => openEditModal(doc)}
                            style={{
                              background: '#f1f5f9',
                              color: '#334155',
                              border: '1px solid #e2e8f0',
                              padding: '7px 10px',
                              borderRadius: 8,
                              fontSize: 12,
                              cursor: 'pointer',
                            }}
                            title="Edit metadata & access scope"
                          >
                            ✏️ Edit
                          </button>
                          <button
                            onClick={() => handleDeleteDoc(doc)}
                            style={{
                              background: 'rgba(239, 68, 68, 0.08)',
                              color: '#dc2626',
                              border: '1px solid rgba(239, 68, 68, 0.25)',
                              padding: '7px 10px',
                              borderRadius: 8,
                              fontSize: 12,
                              cursor: 'pointer',
                            }}
                            title="Delete resource"
                          >
                            🗑️
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        )}

        {/* Upload Modal */}
        {showUploadModal && (
          <div
            style={{
              position: 'fixed',
              inset: 0,
              background: 'rgba(15, 23, 42, 0.6)',
              backdropFilter: 'blur(6px)',
              zIndex: 9999,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: 16,
            }}
          >
            <div
              style={{
                background: '#ffffff',
                borderRadius: 20,
                maxWidth: 540,
                width: '100%',
                maxHeight: '90vh',
                overflowY: 'auto',
                padding: '28px',
                boxShadow: '0 20px 40px rgba(0,0,0,0.15)',
              }}
            >
              {uploadSuccessDoc ? (
                <div style={{ textAlign: 'center', padding: '16px 8px' }}>
                  <div style={{
                    width: 68,
                    height: 68,
                    borderRadius: '50%',
                    background: 'linear-gradient(135deg, rgba(16,185,129,0.15), rgba(6,182,212,0.15))',
                    border: '2px solid rgba(16,185,129,0.3)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: 34,
                    margin: '0 auto 16px',
                  }}>
                    🎉
                  </div>
                  <h3 style={{ fontSize: 20, fontWeight: 800, color: '#0f172a', margin: '0 0 8px' }}>
                    Document Uploaded & AI-Indexed!
                  </h3>
                  <p style={{ fontSize: 13.5, color: '#64748b', maxWidth: 440, margin: '0 auto 20px', lineHeight: 1.5 }}>
                    <strong style={{ color: '#0f172a' }}>"{uploadSuccessDoc.title}"</strong> has been processed, chunked, and embedded. You can now ask questions, generate mock tests, or study topics directly with RAG AI.
                  </p>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxWidth: 360, margin: '0 auto' }}>
                    <button
                      onClick={() => {
                        const targetId = uploadSuccessDoc.id
                        setShowUploadModal(false)
                        setUploadSuccessDoc(null)
                        onNav(`rag?docId=${targetId}`)
                      }}
                      style={{
                        background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                        color: '#fff',
                        border: 'none',
                        padding: '12px 20px',
                        borderRadius: 12,
                        fontSize: 14,
                        fontWeight: 700,
                        cursor: 'pointer',
                        boxShadow: '0 6px 20px rgba(99,102,241,0.3)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: 8,
                      }}
                    >
                      <span>🤖</span> Study Now with RAG AI &rarr;
                    </button>
                    <button
                      onClick={() => {
                        setShowUploadModal(false)
                        setUploadSuccessDoc(null)
                      }}
                      style={{
                        background: '#f8fafc',
                        color: '#475569',
                        border: '1px solid #cbd5e1',
                        padding: '10px 18px',
                        borderRadius: 12,
                        fontSize: 13,
                        fontWeight: 600,
                        cursor: 'pointer',
                      }}
                    >
                      📚 Back to Study Library
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 18 }}>
                    <div>
                      <h3 style={{ fontSize: 18, fontWeight: 700, color: '#0f172a', margin: 0 }}>
                        {user?.role === 'student' ? 'Upload PDF / Study Notes' : 'Upload & Provision Study Material'}
                      </h3>
                      <p style={{ fontSize: 12.5, color: '#64748b', margin: '3px 0 0 0' }}>
                        {user?.role === 'student'
                          ? 'Upload your notes, textbook PDFs, or question papers to study interactively with AI.'
                          : 'Upload curriculum resources scoped to your institution and students.'}
                      </p>
                    </div>
                    <button
                      onClick={() => setShowUploadModal(false)}
                      style={{ background: 'none', border: 'none', fontSize: 18, color: '#94a3b8', cursor: 'pointer' }}
                    >
                      ✕
                    </button>
                  </div>

                  {uploadError && (
                    <div style={{ background: '#fef2f2', border: '1px solid #fecaca', color: '#dc2626', padding: '10px 14px', borderRadius: 10, fontSize: 13, marginBottom: 16 }}>
                      {uploadError}
                    </div>
                  )}

                  <form onSubmit={handleUploadSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                    <div>
                      <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                        Select PDF Document *
                      </label>
                      <input
                        type="file"
                        accept=".pdf"
                        required
                        onChange={(e) => {
                          const f = e.target.files?.[0] || null
                          setUploadFile(f)
                          if (f && !uploadTitle) {
                            const cleanName = f.name.replace(/\.pdf$/i, '').replace(/[-_]/g, ' ')
                            setUploadTitle(cleanName)
                          }
                        }}
                        style={{ width: '100%', fontSize: 13, padding: '8px', border: '1.5px dashed #cbd5e1', borderRadius: 10, background: '#f8fafc' }}
                      />
                    </div>

                    <div>
                      <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                        Resource Title
                      </label>
                      <input
                        type="text"
                        placeholder="e.g. Operating Systems Module 3 Notes"
                        value={uploadTitle}
                        onChange={(e) => setUploadTitle(e.target.value)}
                        style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                      />
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                      <div>
                        <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                          Subject
                        </label>
                        <input
                          type="text"
                          placeholder="e.g. Operating Systems"
                          value={uploadSubject}
                          onChange={(e) => setUploadSubject(e.target.value)}
                          style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                        />
                      </div>
                      <div>
                        <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                          Semester
                        </label>
                        <select
                          value={uploadSemester}
                          onChange={(e) => setUploadSemester(e.target.value)}
                          style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                        >
                          <option value="">None / General</option>
                          {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
                            <option key={s} value={String(s)}>
                              Semester {s}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                      <div>
                        <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                          Branch
                        </label>
                        <select
                          value={uploadBranch}
                          onChange={(e) => setUploadBranch(e.target.value)}
                          style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                        >
                          <option value="">All Branches</option>
                          {['CSE', 'ISE', 'AIML', 'ECE', 'ME', 'CV', 'EEE'].map((b) => (
                            <option key={b} value={b}>
                              {b}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                          Module Number
                        </label>
                        <select
                          value={uploadModule}
                          onChange={(e) => setUploadModule(e.target.value)}
                          style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                        >
                          <option value="">None / Complete Syllabus</option>
                          {[1, 2, 3, 4, 5].map((m) => (
                            <option key={m} value={String(m)}>
                              Module {m}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>

                    <div>
                      <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                        Access Scope & Sharing *
                      </label>
                      <select
                        value={uploadScope}
                        onChange={(e) => setUploadScope(e.target.value)}
                        style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13, background: '#f8fafc' }}
                      >
                        {user?.role === 'student' ? (
                          <>
                            <option value="private">🔒 Private Study (Only visible to me)</option>
                            <option value="institution">🏛️ College-Wide (Share with classmates in my college)</option>
                            <option value="branch">🌿 Branch-Specific (Share with my department)</option>
                            <option value="semester">🎯 Semester-Specific (Share with my semester batch)</option>
                          </>
                        ) : (
                          <>
                            <option value="institution">🏛️ Institution-Wide (All students in college)</option>
                            <option value="branch">🌿 Branch-Specific (Restricted to selected branch)</option>
                            <option value="semester">🎯 Semester-Specific (Restricted to selected semester)</option>
                            <option value="subject">📚 Subject-Specific (Enrolled subject students)</option>
                            <option value="module">📑 Module-Specific (Subject + Module)</option>
                            <option value="public">🌐 Public Reference (Visible across institutions)</option>
                            <option value="private">🔒 Private Draft (Only me)</option>
                          </>
                        )}
                      </select>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 16 }}>
                      <button
                        type="button"
                        onClick={() => setShowUploadModal(false)}
                        style={{ padding: '9px 16px', borderRadius: 10, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, cursor: 'pointer' }}
                      >
                        Cancel
                      </button>
                      <button
                        type="submit"
                        disabled={uploading}
                        style={{
                          padding: '10px 22px',
                          borderRadius: 10,
                          border: 'none',
                          background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                          color: '#fff',
                          fontSize: 13,
                          fontWeight: 600,
                          cursor: uploading ? 'not-allowed' : 'pointer',
                          display: 'flex',
                          alignItems: 'center',
                          gap: 8,
                        }}
                      >
                        {uploading ? '⏳ AI-Indexing & Processing...' : '📤 Upload & Study with AI'}
                      </button>
                    </div>
                  </form>
                </>
              )}
            </div>
          </div>
        )}

        {/* Edit Metadata Modal */}
        {editingDoc && (
          <div
            style={{
              position: 'fixed',
              inset: 0,
              background: 'rgba(15, 23, 42, 0.6)',
              backdropFilter: 'blur(6px)',
              zIndex: 9999,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: 16,
            }}
          >
            <div
              style={{
                background: '#ffffff',
                borderRadius: 20,
                maxWidth: 540,
                width: '100%',
                maxHeight: '90vh',
                overflowY: 'auto',
                padding: '28px',
                boxShadow: '0 20px 40px rgba(0,0,0,0.15)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
                <h3 style={{ fontSize: 18, fontWeight: 700, color: '#0f172a', margin: 0 }}>
                  Edit Resource Metadata & Scope
                </h3>
                <button
                  onClick={() => setEditingDoc(null)}
                  style={{ background: 'none', border: 'none', fontSize: 18, color: '#94a3b8', cursor: 'pointer' }}
                >
                  ✕
                </button>
              </div>

              <form onSubmit={handleEditSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                    Title
                  </label>
                  <input
                    type="text"
                    value={editTitle}
                    onChange={(e) => setEditTitle(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                  />
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                      Subject
                    </label>
                    <input
                      type="text"
                      value={editSubject}
                      onChange={(e) => setEditSubject(e.target.value)}
                      style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                      Semester
                    </label>
                    <select
                      value={editSemester}
                      onChange={(e) => setEditSemester(e.target.value)}
                      style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                    >
                      <option value="">None / General</option>
                      {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
                        <option key={s} value={String(s)}>
                          Semester {s}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                      Branch
                    </label>
                    <select
                      value={editBranch}
                      onChange={(e) => setEditBranch(e.target.value)}
                      style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                    >
                      <option value="">All Branches</option>
                      {['CSE', 'ISE', 'AIML', 'ECE', 'ME', 'CV', 'EEE'].map((b) => (
                        <option key={b} value={b}>
                          {b}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                      Module Number
                    </label>
                    <select
                      value={editModule}
                      onChange={(e) => setEditModule(e.target.value)}
                      style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                    >
                      <option value="">None / Complete Syllabus</option>
                      {[1, 2, 3, 4, 5].map((m) => (
                        <option key={m} value={String(m)}>
                          Module {m}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                    Access Scope
                  </label>
                  <select
                    value={editScope}
                    onChange={(e) => setEditScope(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                  >
                    <option value="institution">🏛️ Institution-Wide</option>
                    <option value="branch">🌿 Branch-Specific</option>
                    <option value="semester">🎯 Semester-Specific</option>
                    <option value="subject">📚 Subject-Specific</option>
                    <option value="module">📑 Module-Specific</option>
                    <option value="public">🌐 Public Reference</option>
                    <option value="private">🔒 Private Only</option>
                  </select>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: 12.5, fontWeight: 600, color: '#334155', marginBottom: 6 }}>
                    Visibility
                  </label>
                  <select
                    value={editVisibility}
                    onChange={(e) => setEditVisibility(e.target.value)}
                    style={{ width: '100%', padding: '9px 12px', borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 13 }}
                  >
                    <option value="shared">Shared</option>
                    <option value="private">Private</option>
                    <option value="public">Public</option>
                  </select>
                </div>

                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 16 }}>
                  <button
                    type="button"
                    onClick={() => setEditingDoc(null)}
                    style={{ padding: '9px 16px', borderRadius: 10, border: '1px solid #cbd5e1', background: '#fff', fontSize: 13, cursor: 'pointer' }}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={savingEdit}
                    style={{
                      padding: '9px 20px',
                      borderRadius: 10,
                      border: 'none',
                      background: 'linear-gradient(135deg, #06b6d4, #6366f1)',
                      color: '#fff',
                      fontSize: 13,
                      fontWeight: 600,
                      cursor: savingEdit ? 'not-allowed' : 'pointer',
                    }}
                  >
                    {savingEdit ? 'Saving...' : 'Save Changes'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  )
}
