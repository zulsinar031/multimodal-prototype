import { useState } from 'react'
import { FileText, Image, File, RefreshCw } from 'lucide-react'
import { summarizeDoc } from '../api'

const ICONS = { pdf: FileText, text: FileText, image: Image }

export default function SummaryView({ docs, onChange }) {
  const [busy, setBusy] = useState({})     // name -> true while generating
  const [errors, setErrors] = useState({}) // name -> message

  const entries = Object.entries(docs || {})
  const missing = entries.filter(([, info]) => !info.summary)

  const generate = async (name) => {
    setBusy(b => ({ ...b, [name]: true }))
    setErrors(e => ({ ...e, [name]: null }))
    try {
      await summarizeDoc(name)
      onChange()
    } catch (e) {
      setErrors(prev => ({ ...prev, [name]: e.response?.data?.detail || 'Summary failed' }))
    } finally {
      setBusy(b => ({ ...b, [name]: false }))
    }
  }

  const generateAll = async () => {
    for (const [name] of missing) await generate(name)
  }

  return (
    <div className="h-full overflow-y-auto px-6 py-10">
      <div className="max-w-3xl mx-auto">
        <div className="flex items-center justify-between mb-8">
          <h2 className="text-xl font-semibold text-zinc-100">Summary</h2>
          {missing.length > 0 && (
            <button
              onClick={generateAll}
              disabled={Object.values(busy).some(Boolean)}
              className="border border-line rounded-full px-4 py-2 text-sm text-zinc-300 hover:bg-zinc-800/70 disabled:opacity-50 transition-colors"
            >
              Summarize all ({missing.length})
            </button>
          )}
        </div>

        {entries.length === 0 && (
          <p className="text-sm text-zinc-500">Upload a document and its summary will appear here.</p>
        )}

        <div className="flex flex-col gap-4">
          {entries.map(([name, info]) => {
            const Icon = ICONS[info.type] ?? File
            return (
              <div key={name} className="bg-panel border border-line rounded-2xl p-5">
                <div className="flex items-center gap-3">
                  <Icon size={18} strokeWidth={1.75} className="text-zinc-400 shrink-0" />
                  <p className="text-sm font-medium text-zinc-200 truncate flex-1" title={name}>{name}</p>
                  <button
                    onClick={() => generate(name)}
                    disabled={busy[name]}
                    className="flex items-center gap-2 text-xs text-zinc-400 hover:text-zinc-100 disabled:opacity-60 transition-colors"
                  >
                    <RefreshCw size={14} strokeWidth={1.75} className={busy[name] ? 'animate-spin' : ''} />
                    {busy[name] ? 'Summarizing…' : info.summary ? 'Regenerate' : 'Generate'}
                  </button>
                </div>

                {info.summary && (
                  <p className="mt-4 text-[15px] leading-relaxed text-zinc-300 whitespace-pre-wrap">
                    {info.summary}
                  </p>
                )}
                {!info.summary && !busy[name] && !errors[name] && (
                  <p className="mt-3 text-sm text-zinc-600">No summary yet.</p>
                )}
                {errors[name] && <p className="mt-3 text-sm text-red-400">{errors[name]}</p>}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
