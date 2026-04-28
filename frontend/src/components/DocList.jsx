import { clearDocs } from '../api'

export default function DocList({ docs, onClear }) {
  const icons = { pdf: '📄', text: '📝', image: '🖼️' }

  const handleClear = async () => {
    if (!confirm('Clear all documents?')) return
    await clearDocs()
    onClear()
  }

  const entries = Object.entries(docs || {})

  return (
    <div className="p-4 flex-1 overflow-y-auto">
      <div className="flex items-center justify-between mb-3">
        <p className="text-xs text-zinc-500 uppercase tracking-widest font-medium">
          Documents
        </p>
        {entries.length > 0 && (
          <button
            onClick={handleClear}
            className="text-xs text-red-400 hover:text-red-300 transition-colors"
          >
            Clear all
          </button>
        )}
      </div>

      {entries.length === 0 ? (
        <p className="text-xs text-zinc-600 text-center mt-8">No documents yet</p>
      ) : (
        <div className="flex flex-col gap-2">
          {entries.map(([name, info]) => (
            <div
              key={name}
              className="flex items-center gap-3 bg-zinc-800/50 rounded-lg px-3 py-2 border border-zinc-700/50"
            >
              <span className="text-base">{icons[info.type] ?? '📁'}</span>
              <div className="flex-1 min-w-0">
                <p className="text-xs text-zinc-200 truncate">{name}</p>
                <p className="text-xs text-zinc-600">{info.chunks} chunks</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}