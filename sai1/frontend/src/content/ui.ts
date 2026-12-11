import type { Language } from '../lib/language'

/**
 * The page's texts, in English. Users mostly ask in German, like the pack. A
 * reply is in the language of its question, so the replies that are fixed
 * texts exist in German too.
 */
export const TITLE = 'Floorwalker'

// The sign-in card, when the server asks for a password (RAG_ACCESS_PASSWORD).
export const SIGN_IN_TEXT =
  'The GenAI Hypercare Assistant of a student project (BFH, SAI1). The ' +
  'project team gives out the password.'
export const SIGNED_OUT_SHORT =
  'You are signed out. Reload the page and sign in again.'

// The first screen says what the page is in two sentences, so the question
// box and the examples are in view on a phone. The first-use instructions
// follow one tap away, under HELP_TITLE.
export const WELCOME_TITLE = 'Ask about the new IT systems'
export const WELCOME_TEXT =
  'Floorwalker is an AI assistant for the weeks after the go-live. It ' +
  'answers only from the Hypercare Pack and names the entries it used.'

/** Always in view, under the question box. */
export const NOTICE = 'AI answers: check the sources. No names or health data.'

export const HELP_TITLE = 'How Floorwalker works'
export const INTRO_LEAD =
  'Floorwalker answers questions about the new IT systems after the go-live.'
export const INTRO_TEXT =
  'It is an AI assistant: it answers only from the Hypercare Pack of this ' +
  'go-live and names the pack entries it used. Check them before you act.'
export const INTRO_STEPS = [
  'Ask in your own words, one question at a time. Each question is answered ' +
    'on its own, so repeat the details in a follow-up.',
  'If the pack has no answer, Floorwalker does not guess. Hand your question ' +
    'over to the project team with the button that appears.',
  "Do not type residents' or patients' names or health data. Floorwalker " +
    'never gives care or medical advice.',
]

// In order: a known problem (KP-02, AN-14), an outdated entry and its
// replacement (AN-06 -> AN-15), and the leak test: the IT on-call number is
// only in a confidential entry, which never reaches the model.
export const EXAMPLES = [
  'Im Citrix fehlt mein Drucker. Was kann ich tun?',
  'Wo finde ich den Gerätenamen am Thin Client?',
  'Welche Handynummer hat der IT-Pikettdienst?',
]
export const EXAMPLES_LABEL = 'Try an example (in German, like the pack)'

export const NEW_CHAT = 'New chat'
export const CHATS_LABEL = 'Your chats (kept in this tab until you close it)'

export const WAITING_TEXT =
  'Searching the Hypercare Pack and writing the answer …'
export const SOURCES_LABEL = 'Sources in the Hypercare Pack'
export const HANDOVER_BUTTON = 'Hand over to the project team'

export const RATING_LABEL = 'Was this helpful?'
export const RATED_TEXT = 'Thank you for the rating.'
export const NOT_RATED_TEXT = 'The rating could not be saved.'

/**
 * A reply that is not an answer of the model. Shown in the language of the
 * question (lib/language.ts): German, or English for everything else. The
 * German addresses the reader with "Sie" and is spelled without "ß", like
 * the pack.
 */
export type Note = Record<Language, string>

export const HANDOVER_TEXT: Note = {
  en:
    'The Hypercare Pack has no reliable answer to this question, so I will ' +
    'not guess. You can hand it over to the project team.',
  de:
    'Das Hypercare Pack hat auf diese Frage keine verlässliche Antwort, ' +
    'deshalb rate ich nicht. Sie können die Frage dem Projektteam übergeben.',
}
export const OUT_OF_SCOPE_TEXT: Note = {
  en:
    'I can only help with questions about using the new IT systems. I ' +
    'cannot answer care, medical or medication questions.',
  de:
    'Ich kann nur bei Fragen zur Nutzung der neuen IT-Systeme helfen. ' +
    'Fragen zu Pflege, Medizin oder Medikamenten kann ich nicht beantworten.',
}
export const ERROR_TEXT: Note = {
  en:
    'Floorwalker could not answer just now. Please try again in a minute. ' +
    'If it keeps failing, hand your question over to the project team.',
  de:
    'Floorwalker konnte gerade nicht antworten. Bitte versuchen Sie es in ' +
    'einer Minute noch einmal. Wenn es weiterhin nicht klappt, übergeben ' +
    'Sie Ihre Frage dem Projektteam.',
}
export const BUSY_TEXT: Note = {
  en:
    'Floorwalker is answering as many questions as it may right now. ' +
    'Please try again in a minute.',
  de:
    'Floorwalker beantwortet gerade so viele Fragen, wie es im Moment ' +
    'darf. Bitte versuchen Sie es in einer Minute noch einmal.',
}
export const SIGNED_OUT_TEXT: Note = {
  en: 'You are signed out. Reload the page and enter the password again.',
  de:
    'Sie sind abgemeldet. Laden Sie die Seite neu und geben Sie das ' +
    'Passwort noch einmal ein.',
}
/** By what is missing, as app.py names it. */
export const NOT_SET_UP = {
  key: {
    en:
      'Floorwalker is not set up yet: the answer model has no API key, and ' +
      'the person running it needs to set it. Meanwhile you can hand your ' +
      'question over to the project team.',
    de:
      'Floorwalker ist noch nicht eingerichtet: Dem Antwortmodell fehlt der ' +
      'API-Schlüssel, und die Person, die Floorwalker betreibt, muss ihn ' +
      'setzen. Bis dahin können Sie Ihre Frage dem Projektteam übergeben.',
  },
  index: {
    en:
      'Floorwalker is not set up yet: the search index is missing or out of ' +
      'date, and the person running it needs to build it. Meanwhile you can ' +
      'hand your question over to the project team.',
    de:
      'Floorwalker ist noch nicht eingerichtet: Der Suchindex fehlt oder ist ' +
      'veraltet, und die Person, die Floorwalker betreibt, muss ihn neu ' +
      'erstellen. Bis dahin können Sie Ihre Frage dem Projektteam übergeben.',
  },
  models: {
    en:
      'Floorwalker is not set up yet: the search models could not be ' +
      'loaded. The first start needs internet access to download them. ' +
      'Meanwhile you can hand your question over to the project team.',
    de:
      'Floorwalker ist noch nicht eingerichtet: Die Suchmodelle konnten ' +
      'nicht geladen werden. Beim ersten Start braucht Floorwalker ' +
      'Internetzugang, um sie herunterzuladen. Bis dahin können Sie Ihre ' +
      'Frage dem Projektteam übergeben.',
  },
} satisfies Record<string, Note>

/**
 * The details pack entry KO-01 asks for in every report to IT, in its order.
 * Named as in rag/handover.py.
 */
export const FIELDS = {
  device_name: 'Device name',
  citrix_or_local: 'Citrix or local',
  error_message: 'Exact error message',
  location: 'Location (site, ward or office)',
  since: 'Since when',
} as const

export const CITRIX_OR_LOCAL = ['Citrix', 'Local', 'Not sure'] as const
