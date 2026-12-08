import type { Labels } from '../i18n'
import type { ReindexResult } from '../types'

export function reindexNotices(result: ReindexResult, copy: Labels) {
  return [
    { text: copy.reindexed + ': ' + result.documents.length, error: false },
    ...(result.failures ?? []).map((failure) => {
      const reason = failure.ocr_max_pages === undefined ? failure.error : copy.ocrPageLimit(failure.ocr_max_pages)
      return { text: failure.filename + ' · ' + copy.reindexFailed + ': ' + reason, error: true }
    }),
  ]
}
