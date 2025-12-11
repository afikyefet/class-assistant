import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { apiClient, Session, Device, TranscriptChunk } from '../api/client'
import TranscriptPanel from '../components/TranscriptPanel'
import NotesPanel from '../components/NotesPanel'
import './SessionPage.css'

function SessionPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [session, setSession] = useState<Session | null>(null)
  const [devices, setDevices] = useState<Device[]>([])
  const [selectedDeviceId, setSelectedDeviceId] = useState<string | number | undefined>()
  const [devicesLoading, setDevicesLoading] = useState(true)
  const [loading, setLoading] = useState(true)
  const [recording, setRecording] = useState(false)

  useEffect(() => {
    if (id) {
      loadSession()
      loadDevices()
      startPolling()
    }
    return () => {
      if (pollingInterval) {
        clearInterval(pollingInterval)
      }
    }
  }, [id])

  let pollingInterval: NodeJS.Timeout | null = null

  const startPolling = () => {
    if (pollingInterval) {
      clearInterval(pollingInterval)
    }
    pollingInterval = setInterval(() => {
      if (id && recording) {
        loadSession()
      }
    }, 5000) // Poll every 5 seconds when recording
  }

  const loadSession = async () => {
    if (!id) return
    try {
      const data = await apiClient.getSession(id)
      setSession(data)
      setRecording(data.status === 'recording')
      if (data.status === 'recording') {
        startPolling()
      }
    } catch (error) {
      console.error('Error loading session:', error)
      alert('שגיאה בטעינת השיעור')
    } finally {
      setLoading(false)
    }
  }

  const loadDevices = async () => {
    try {
      setDevicesLoading(true)
      const data = await apiClient.getDevices()
      setDevices(data)
      // Pre-select WASAPI loopback if available
      const loopback = data.find((d) => d.type === 'loopback')
      if (loopback) {
        setSelectedDeviceId(loopback.id)
      } else if (data.length > 0) {
        // Otherwise select first device
        setSelectedDeviceId(data[0].id)
      }
    } catch (error) {
      console.error('Error loading devices:', error)
      alert('שגיאה בטעינת מכשירי האודיו. ודא שהשרת רץ ושה-Python יכול לגשת למכשירי האודיו.')
    } finally {
      setDevicesLoading(false)
    }
  }

  const handleStartRecording = async () => {
    if (!id) return
    try {
      await apiClient.startSession(id, selectedDeviceId)
      setRecording(true)
      startPolling()
      loadSession()
    } catch (error) {
      console.error('Error starting recording:', error)
      alert('שגיאה בהתחלת ההקלטה')
    }
  }

  const handleStopRecording = async () => {
    if (!id) return
    try {
      await apiClient.stopSession(id)
      setRecording(false)
      if (pollingInterval) {
        clearInterval(pollingInterval)
      }
      loadSession()
    } catch (error) {
      console.error('Error stopping recording:', error)
      alert('שגיאה בעצירת ההקלטה')
    }
  }

  if (loading) {
    return (
      <div className="container">
        <div className="text-center">טוען...</div>
      </div>
    )
  }

  if (!session) {
    return (
      <div className="container">
        <div className="text-center">שיעור לא נמצא</div>
      </div>
    )
  }

  return (
    <div className="container session-page">
      <div className="session-header">
        <button className="btn-secondary" onClick={() => navigate('/')}>
          ← חזרה לרשימה
        </button>
        <h1>{session.title}</h1>
        <div className="session-controls">
          <select
            value={selectedDeviceId?.toString() || ''}
            onChange={(e) => {
              const value = e.target.value
              if (value === 'wasapi_loopback') {
                setSelectedDeviceId(value)
              } else if (value) {
                const numValue = parseInt(value)
                if (!isNaN(numValue)) {
                  setSelectedDeviceId(numValue)
                } else {
                  setSelectedDeviceId(value)
                }
              } else {
                setSelectedDeviceId(undefined)
              }
            }}
            disabled={recording || devicesLoading}
            className="device-select"
          >
            <option value="">
              {devicesLoading ? 'טוען מכשירים...' : 'בחר מכשיר אודיו'}
            </option>
            {devices.length === 0 && !devicesLoading ? (
              <option value="" disabled>אין מכשירים זמינים</option>
            ) : (
              devices.map((device) => (
                <option key={device.id.toString()} value={device.id.toString()}>
                  {device.name}
                </option>
              ))
            )}
          </select>
          {!recording ? (
            <button
              className="btn-primary"
              onClick={handleStartRecording}
              disabled={!selectedDeviceId}
            >
              התחל הקלטה
            </button>
          ) : (
            <button className="btn-danger" onClick={handleStopRecording}>
              עצור הקלטה
            </button>
          )}
        </div>
      </div>

      <div className="session-panels">
        <TranscriptPanel chunks={session.chunks} />
        <NotesPanel chunks={session.chunks} />
      </div>
    </div>
  )
}

export default SessionPage

