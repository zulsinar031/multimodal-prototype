import axios from 'axios'

export const uploadFile = (file) => {
  const form = new FormData()
  form.append('file', file)
  return axios.post('/ingest', form)
}

export const queryRag = (query, top_k = 3) =>
  axios.post('/query', { query, top_k })

export const listDocs = () =>
  axios.get('/documents')

export const clearDocs = () =>
  axios.delete('/documents')