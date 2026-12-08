import assert from 'node:assert/strict'
import { test } from 'node:test'
import { words } from '../src/i18n.ts'
import { reindexNotices } from '../src/screens/reindexNotices.ts'

test('reindex notices count successes and show each failed filename and reason in both languages', () => {
  const result = {
    documents: [{ document_id: 1, filename: 'later.md', chunk_count: 2, skipped: false }],
    failures: [
      { filename: 'scan.pdf', error: 'PDF exceeds the OCR page limit (8)', ocr_max_pages: 8 },
      { filename: 'other.pdf', error: 'Unrecognized error' },
    ],
  }
  assert.deepEqual(reindexNotices(result, words.en), [
    { text: 'Documents processed: 1', error: false },
    { text: 'scan.pdf · Not indexed: PDF exceeds the OCR page limit (8)', error: true },
    { text: 'other.pdf · Not indexed: Unrecognized error', error: true },
  ])
  assert.deepEqual(reindexNotices(result, words.tr), [
    { text: 'İşlenen doküman: 1', error: false },
    { text: 'scan.pdf · İndekslenmedi: PDF, OCR sayfa sınırını aşıyor (8)', error: true },
    { text: 'other.pdf · İndekslenmedi: Unrecognized error', error: true },
  ])
})
