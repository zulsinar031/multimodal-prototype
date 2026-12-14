import { useState } from 'react'
import { uploadFile } from './api'

export const ACCEPTED = ['.pdf', '.txt', '.jpg', '.jpeg', '.png', '.webp']

// Shared upload logic for the sidebar and the composer "+" button.
export default function useUpload(onSuccess) {
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)

  // takes an array of files and uploads them one after another
  const upload = async (files) => {
    setError(null)
    setUploading(true)
    const failures = []
    for (const file of files) {
      const ext = '.' + file.name.split('.').pop().toLowerCase()
      if (!ACCEPTED.includes(ext)) {
        failures.push(`${file.name}: unsupported type ${ext}`)
        continue
      }
      try {
        await uploadFile(file)
        onSuccess?.()
      } catch (e) {
        failures.push(`${file.name}: ${e.response?.data?.detail || 'upload failed'}`)
      }
    }
    if (failures.length) setError(failures.join('\n'))
    setUploading(false)
  }

  return { upload, uploading, error }
}
