import { useState, useRef } from 'react'
import { Upload } from 'lucide-react'
import { ACCEPTED } from '../useUpload'

// Sidebar row: click or drop a file to add it to the index.
export default function FileUpload({ upload, uploading, error }) {
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef(null)

  const onDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    if (e.dataTransfer.files.length) upload(Array.from(e.dataTransfer.files))
  }

  return (
    <div className="px-3">
      <button
        onClick={() => inputRef.current.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`w-full flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors border
          ${dragging
            ? 'border-zinc-500 bg-zinc-800 text-zinc-100'
            : 'border-transparent text-zinc-300 hover:bg-zinc-800/70'
          }`}
      >
        {uploading ? (
          <span className="w-4 h-4 border-2 border-zinc-400 border-t-transparent rounded-full animate-spin" />
        ) : (
          <Upload size={18} strokeWidth={1.75} />
        )}
        <span>{uploading ? 'Uploading…' : dragging ? 'Drop to upload' : 'Upload file'}</span>
        <span className="ml-auto text-[10px] text-zinc-600">PDF · TXT · IMG</span>
      </button>
      <input
        ref={inputRef}
        type="file"
        multiple
        className="hidden"
        accept={ACCEPTED.join(',')}
        onChange={(e) => {
          if (e.target.files.length) upload(Array.from(e.target.files))
          e.target.value = ''
        }}
      />
      {error && <p className="text-xs text-red-400 mt-2 px-3 whitespace-pre-line">{error}</p>}
    </div>
  )
}
