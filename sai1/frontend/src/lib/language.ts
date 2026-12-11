/**
 * The language of a reply. The page's interface is English, but a reply is in
 * the language of its question: German or English, and English for any other
 * language.
 *
 * The answer model decides this for the answers it writes (the language rule
 * of the system prompts in prompts/). A reply that is a fixed text of the
 * page, such as the hand-over note, needs the same decision without a model.
 * That is this file.
 *
 * It only has to tell German from everything else, so it counts words that
 * nearly every German sentence has and no English one, against the same kind
 * of words for English. German wins only with more of them. A question
 * without any such word ("Drucker", "Citrix") is unclear and gets English,
 * like a question in a third language.
 */
export type Language = 'de' | 'en'

// Left out on purpose, because they are also words elsewhere: die, was, hat,
// war, in, an, am, im, um, so, man, also, will, bin, den, tag (English), du,
// des, es, hier (French) and da (Italian).
const GERMAN = new Set(
  (
    'der das dem ein eine einen einem einer kein keine keinen ' +
    'ich mich mir mein meine meinen meinem meiner wir uns unser unsere sie ' +
    'ihr ihre ist sind habe haben hatte kann können muss müssen soll sollte ' +
    'wird werden wurde geht gibt fehlt funktioniert braucht brauche bleibt ' +
    'kommt finde mache darf möchte heisst heißt ' +
    'nicht und oder aber auch noch nur schon sehr mehr jetzt immer wieder ' +
    'neu wie wo wer wen wem wann warum wieso welche welcher welches welchen ' +
    'wohin woher mit bei beim nach von vom zu zum zur für auf aus über ' +
    'unter ohne seit wenn dass weil ob bis durch gegen bitte danke hallo'
  ).split(' '),
)

// Without "it": in a German question that is the IT department.
const ENGLISH = new Set(
  (
    'the is are i my me you your we our this that these those there ' +
    'what where when why how which who can could do does did should would ' +
    'not to of for with from and or but if have has had need please'
  ).split(' '),
)

const WORD = /\p{L}+/gu
const UMLAUT = /[äöüß]/
// Letters beyond ASCII that German does not use: the text is in a third
// language, and its ö or ü says nothing (Turkish, Swedish).
const NOT_GERMAN_LETTER = /[^\p{ASCII}äöüß]/u

export function languageOf(question: string): Language {
  const text = question.toLowerCase()
  const words = text.match(WORD) ?? []
  let german = words.filter((word) => GERMAN.has(word)).length
  const english = words.filter((word) => ENGLISH.has(word)).length
  const letters = words.join('')
  if (UMLAUT.test(letters) && !NOT_GERMAN_LETTER.test(letters)) german += 1
  return german > english ? 'de' : 'en'
}
