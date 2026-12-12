# Optional masking of personal data in a question before it is searched or sent anywhere.
from __future__ import annotations

import re

_MONTHS = (
    r"Januar|Februar|März|Maerz|April|Mai|Juni|Juli|August|September|Oktober|"
    r"November|Dezember|January|February|March|April|May|June|July|August|"
    r"September|October|November|December|Jan|Feb|Mär|Mar|Apr|Jun|Jul|Aug|Sep|"
    r"Sept|Okt|Oct|Nov|Dez|Dec"
)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE)
DOMAIN_RE = re.compile(
    r"\b[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9-]+)*"
    r"\.(?:ch|com|de|net|org|info|app|io|ag|li|fr|it|eu|swiss)\b/?",
    re.IGNORECASE,
)
IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Za-z0-9]){10,30}\b")
# "Fr." (Swiss francs) counts only when no letter follows, so "Frau" stays.
_CURRENCY = r"(?:CHF|EUR|USD|Fr\.?(?![A-Za-zÄÖÜäöü])|€|\$)"
AMOUNT_RE = re.compile(
    rf"(?:{_CURRENCY}\s?\d[\d'’.,]*|\d[\d'’.,]*\s?{_CURRENCY})",
    re.IGNORECASE,
)
DATE_NUM_RE = re.compile(r"\b\d{1,2}[.\-/]\d{1,2}[.\-/]\d{2,4}\b")
DATE_WORD_RE = re.compile(
    rf"\b\d{{1,2}}\.?\s?(?:{_MONTHS})\.?(?:\s?\d{{2,4}})?\b", re.IGNORECASE
)
PHONE_RE = re.compile(
    r"(?:\+41|0041|\+\d{1,3}|0)\s?\(?\d{1,3}\)?(?:[\s.\-/]?\d{2,4}){2,4}"
)
REFERENCE_RE = re.compile(r"\b[A-Z]{2,5}[-–/ ]?\d{3,}\b")
NUMBER_HASH_RE = re.compile(r"#\s?\d{3,}")
NUMBER_LONG_RE = re.compile(r"\b\d{5,}\b")
_NAME_STOP = (
    r"(?!(?:Ihr|Ihre|Ihren|Ihrem|Sie|Wir|Ich|Vielen|Besten|Freundliche|"
    r"Liebe|Mit|Der|Die|Das|Und|Bei|Guten|Hallo|Dear|Best|Kind|Thank|Thanks|Dr|Prof)\b)"
)
_TITLE = r"(?:Dr|Prof|med|phil|rer|nat|dent|vet|iur|oec)\.?"
_PARTICLE = r"(?:(?:von|van|de|di|da|du|del|der)[ \t]+)?"
# "Frau Muster", "Herr Dr. Meier", "Frau Dr. med. Keller", "Frau von Arx", "Dr. Keller"
SALUTATION_NAME_RE = re.compile(
    rf"\b((?:Herr|Frau|Hr\.|Fr\.|Mme|Mr\.?|Mrs\.?|Ms\.?)(?:[ \t]+{_TITLE})*"
    rf"|{_TITLE}(?:[ \t]+{_TITLE})*)[ \t]+"
    rf"({_PARTICLE}{_NAME_STOP}[A-ZÄÖÜ][A-Za-zÄÖÜäöüß'-]+"
    r"(?:[ \t]+[A-ZÄÖÜ][A-Za-zÄÖÜäöüß'-]+){0,2})"
)

# order matters: an e-mail before its domain, an IBAN or a date before the bare numbers in it
_REGEX_RULES = (
    (EMAIL_RE, "[EMAIL]"),
    (URL_RE, "[URL]"),
    (DOMAIN_RE, "[URL]"),
    (IBAN_RE, "[IBAN]"),
    (AMOUNT_RE, "[AMOUNT]"),
    (DATE_NUM_RE, "[DATE]"),
    (DATE_WORD_RE, "[DATE]"),
    (REFERENCE_RE, "[NUMBER]"),
    (PHONE_RE, "[PHONE]"),
    (NUMBER_HASH_RE, "[NUMBER]"),
    (NUMBER_LONG_RE, "[NUMBER]"),
)


def _apply_regexes(text: str) -> str:
    for pattern, placeholder in _REGEX_RULES:
        text = pattern.sub(placeholder, text)
    return text


def _mask_salutations(text: str) -> str:
    return SALUTATION_NAME_RE.sub(r"\1 [NAME]", text)


def redact(text: str) -> str:
    """Mask personal data in a question. Best effort: a name without a salutation
    ("Anna Keller") or health details in plain words get through."""
    if not text:
        return text
    return _mask_salutations(_apply_regexes(text))
