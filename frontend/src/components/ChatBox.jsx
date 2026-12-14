import { useState, useRef, useEffect } from 'react'
import { Plus, ArrowUp, Upload } from 'lucide-react'
import { queryRag } from '../api'
import Markdown from './Markdown'
import { ACCEPTED } from '../useUpload'

const SUGGESTIONS = [
  'Summarize my documents',
  'What is in the image?',
  'List the key points',
]

export default function ChatBox({ upload, uploading }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)
  const fileRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async (text) => {
    const query = (text ?? input).trim()
    if (!query || loading) return
    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: query }])
    setLoading(true)
    try {
      const res = await queryRag(query)
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: res.data.answer,
        sources: res.data.sources,
      }])
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: e.response?.data?.detail || 'Something went wrong.',
        sources: [],
      }])
    } finally {
      setLoading(false)
    }
  }

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  const empty = messages.length === 0

  const composer = (
    <div className="w-full max-w-3xl">
      <div className="bg-panel border border-line rounded-3xl px-5 pt-4 pb-3 focus-within:border-zinc-600 transition-colors">
        <textarea
          rows={empty ? 2 : 1}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Ask anything about your documents…"
          className="w-full bg-transparent text-[15px] text-zinc-100 placeholder-zinc-500 resize-none outline-none max-h-40"
        />
        <div className="flex items-center justify-between mt-2">
          <button
            onClick={() => fileRef.current.click()}
            title="Upload a file"
            className="w-8 h-8 rounded-full flex items-center justify-center text-zinc-400 hover:bg-zinc-700/60 hover:text-zinc-200 transition-colors"
          >
            {uploading
              ? <span className="w-4 h-4 border-2 border-zinc-400 border-t-transparent rounded-full animate-spin" />
              : <Plus size={20} strokeWidth={1.75} />}
          </button>
          <input
            ref={fileRef}
            type="file"
            multiple
            className="hidden"
            accept={ACCEPTED.join(',')}
            onChange={(e) => {
              if (e.target.files.length) upload(Array.from(e.target.files))
              e.target.value = ''
            }}
          />
          <div className="flex items-center gap-3">
            <span className="text-sm text-zinc-500">Groq · CLIP</span>
            <button
              onClick={() => send()}
              disabled={!input.trim() || loading}
              className="w-9 h-9 rounded-full flex items-center justify-center bg-zinc-200 text-zinc-900 hover:bg-white disabled:bg-zinc-700 disabled:text-zinc-500 transition-colors"
            >
              <ArrowUp size={18} strokeWidth={2} />
            </button>
          </div>
        </div>
      </div>
    </div>
  )

  if (empty) {
    return (
      <div className="h-full flex flex-col items-center justify-center px-6 pb-16 gap-8">
        <h1 className="font-display text-[clamp(1.75rem,5vw,3.5rem)] tracking-[0.12em] text-zinc-100 text-center select-none">
          PRISM
        </h1>
        {composer}
        <div className="flex flex-wrap justify-center gap-3 max-w-3xl">
          <button
            onClick={() => fileRef.current?.click()}
            className="flex items-center gap-2 border border-line rounded-full px-4 py-2 text-sm text-zinc-300 hover:bg-zinc-800/70 transition-colors"
          >
            <Upload size={16} strokeWidth={1.75} />
            Upload file
          </button>
          {SUGGESTIONS.map(s => (
            <button
              key={s}
              onClick={() => send(s)}
              className="border border-line rounded-full px-4 py-2 text-sm text-zinc-300 hover:bg-zinc-800/70 transition-colors"
            >
              {s}
            </button>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex flex-col">
      <div className="flex-1 overflow-y-auto px-6 py-8">
        <div className="max-w-3xl mx-auto flex flex-col gap-6">
          {messages.map((msg, i) => (
            <div
              key={i}
              className={`flex flex-col gap-2 ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
            >
              {msg.role === 'user' ? (
                <div className="text-[15px] leading-relaxed whitespace-pre-wrap bg-panel border border-line text-zinc-100 rounded-3xl px-5 py-3 max-w-[80%]">
                  {msg.text}
                </div>
              ) : (
                <div className="text-[15px] leading-relaxed text-zinc-200 max-w-full">
                  <Markdown>{msg.text}</Markdown>
                </div>
              )}
              {msg.sources?.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {msg.sources.map((s, j) => (
                    <span
                      key={j}
                      className="text-xs border border-line text-zinc-400 rounded-full px-2.5 py-0.5"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex gap-1.5 items-center py-2">
              <span className="w-2 h-2 bg-zinc-500 rounded-full animate-bounce [animation-delay:0ms]" />
              <span className="w-2 h-2 bg-zinc-500 rounded-full animate-bounce [animation-delay:150ms]" />
              <span className="w-2 h-2 bg-zinc-500 rounded-full animate-bounce [animation-delay:300ms]" />
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </div>

      <div className="px-6 pb-6 flex justify-center">{composer}</div>
    </div>
  )
}
