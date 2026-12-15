import { useRef, useState } from 'react'
import type { FormInstance } from 'antd'
import { documentsApi } from '@/api/documents'
import type { FieldSuggestions, Sensitivity, SuggestedField, Suggestion } from '@/api/types'

// Only a field that was right at least nine times in ten on the documents already here is
// filled in; the others are shown for the person to take over with a click (ADR 0022).
const FILLED: SuggestedField[] = ['authority']
const OFFERED: SuggestedField[] = ['title', 'category']

type State =
  | { status: 'idle' }
  | { status: 'asking' }
  | { status: 'done' }
  | { status: 'none'; reason: 'no_provider' | 'no_text' | 'failed'; askedFor: Sensitivity }

/**
 * The AI reads the opening of the chosen file and fills the form (ADR 0022). It
 * never writes over what the person entered, and each filled field keeps the words
 * of the file it rests on until the person changes it.
 */
export function useFieldSuggestions(form: FormInstance) {
  const [state, setState] = useState<State>({ status: 'idle' })
  const [quotes, setQuotes] = useState<Partial<Record<SuggestedField, string>>>({})
  const [offers, setOffers] = useState<Partial<Record<SuggestedField, Suggestion>>>({})
  const entered = useRef(new Set<string>())
  // The latest request; an answer for a file chosen before, or after the upload began, is dropped.
  const request = useRef(0)

  const removeFilled = () => {
    form.resetFields([...FILLED, ...OFFERED].filter((field) => field in quotes && !entered.current.has(field)))
    setQuotes({})
    setOffers({})
  }

  const ask = async (file: File, sensitivity: Sensitivity) => {
    const current = ++request.current
    removeFilled()
    setState({ status: 'asking' })
    let answer: FieldSuggestions
    try {
      answer = await documentsApi.suggestFields(file, sensitivity)
    } catch {
      answer = { available: false, reason: 'failed', fields: {}, model: null }
    }
    if (current !== request.current) return
    if (!answer.available) {
      setState({ status: 'none', reason: answer.reason ?? 'failed', askedFor: sensitivity })
      return
    }
    const filled: Partial<Record<SuggestedField, string>> = {}
    for (const field of FILLED) {
      const suggestion = answer.fields[field]
      if (!suggestion || entered.current.has(field)) continue
      form.setFieldValue(field, suggestion.value)
      filled[field] = suggestion.quote
    }
    void form.validateFields(Object.keys(filled))
    setQuotes(filled)
    setOffers(Object.fromEntries(
      OFFERED.filter((field) => answer.fields[field] && !entered.current.has(field)).map((field) => [field, answer.fields[field]]),
    ))
    setState({ status: 'done' })
  }

  return {
    state,
    ask,
    /** What the AI read for a field it does not fill, until the person takes it over or enters a value. */
    offerOf: (field: SuggestedField) => (field in quotes ? undefined : offers[field]),
    take(field: SuggestedField) {
      const offer = offers[field]
      if (!offer) return
      form.setFieldValue(field, offer.value)
      void form.validateFields([field])
      setQuotes((previous) => ({ ...previous, [field]: offer.quote }))
    },
    quoteOf: (field: SuggestedField) => quotes[field],
    /** The person changed these fields: they are theirs from now on. */
    onEntered(fields: string[]) {
      fields.forEach((field) => entered.current.add(field))
      setOffers((previous) =>
        Object.fromEntries(Object.entries(previous).filter(([field]) => !fields.includes(field))),
      )
      setQuotes((previous) =>
        Object.fromEntries(Object.entries(previous).filter(([field]) => !fields.includes(field))),
      )
    },
    /** May a rule of the form set this field? Not over the person's entry or a filled value. */
    isFree: (field: SuggestedField) => !entered.current.has(field) && !(field in quotes),
    /** No more answers for this file: it was taken out, or the upload began. */
    stop() {
      request.current++
      setState((previous) => (previous.status === 'asking' ? { status: 'idle' } : previous))
    },
    clear() {
      request.current++
      removeFilled()
      setState({ status: 'idle' })
    },
    forget() {
      request.current++
      entered.current.clear()
      setQuotes({})
      setOffers({})
      setState({ status: 'idle' })
    },
  }
}
