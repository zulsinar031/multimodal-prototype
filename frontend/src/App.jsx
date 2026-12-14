import { useState, useEffect } from 'react'
import { PanelLeft, SquarePen, ScrollText } from 'lucide-react'
import { listDocs } from './api'
import useUpload from './useUpload'
import FileUpload from './components/FileUpload'
import DocList from './components/DocList'
import ChatBox from './components/ChatBox'
import SummaryView from './components/SummaryView'

export default function App() {
  const [docs, setDocs] = useState({})
  const [connected, setConnected] = useState(false)
  const [chatKey, setChatKey] = useState(0)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [view, setView] = useState('chat') // 'chat' | 'summary'

  const fetchDocs = async () => {
    try {
      const res = await listDocs()
      setDocs(res.data.documents)
      setConnected(true)
    } catch {
      setDocs({})
      setConnected(false)
    }
  }

  useEffect(() => {
    listDocs()
      .then(res => { setDocs(res.data.documents); setConnected(true) })
      .catch(() => { setDocs({}); setConnected(false) })
  }, [])

  const { upload, uploading, error } = useUpload(fetchDocs)

  return (
    <div className="h-screen w-screen bg-surface text-zinc-100 flex overflow-hidden">

      {/* sidebar */}
      {sidebarOpen && (
        <aside className="w-72 shrink-0 bg-sidebar border-r border-line flex flex-col">
          <div className="flex items-center justify-between px-5 pt-5 pb-3">
            <span className="font-display text-sm tracking-[0.2em] text-zinc-200">PRSM</span>
            <button
              onClick={() => setSidebarOpen(false)}
              title="Collapse sidebar"
              className="text-zinc-500 hover:text-zinc-200 transition-colors"
            >
              <PanelLeft size={20} strokeWidth={1.75} />
            </button>
          </div>

          <div className="px-3 pb-3">
            <button
              onClick={() => { setChatKey(k => k + 1); setView('chat') }}
              className="w-full flex items-center gap-3 border border-line bg-panel hover:bg-zinc-800 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors"
            >
              <SquarePen size={18} strokeWidth={1.75} />
              New chat
            </button>
          </div>

          <FileUpload upload={upload} uploading={uploading} error={error} />

          <div className="px-3">
            <button
              onClick={() => setView(v => (v === 'summary' ? 'chat' : 'summary'))}
              className={`w-full flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors
                ${view === 'summary' ? 'bg-zinc-800 text-zinc-100' : 'text-zinc-300 hover:bg-zinc-800/70'}`}
            >
              <ScrollText size={18} strokeWidth={1.75} />
              Summary
              <span className="ml-auto text-[10px] text-zinc-600">
                {Object.values(docs).filter(d => d.summary).length}/{Object.keys(docs).length}
              </span>
            </button>
          </div>

          <DocList docs={docs} onChange={fetchDocs} />

          <div className="px-5 py-4 border-t border-line flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${connected ? 'bg-green-500' : 'bg-red-500'}`} />
            <span className="text-xs text-zinc-500">
              {connected ? 'Backend connected' : 'Backend offline'}
            </span>
          </div>
        </aside>
      )}

      {/* main */}
      <main className="flex-1 min-w-0 relative">
        {!sidebarOpen && (
          <button
            onClick={() => setSidebarOpen(true)}
            title="Open sidebar"
            className="absolute top-5 left-5 z-10 text-zinc-500 hover:text-zinc-200 transition-colors"
          >
            <PanelLeft size={20} strokeWidth={1.75} />
          </button>
        )}
        {/* ChatBox stays mounted (just hidden) so switching tabs doesn't lose the conversation */}
        <div className={view === 'chat' ? 'h-full' : 'hidden'}>
          <ChatBox key={chatKey} upload={upload} uploading={uploading} />
        </div>
        {view === 'summary' && <SummaryView docs={docs} onChange={fetchDocs} />}
      </main>
    </div>
  )
}
