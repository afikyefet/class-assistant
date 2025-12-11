import { BrowserRouter, Route, Routes } from 'react-router-dom'
import './App.css'
import SessionListPage from './pages/SessionListPage'
import SessionPage from './pages/SessionPage'

function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/" element={<SessionListPage />} />
                <Route path="/session/:id" element={<SessionPage />} />
            </Routes>
        </BrowserRouter>
    )
}

export default App

