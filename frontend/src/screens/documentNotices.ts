import type { ApiError } from '../api'
import type { Labels } from '../i18n'
import type { ReindexResult } from '../types'

export type Notice =
  | { kind: 'indexed' | 'skipped' | 'unsupported' | 'removed'; filename: string }
  | { kind: 'reindexed'; count: number }
  | { kind: 'failed' | 'reindexFailed'; filename?: string; message?: string; ocrMaxPages?: number }

export function failureNotice(failure?: ApiError, filename?: string): Notice {
  const detail = failure?.detail
  if (detail && typeof detail === 'object' && 'code' in detail && detail.code === 'pdf_ocr_page_limit'
    && 'params' in detail && detail.params && typeof detail.params === 'object'
    && 'max_pages' in detail.params && typeof detail.params.max_pages === 'number') {
    return { kind: 'failed', filename, ocrMaxPages: detail.params.max_pages }
  }
  return { kind: 'failed', filename, message: failure?.message }
}

export function reindexNotices(result: ReindexResult): Notice[] {
  return [
    { kind: 'reindexed', count: result.documents.length },
    ...(result.failures ?? []).map((failure): Notice => ({
      kind: 'reindexFailed', filename: failure.filename, message: failure.error, ocrMaxPages: failure.ocr_max_pages,
    })),
  ]
}

export function renderNotice(notice: Notice, copy: Labels): { text: string; error: boolean } {
  switch (notice.kind) {
    case 'reindexed':
      return { text: copy.reindexed + ': ' + notice.count, error: false }
    case 'removed':
      return { text: copy.removed + ': ' + notice.filename, error: false }
    case 'indexed':
    case 'skipped':
    case 'unsupported':
      return { text: notice.filename + ' · ' + copy[notice.kind], error: notice.kind === 'unsupported' }
    case 'failed':
    case 'reindexFailed': {
      const reason = notice.ocrMaxPages === undefined ? notice.message || copy.error : copy.ocrPageLimit(notice.ocrMaxPages)
      const prefix = notice.filename ? notice.filename + ' · ' : ''
      return { text: prefix + (notice.kind === 'reindexFailed' ? copy.reindexFailed + ': ' : '') + reason, error: true }
    }
  }
}
