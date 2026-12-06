import assert from 'node:assert/strict'
import { test } from 'node:test'
import { ApiError, api, post, splitCitations, validUpload } from '../src/api.ts'

test('posts the typed query body and filters to the documented API prefix', async (t) => {
  t.mock.method(globalThis, 'fetch', async (path, options) => {
    assert.equal(path, '/api/query')
    assert.equal(options.method, 'POST')
    assert.equal(options.headers['Content-Type'], 'application/json')
    assert.deepEqual(JSON.parse(options.body), {
      query: 'EPX-420?',
      mode: 'hybrid',
      filters: { language: null, doc_type: 'tds' },
      top_k: 5,
    })
    return Response.json({ answer: 'The source says so. [1]' })
  })
  assert.deepEqual(await post('/query', {
    query: 'EPX-420?', mode: 'hybrid', filters: { language: null, doc_type: 'tds' }, top_k: 5,
  }), { answer: 'The source says so. [1]' })
})

test('leaves upload multipart headers to the browser and accepts empty delete responses', async (t) => {
  const body = new FormData()
  body.append('file', new Blob(['# Technical data']), 'sheet.md')
  t.mock.method(globalThis, 'fetch', async (path, options) => {
    if (options.method === 'DELETE') {
      assert.equal(path, '/api/documents/2')
      return new Response(null, { status: 204 })
    }
    assert.equal(path, '/api/documents/upload')
    assert.equal(options.headers, undefined)
    assert.equal(options.body.get('file').name, 'sheet.md')
    return Response.json({ document_id: 2 }, { status: 201 })
  })
  assert.equal((await api('/documents/upload', { method: 'POST', body })).document_id, 2)
  assert.equal(await api('/documents/2', { method: 'DELETE' }), undefined)
})

test('exposes API errors and leaves non-JSON proxy errors for localized fallbacks', async (t) => {
  t.mock.method(globalThis, 'fetch', async (path) => path.endsWith('upload')
    ? Response.json({ detail: 'Upload a PDF, DOCX, or Markdown document' }, { status: 415 })
    : new Response('<html>Bad Gateway</html>', { status: 502 }))
  await assert.rejects(api('/documents/upload'), (error) =>
    error instanceof ApiError && error.status === 415 && error.message.startsWith('Upload'))
  await assert.rejects(api('/health'), (error) =>
    error instanceof ApiError && error.status === 502 && error.message === '')
})

test('recognizes allowed file extensions and splits valid numbered citation markers', () => {
  for (const filename of ['TDS.PDF', 'procedure.docx', 'instructions.md']) assert.ok(validUpload(filename))
  assert.ok(!validUpload('document.pdf.exe'))
  assert.deepEqual(splitCitations('Temp [1] to peak [2]. [source]'), ['Temp ', '[1]', ' to peak ', '[2]', '. [source]'])
})
