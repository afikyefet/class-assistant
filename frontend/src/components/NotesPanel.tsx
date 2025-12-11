import ReactMarkdown from 'react-markdown'
import { TranscriptChunk } from '../api/client'
import './NotesPanel.css'

interface NotesPanelProps {
  chunks: TranscriptChunk[]
}

function NotesPanel({ chunks }: NotesPanelProps) {
  return (
    <div className="panel notes-panel">
      <h2>הערות והסברים</h2>
      <div className="panel-content">
        {chunks.length === 0 ? (
          <div className="empty-state">
            <p>אין הערות עדיין. ההערות יופיעו כאן לאחר שההקלטה תתחיל.</p>
          </div>
        ) : (
          chunks.map((chunk) => (
            <div key={chunk.index} className="chunk notes-chunk">
              <div className="chunk-header">
                <span className="chunk-index">#{chunk.index}</span>
              </div>
              <div className="chunk-content rtl">
                {chunk.notes ? (
                  <ReactMarkdown
                    components={{
                      // Ensure code blocks are LTR
                      code: ({ node, inline, ...props }) => (
                        <code
                          {...props}
                          dir="ltr"
                          style={{
                            direction: 'ltr',
                            textAlign: 'left',
                            display: inline ? 'inline' : 'block',
                          }}
                        />
                      ),
                      pre: ({ node, ...props }) => (
                        <pre {...props} dir="ltr" style={{ direction: 'ltr', textAlign: 'left' }} />
                      ),
                    }}
                  >
                    {chunk.notes}
                  </ReactMarkdown>
                ) : (
                  <em>אין הערות עבור קטע זה</em>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

export default NotesPanel

