import { useState, useRef } from 'react'
import { uploadFile } from '../api'

export default function FileUpload({ onUploadSuccess }) {
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)
  const inputRef = useRef(null)

  const ACCEPTED = ['.pdf', '.txt', '.jpg', '.jpeg', '.png', '.webp']

  const handleFile = async (file) => {
    const ext = '.' + file.name.split('.').pop().toLowerCase()
    if (!ACCEPTED.includes(ext)) {
      setError(`Unsupported file type: ${ext}`)
      return
    }
    setError(null)
    setUploading(true)
    try {
      await uploadFile(file)
      onUploadSuccess()
    } catch (e) {
      setError(e.response?.data?.detail || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  const onDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  return (
    <div className="p-4 border-b border-zinc-800">
      <p className="text-xs text-zinc-500 uppercase tracking-widest mb-3 font-medium">Upload</p>
      <div
        onClick={() => inputRef.current.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all
          ${dragging
            ? 'border-violet-500 bg-violet-500/10'
            : 'border-zinc-700 hover:border-zinc-500 hover:bg-zinc-800/50'
          }`}
      >
        <input
          ref={inputRef}
          type="file"
          className="hidden"
          accept={ACCEPTED.join(',')}
          onChange={(e) => e.target.files[0] && handleFile(e.target.files[0])}
        />
        {uploading ? (
          <div className="flex items-center justify-center gap-2 text-violet-400">
            <div className="w-4 h-4 border-2 border-violet-400 border-t-transparent rounded-full animate-spin" />
            <span className="text-sm">Uploading...</span>
          </div>
        ) : (
          <>
            <p className="text-2xl mb-2">📂</p>
            <p className="text-sm text-zinc-400">Drop a file or click to browse</p>
            <p className="text-xs text-zinc-600 mt-1">PDF · TXT · JPG · PNG · WEBP</p>
          </>
        )}
      </div>
      {error && <p className="text-xs text-red-400 mt-2">{error}</p>}
    </div>
  )
}