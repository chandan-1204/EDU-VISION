import { useState } from 'react'
import LandingPage  from './pages/LandingPage'
import LoginPage    from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import ChatbotPage  from './pages/ChatbotPage'

type Page = 'landing' | 'login' | 'register' | 'chatbot'

export default function App() {
  const [page, setPage] = useState<Page>('landing')
  const nav = (p: string) => setPage(p as Page)

  return (
    <>
      {page === 'landing'  && <LandingPage  onNav={nav} />}
      {page === 'login'    && <LoginPage    onNav={nav} />}
      {page === 'register' && <RegisterPage onNav={nav} />}
      {page === 'chatbot'  && <ChatbotPage  onNav={nav} />}
    </>
  )
}
