import { FileText, Image, File, Trash2 } from 'lucide-react'
import { clearDocs, deleteDoc } from '../api'

const ICONS = { pdf: FileText, text: FileText, image: Image }

export default function DocList({ docs, onChange }) {
  const handleClear = async () => {
    if (!confirm('Clear all documents and their summaries?')) return
    await clearDocs()
    onChange()
  }

  const handleDelete = async (name) => {
    if (!confirm(`Delete "${name}" and its summary?`)) return
    try {
      await deleteDoc(name)
    } finally {
      onChange()
    }
  }

  const entries = Object.entries(docs || {})

  return (
    <div className="flex-1 overflow-y-auto px-3 pt-6">
      <div className="flex items-center justify-between px-3 mb-2">
        <p className="text-xs text-zinc-500 font-medium">Documents</p>
        {entries.length > 0 && (
          <button
            onClick={handleClear}
            className="text-xs text-zinc-500 hover:text-red-400 transition-colors"
          >
            Clear all
          </button>
        )}
      </div>

      {entries.length === 0 ? (
        <p className="text-xs text-zinc-600 px-3">No documents yet</p>
      ) : (
        <div className="flex flex-col gap-0.5">
          {entries.map(([name, info]) => {
            const Icon = ICONS[info.type] ?? File
            return (
              <div
                key={name}
                className="group flex items-center gap-3 rounded-xl px-3 py-2 hover:bg-zinc-800/70 transition-colors"
              >
                <Icon size={18} strokeWidth={1.75} className="text-zinc-400 shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-zinc-300 truncate" title={name}>{name}</p>
                  <p className="text-[11px] text-zinc-600">{info.chunks} chunks</p>
                </div>
                <button
                  onClick={() => handleDelete(name)}
                  title="Delete document"
                  className="shrink-0 text-zinc-600 opacity-0 group-hover:opacity-100 focus:opacity-100 hover:text-red-400 transition"
                >
                  <Trash2 size={16} strokeWidth={1.75} />
                </button>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
