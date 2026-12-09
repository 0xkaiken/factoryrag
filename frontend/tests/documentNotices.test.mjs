import assert from 'node:assert/strict'
import { test } from 'node:test'
import { api } from '../src/api.ts'
import { words } from '../src/i18n.ts'
import { failureNotice, reindexNotices, renderNotice } from '../src/screens/documentNotices.ts'

test('reindex notices count successes and show each failed filename and reason in both languages', () => {
  const result = {
    documents: [{ document_id: 1, filename: 'later.md', chunk_count: 2, skipped: false }],
    failures: [
      { filename: 'scan.pdf', error: 'PDF exceeds the OCR page limit (8)', ocr_max_pages: 8 },
      { filename: 'other.pdf', error: 'Unrecognized error' },
    ],
  }
  const notices = reindexNotices(result)
  assert.deepEqual(notices.map((notice) => renderNotice(notice, words.en)), [
    { text: 'Documents processed: 1', error: false },
    { text: 'scan.pdf · Not indexed: PDF exceeds the OCR page limit (8)', error: true },
    { text: 'other.pdf · Not indexed: Unrecognized error', error: true },
  ])
  assert.deepEqual(notices.map((notice) => renderNotice(notice, words.tr)), [
    { text: 'İşlenen doküman: 1', error: false },
    { text: 'scan.pdf · İndekslenmedi: PDF, OCR sayfa sınırını aşıyor (8)', error: true },
    { text: 'other.pdf · İndekslenmedi: Unrecognized error', error: true },
  ])
})

test('upload OCR limit errors use the selected language and update without another request', async (t) => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => Response.json({
    detail: {
      code: 'pdf_ocr_page_limit',
      params: { max_pages: 1 },
      message: 'PDF exceeds the OCR page limit (1)',
    },
  }, { status: 422 }))
  let notice
  await assert.rejects(api('/documents/upload', { method: 'POST' }), (error) => {
    notice = failureNotice(error, 'over-budget-scan.pdf')
    return true
  })
  assert.deepEqual(renderNotice(notice, words.tr), {
    text: 'over-budget-scan.pdf · PDF, OCR sayfa sınırını aşıyor (1)', error: true,
  })
  assert.deepEqual(renderNotice(notice, words.en), {
    text: 'over-budget-scan.pdf · PDF exceeds the OCR page limit (1)', error: true,
  })
  assert.equal(fetch.mock.callCount(), 1)
})

test('an existing success or fallback notice uses the new language on display', () => {
  const indexed = { kind: 'indexed', filename: 'scan.pdf' }
  assert.deepEqual(renderNotice(indexed, words.en), { text: 'scan.pdf · Indexed', error: false })
  assert.deepEqual(renderNotice(indexed, words.tr), { text: 'scan.pdf · İndekslendi', error: false })
  const fallback = failureNotice()
  assert.deepEqual(renderNotice(fallback, words.en), { text: words.en.error, error: true })
  assert.deepEqual(renderNotice(fallback, words.tr), { text: words.tr.error, error: true })
})
