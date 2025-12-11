import { TranscriptChunk } from '../api/client'
import './TranscriptPanel.css'

interface TranscriptPanelProps {
  chunks: TranscriptChunk[]
}

function TranscriptPanel({ chunks }: TranscriptPanelProps) {
  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp)
    return date.toLocaleTimeString('he-IL', {
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  return (
    <div className="panel transcript-panel">
      <h2>תמלול</h2>
      <div className="panel-content">
        {chunks.length === 0 ? (
          <div className="empty-state">
            <p>אין תמלול עדיין. התחל הקלטה כדי לראות תמלול חי.</p>
          </div>
        ) : (
          chunks.map((chunk) => (
            <div key={chunk.index} className="chunk transcript-chunk">
              <div className="chunk-header">
                <span className="chunk-index">#{chunk.index}</span>
                <span className="chunk-time" dir="ltr">
                  {formatTime(chunk.timestampStart)}
                </span>
              </div>
              <div className="chunk-content rtl">
                {chunk.transcript || <em>אין תמלול עבור קטע זה</em>}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

export default TranscriptPanel

