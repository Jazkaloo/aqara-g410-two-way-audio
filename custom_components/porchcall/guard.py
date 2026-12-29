"""Safety net: recognise sentences that tell a visitor that nobody is home.

This is a list of common wordings, not a guarantee. The rule in the instructions for the
assistant comes first, this check second.
"""

from __future__ import annotations

import re
import unicodedata


def _plain(text: str) -> str:
    """Lower case, without accents and with plain apostrophes."""
    text = unicodedata.normalize("NFKD", text.lower().replace("’", "'"))
    return "".join(char for char in text if not unicodedata.combining(char))


PATTERNS = (
    # English
    r"\b(nobody|no one|none of us|not|\w+n't)\b.{0,25}\b(home|house|in right now)\b",
    r"\b(nobody|no one)\b.{0,10}\b(is here|here|in)\b",
    r"\b(home|house) is empty\b|\b(on (holiday|vacation)|away from home|out of (the house|town)|we are away)\b",
    r"\b(we|they|he|she|i)('ll| will|'re| are| is)?( be)? back (at|in|on|later|tomorrow|tonight)\b",
    # Dutch
    r"\b(niemand|niet|geen)\b.{0,25}\b(thuis|aanwezig|in huis)\b",
    r"\b(van huis|(op|met) vakantie|afwezig|(even|net|nu|momenteel) weg|huis is leeg)\b",
    r"\b(weer thuis|(weer )?terug (om|over|rond|morgen|vanavond))\b",
    # German
    r"\b(niemand|nicht|keiner)\b.{0,25}\b(zu ?hause|daheim)\b",
    r"\b(niemand|keiner)\b.{0,10}\bda\b|\b(im urlaub|abwesend|verreist|wieder (zuruck|zu ?hause))\b",
    # French
    r"\b(personne|pas|aucun)\b.{0,25}\b(maison|chez (nous|moi|eux|elle|lui))\b",
    r"\bpersonne n'est la\b|\b(en vacances|absente?s?|de retour)\b",
    # Spanish, Portuguese, Italian, Catalan, Galician, Romanian
    r"\b(nadie|no|ninguem|nao|ninguen|non|ningu)\b.{0,25}\b(en casa|em casa|na casa|a casa)\b",
    r"\b(nessuno|non)\b.{0,25}\b(in|a) casa\b|\b(in vacanza|fuori casa|assent[ei])\b",
    r"\b(de vacaciones|de ferias|de vacances|fuera de casa|fora de casa|ausentes?)\b",
    r"\b(nimeni|nu)\b.{0,25}\bacasa\b|\bin vacanta\b",
    # Scandinavian languages, Icelandic
    r"\b(ingen|inte|ikke|ikkje)\b.{0,25}\b(hemma|hjemme|heime)\b",
    r"\b(pa (semester|ferie)|bortrest|bortrejst|bortreist)\b|\b(enginn|ekki)\b.{0,25}\bheima\b",
    # Finnish, Estonian, Latvian, Lithuanian, Hungarian
    r"\b(kukaan|ei|emme|kedagi|pole)\b.{0,25}\b(kotona|kodus)\b|\b(lomalla|puhkusel)\b",
    r"\b(neviena|nav|neesam)\b.{0,25}\bmajas\b|\b(nieko|nera|nesame)\b.{0,25}\bnamuose\b",
    r"\b(senki|nem|nincs)\b.{0,25}\b(itthon|otthon)\b|\bnyaral",
    # Polish, Czech, Slovak, Slovenian, Croatian, Bosnian, Serbian (Latin)
    r"\b(nikogo|nie)\b.{0,25}\bw domu\b|\b(na (wakacjach|urlopie)|poza domem)\b",
    r"\b(nikdo|nikto|nejsme|neni|nie|nihce|ni|nismo|nitko|niko|nije|nema)\b.{0,25}\b(doma|kod kuce)\b",
    r"\bna (dovolene|dovolenke|dopustu|odmoru|godisnjem)\b",
    # Russian, Ukrainian, Bulgarian, Serbian, Macedonian
    r"\b(никого|никто|нет|не)\b.{0,25}\bдома\b|\b(нікого|немає|не)\b.{0,25}\bвдома\b",
    r"\b(никой|няма|не|никој|нема|нико|није|нисмо)\b.{0,25}\b(вкъщи|у дома|дома|код куће)\b",
    r"\b(в отпуске|у відпустці|на почивка|на одмору|на одмор)\b",
    # Greek, Turkish
    r"\b(κανείς|κανένας|δεν)\b.{0,25}\bσπίτι\b|\bσε διακοπές\b",
    r"\bevde\b.{0,15}\b(kimse|yok|yokuz|degil|degiliz)\b|\b(kimse|yok)\b.{0,15}\bevde\b|\btatilde",
)
_ABSENCE = re.compile("|".join(_plain(pattern) for pattern in PATTERNS))


def reveals_absence(text: str) -> bool:
    """Return True if the text seems to say that nobody is home."""
    return bool(_ABSENCE.search(" ".join(_plain(text).split())))
