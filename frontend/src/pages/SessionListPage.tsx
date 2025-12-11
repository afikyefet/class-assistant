import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { apiClient, SessionSummary } from '../api/client'
import './SessionListPage.css'

function SessionListPage() {
  const navigate = useNavigate()
  const [sessions, setSessions] = useState<SessionSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [showNewSessionForm, setShowNewSessionForm] = useState(false)
  const [newSessionTitle, setNewSessionTitle] = useState('')

  useEffect(() => {
    loadSessions()
  }, [])

  const loadSessions = async () => {
    try {
      const data = await apiClient.listSessions()
      setSessions(data)
    } catch (error) {
      console.error('Error loading sessions:', error)
      alert('שגיאה בטעינת השיעורים')
    } finally {
      setLoading(false)
    }
  }

  const handleCreateSession = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newSessionTitle.trim()) {
      alert('אנא הזן שם לשיעור')
      return
    }

    try {
      const session = await apiClient.createSession({
        title: newSessionTitle.trim(),
        language: 'he',
      })
      setShowNewSessionForm(false)
      setNewSessionTitle('')
      navigate(`/session/${session.id}`)
    } catch (error) {
      console.error('Error creating session:', error)
      alert('שגיאה ביצירת שיעור חדש')
    }
  }

  const handleDeleteSession = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation()
    if (!confirm('האם אתה בטוח שברצונך למחוק את השיעור הזה?')) {
      return
    }

    try {
      await apiClient.deleteSession(id)
      await loadSessions()
    } catch (error) {
      console.error('Error deleting session:', error)
      alert('שגיאה במחיקת השיעור')
    }
  }

  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    return date.toLocaleString('he-IL', {
      year: 'numeric',
      month: 'numeric',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  if (loading) {
    return (
      <div className="container">
        <div className="text-center">טוען...</div>
      </div>
    )
  }

  return (
    <div className="container">
      <div className="page-header">
        <h1>Class Assistant</h1>
        <button
          className="btn-primary"
          onClick={() => setShowNewSessionForm(!showNewSessionForm)}
        >
          {showNewSessionForm ? 'ביטול' : 'שיעור חדש'}
        </button>
      </div>

      {showNewSessionForm && (
        <div className="card new-session-form">
          <form onSubmit={handleCreateSession}>
            <label>
              שם השיעור:
              <input
                type="text"
                value={newSessionTitle}
                onChange={(e) => setNewSessionTitle(e.target.value)}
                placeholder="לדוגמה: מתמטיקה דיסקרטית - 10/03/2025"
                autoFocus
              />
            </label>
            <div className="form-actions">
              <button type="submit" className="btn-primary">
                יצירת שיעור
              </button>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => {
                  setShowNewSessionForm(false)
                  setNewSessionTitle('')
                }}
              >
                ביטול
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="sessions-list">
        {sessions.length === 0 ? (
          <div className="card text-center">
            <p>אין שיעורים עדיין. צור שיעור חדש כדי להתחיל!</p>
          </div>
        ) : (
          sessions.map((session) => (
            <div
              key={session.id}
              className="card session-card"
              onClick={() => navigate(`/session/${session.id}`)}
            >
              <div className="session-card-content">
                <div>
                  <h2>{session.title}</h2>
                  <p className="session-meta">
                    {formatDate(session.createdAt)} • {session.chunk_count} קטעים
                  </p>
                  <span className={`status-badge status-${session.status}`}>
                    {session.status === 'recording' ? 'מקליט' : 'הופסק'}
                  </span>
                </div>
                <button
                  className="btn-danger"
                  onClick={(e) => handleDeleteSession(session.id, e)}
                >
                  מחק
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

export default SessionListPage

