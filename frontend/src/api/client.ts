import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

export interface Device {
  id: string | number
  name: string
  type: 'input' | 'loopback'
  wasapi?: boolean
}

export interface SessionCreate {
  title: string
  language?: string
  device_id?: number
}

export interface SessionSummary {
  id: string
  title: string
  createdAt: string
  status: string
  chunk_count: number
}

export interface TranscriptChunk {
  index: number
  timestampStart: string
  timestampEnd: string
  transcript: string
  notes: string
}

export interface Session {
  id: string
  title: string
  createdAt: string
  status: string
  language: string
  chunks: TranscriptChunk[]
}

export const apiClient = {
  async getDevices(): Promise<Device[]> {
    const response = await api.get<Device[]>('/devices')
    return response.data
  },

  async createSession(data: SessionCreate): Promise<SessionSummary> {
    const response = await api.post<SessionSummary>('/session', data)
    return response.data
  },

  async listSessions(): Promise<SessionSummary[]> {
    const response = await api.get<SessionSummary[]>('/session')
    return response.data
  },

  async getSession(id: string): Promise<Session> {
    const response = await api.get<Session>(`/session/${id}`)
    return response.data
  },

  async startSession(id: string, deviceId?: string | number): Promise<void> {
    await api.post(`/session/${id}/start`, null, {
      params: deviceId !== undefined ? { device_id: deviceId } : {},
    })
  },

  async stopSession(id: string): Promise<void> {
    await api.post(`/session/${id}/stop`)
  },

  async getSessionStatus(id: string): Promise<{ id: string; status: string; chunk_count: number }> {
    const response = await api.get(`/session/${id}/status`)
    return response.data
  },

  async getSessionChunks(id: string): Promise<TranscriptChunk[]> {
    const response = await api.get<TranscriptChunk[]>(`/session/${id}/chunks`)
    return response.data
  },

  async deleteSession(id: string): Promise<void> {
    await api.delete(`/session/${id}`)
  },
}

