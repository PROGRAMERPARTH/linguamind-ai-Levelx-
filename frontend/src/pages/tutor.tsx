import { FormEvent, useEffect, useState } from 'react'
import { ArrowRight, FileText, Trash2, Upload } from 'lucide-react'
import { APIError, api } from '../services/api'
import { Button, Card, ErrorMessage } from '../components/ui'

type LearningDocument = {
  id: string
  filename: string
  character_count: number
  created_at: string
}

type TutorAnswer = {
  answer: string
  provider: string
  sources: { document_id?: string; filename?: string; chunk_index?: number; type?: string; name?: string }[]
}

const errorMessage = (error: unknown) => error instanceof APIError ? error.message : 'The tutor service is unavailable. Please try again.'

export function TutorPage() {
  const [documents, setDocuments] = useState<LearningDocument[]>([])
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState<TutorAnswer | null>(null)
  const [documentError, setDocumentError] = useState('')
  const [questionError, setQuestionError] = useState('')
  const [loadingDocuments, setLoadingDocuments] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [asking, setAsking] = useState(false)

  async function loadDocuments() {
    try {
      const result = await api<{ items: LearningDocument[] }>('/tutor/documents')
      setDocuments(result.items)
    } catch (error) {
      setDocumentError(errorMessage(error))
    } finally {
      setLoadingDocuments(false)
    }
  }

  useEffect(() => { void loadDocuments() }, [])

  async function uploadDocument(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const file = (new FormData(form).get('file')) as File | null
    if (!file) return
    setUploading(true)
    setDocumentError('')
    try {
      const data = new FormData()
      data.append('file', file)
      await api('/tutor/documents', { method: 'POST', body: data })
      form.reset()
      await loadDocuments()
    } catch (error) {
      setDocumentError(errorMessage(error))
    } finally {
      setUploading(false)
    }
  }

  async function deleteDocument(documentId: string) {
    setDocumentError('')
    try {
      await api(`/tutor/documents/${documentId}`, { method: 'DELETE' })
      setDocuments((current) => current.filter((document) => document.id !== documentId))
    } catch (error) {
      setDocumentError(errorMessage(error))
    }
  }

  async function askTutor(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setAsking(true)
    setQuestionError('')
    setAnswer(null)
    try {
      setAnswer(await api<TutorAnswer>('/tutor/ask', {
        method: 'POST',
        body: JSON.stringify({ question }),
      }))
    } catch (error) {
      setQuestionError(errorMessage(error))
    } finally {
      setAsking(false)
    }
  }

  return <div className="page-stack">
    <section className="page-title"><div><span className="eyebrow">YOUR DOCUMENT TUTOR</span><h2>Ask from your own learning notes.</h2><p>Upload UTF-8 text or Markdown and get answers grounded in the matching excerpts.</p></div></section>
    <Card>
      <div className="section-heading"><div><span className="eyebrow">SOURCE MATERIAL</span><h3>Your documents</h3></div><FileText className="accent" /></div>
      <p>Only text files up to 2 MiB are accepted. Documents are private to your account. If an AI provider is configured, your question and retrieved excerpts are sent to that provider; otherwise, the tutor quotes matching excerpts locally.</p>
      <form onSubmit={uploadDocument}>
        <label>Add a .txt or .md file<input name="file" type="file" accept=".txt,.md,text/plain,text/markdown" required /></label>
        <Button type="submit" disabled={uploading}>{uploading ? 'Uploading…' : 'Add document'} <Upload size={16} /></Button>
      </form>
      {documentError && <ErrorMessage message={documentError} />}
      {loadingDocuments ? <p>Loading documents…</p> : documents.length === 0 ? <p>No documents uploaded yet.</p> : <ul>
        {documents.map((document) => <li key={document.id}>
          <strong>{document.filename}</strong> <span>{document.character_count.toLocaleString()} characters</span>
          <button type="button" className="icon-button" onClick={() => void deleteDocument(document.id)} aria-label={`Delete ${document.filename}`}><Trash2 size={16} /></button>
        </li>)}
      </ul>}
    </Card>
    <Card>
      <span className="eyebrow">GROUNDED QUESTIONS</span><h3>What would you like to understand?</h3>
      <form onSubmit={askTutor}>
        <label>Your question<textarea value={question} onChange={(event) => setQuestion(event.target.value)} minLength={1} maxLength={2000} required placeholder="Ask a question about your uploaded notes…" /></label>
        <Button type="submit" disabled={asking || !question.trim()}>{asking ? 'Searching your notes…' : 'Ask the tutor'} <ArrowRight size={16} /></Button>
      </form>
      {questionError && <ErrorMessage message={questionError} />}
      {answer && <section aria-live="polite">
        <h4>Answer</h4><p>{answer.answer}</p>
        <small>Answered by: {answer.provider.replaceAll('_', ' ')}</small>
        {answer.sources.length > 0 && <><h4>Sources</h4><ul>{answer.sources.map((source, index) => <li key={`${source.document_id || source.name}-${index}`}>
          {source.filename ? `${source.filename} · excerpt ${(source.chunk_index ?? 0) + 1}` : `${source.name} · ${source.type}`}
        </li>)}</ul></>}
      </section>}
    </Card>
  </div>
}
