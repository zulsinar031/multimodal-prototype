import { useState, useRef, useEffect } from 'react'
import { queryRag } from '../api'

export default function ChatBox() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async () => {
    if (!input.trim() || loading) return
    const query = input.trim()
    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: query }])
    setLoading(true)
    try {
      const res = await queryRag(query)
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: res.data.answer,
        sources: res.data.sources
      }])
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: e.response?.data?.detail || 'Something went wrong.',
        sources: []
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

  return (
    <div className="flex flex-col h-full">

      {/* messages */}
      <div className="flex-1 overflow-y-auto px-6 py-6 flex flex-col gap-4">
        {messages.length === 0 && (
          <div className="flex-1 flex flex-col items-center justify-center text-center">
            <p className="text-4xl mb-4">🔍</p>
            <p className="text-zinc-400 text-sm">Upload documents on the left, then ask anything.</p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex flex-col gap-1 max-w-[80%] ${msg.role === 'user' ? 'self-end items-end' : 'self-start items-start'}`}>
            <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap
              ${msg.role === 'user'
                ? 'bg-violet-600 text-white rounded-br-sm'
                : 'bg-zinc-800 text-zinc-100 border border-zinc-700 rounded-bl-sm'
              }`}>
              {msg.text}
            </div>

            {/* sources */}
            {msg.sources?.length > 0 && (
              <div className="flex flex-wrap gap-1 px-1">
                {msg.sources.map((s, j) => (
                  <span
                    key={j}
                    className="text-xs bg-zinc-800 border border-zinc-700 text-zinc-400 rounded-full px-2 py-0.5"
                  >
                    {s}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}

        {/* typing indicator */}
        {loading && (
          <div className="self-start bg-zinc-800 border border-zinc-700 rounded-2xl rounded-bl-sm px-4 py-3 flex gap-1.5 items-center">
            <span className="w-2 h-2 bg-zinc-500 rounded-full animate-bounce [animation-delay:0ms]" />
            <span className="w-2 h-2 bg-zinc-500 rounded-full animate-bounce [animation-delay:150ms]" />
            <span className="w-2 h-2 bg-zinc-500 rounded-full animate-bounce [animation-delay:300ms]" />
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* input */}
      <div className="px-6 py-4 border-t border-zinc-800">
        <div className="flex gap-3 items-end bg-zinc-800 border border-zinc-700 rounded-2xl px-4 py-3 focus-within:border-violet-500 transition-colors">
          <textarea
            rows={1}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Ask something about your documents..."
            className="flex-1 bg-transparent text-sm text-zinc-100 placeholder-zinc-600 resize-none outline-none max-h-32"
          />
          <button
            onClick={send}
            disabled={!input.trim() || loading}
            className="text-violet-400 hover:text-violet-300 disabled:text-zinc-700 transition-colors text-lg leading-none pb-0.5"
          >
            ↑
          </button>
        </div>
        <p className="text-xs text-zinc-700 mt-2 text-center">Enter to send · Shift+Enter for new line</p>
      </div>

    </div>
  )
}