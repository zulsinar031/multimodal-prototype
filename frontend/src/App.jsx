import { useState, useEffect } from 'react'
import { listDocs } from './api'
import FileUpload from './components/FileUpload'
import DocList from './components/DocList'
import ChatBox from './components/ChatBox'

export default function App() {
  const [docs, setDocs] = useState({})

  const fetchDocs = async () => {
    try {
      const res = await listDocs()
      setDocs(res.data.documents)
    } catch {
      setDocs({})
    }
  }

  useEffect(() => {
    fetchDocs()
  }, [])

  return (
    <div className="h-screen w-screen bg-zinc-950 text-zinc-100 flex flex-col">

      {/* header */}
      <header className="flex items-center justify-between px-6 py-4 border-b border-zinc-800 shrink-0">
        <div className="flex items-center gap-3">
          <span className="text-xl">🧠</span>
          <h1 className="font-semibold text-base tracking-tight">Multimodal RAG</h1>
          <span className="text-xs bg-violet-500/20 text-violet-300 border border-violet-500/30 rounded-full px-2 py-0.5">
            Groq + CLIP
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
          <span className="text-xs text-zinc-500">Backend connected</span>
        </div>
      </header>

      {/* main */}
      <div className="flex flex-1 overflow-hidden">

        {/* sidebar */}
        <aside className="w-72 shrink-0 border-r border-zinc-800 flex flex-col overflow-hidden">
          <FileUpload onUploadSuccess={fetchDocs} />
          <DocList docs={docs} onClear={fetchDocs} />
        </aside>

        {/* chat */}
        <main className="flex-1 overflow-hidden">
          <ChatBox />
        </main>

      </div>
    </div>
  )
}