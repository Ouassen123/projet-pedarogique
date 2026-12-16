from __future__ import annotations

import re
import unicodedata

_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")

# Dictionary of well-known Moroccan personal names and their correct Arabic
# spelling.  This avoids crude letter-by-letter transliteration for names
# that have an established Arabic form.
_COMMON_NAMES = {
    # First names
    "siham": "سهام",
    "farok": "فاروق",
    "farouk": "فاروق",
    "farouck": "فاروق",
    "fatima": "فاطمة",
    "fatima zahrae": "فاطمة الزهراء",
    "fatima zohra": "فاطمة الزهراء",
    "fatimaezzahra": "فاطمة الزهراء",
    "khadija": "خديجة",
    "mohamed": "محمد",
    "mohammed": "محمد",
    "ahmed": "أحمد",
    "ahmad": "أحمد",
    "said": "سعيد",
    "saïd": "سعيد",
    "hassan": "حسن",
    "houssain": "حسين",
    "hussein": "حسين",
    "youssef": "يوسف",
    "yousself": "يوسف",
    "yousseff": "يوسف",
    "younes": "يونس",
    "youness": "يونس",
    "imane": "إيمان",
    "iman": "إيمان",
    "salma": "سلمى",
    "sara": "سارة",
    "maryam": "مريم",
    "meriem": "مريم",
    "meryem": "مريم",
    "najat": "نجاة",
    "nadia": "نادية",
    "nadya": "نادية",
    "samira": "سميرة",
    "karim": "كريم",
    "khalid": "خالد",
    "khalil": "خليل",
    "rachid": "رشيد",
    "rashid": "رشيد",
    "tarik": "طارق",
    "tariq": "طارق",
    "hamza": "حمزة",
    "othmane": "عثمان",
    "othman": "عثمان",
    "reda": "رضى",
    "rida": "رضى",
    "abdelali": "عبد العالي",
    "abdelilah": "عبد الإله",
    "abdelali2": "عبد العالي",
    "abdelatif": "عبد اللطيف",
    "abdelatif2": "عبد اللطيف",
    "abdelkarim": "عبد الكريم",
    "abdelmalek": "عبد الملك",
    "abdelouahed": "عبد الواحد",
    "abdelouahid": "عبد الواحد",
    "abdelhak": "عبد الحق",
    "abdelhafid": "عبد الحفيظ",
    "abdellah": "عبد الله",
    "abdullah": "عبد الله",
    "aboubakr": "أبو بكر",
    "bouazza": "بوعزة",
    "bennani": "بناني",
    "benani": "بناني",
    # Last names
    "afounas": "أفوناس",
    "tarfi": "الطرفي",
    "el amrani": "العمري",
    "amrani": "العمري",
    "el idrissi": "الإدريسي",
    "idrissi": "الإدريسي",
    "el fassi": "الفاسي",
    "fassi": "الفاسي",
    "el alaoui": "العلوي",
    "alaoui": "العلوي",
    "el ghazouani": "الغزواني",
    "bensaid": "بنسعيد",
    "ben said": "بنسعيد",
    "benslimane": "بنسليمان",
    "benjelloun": "بنجلون",
    "benjelloul": "بنجلول",
    "berrada": "برادة",
    "chaoui": "شاوي",
    "chraibi": "الشريف",
    "daoudi": "داودي",
    "el khattabi": "الخطابي",
    "el khattabi2": "الخطابي",
    "fahim": "فهيم",
    "ghali": "غالي",
    "haddad": "حداد",
    "hammouti": "حموتي",
    "hassani": "حسني",
    "el hassani": "حسني",
    "ibrahimi": "إبراهيمي",
    "jahidi": "جهيدي",
    "kabbaj": "قباج",
    "khalil": "خليل",
    "lahlou": "لحلو",
    "lamaati": "لامتي",
    "el mansouri": "المنصوري",
    "mansouri": "المنصوري",
    "moussaoui": "موساوي",
    "naciri": "ناصري",
    "el ouafi": "الوافي",
    "ouafy": "الوافي",
    "el ouali": "الواليل",
    "razi": "راضي",
    "sabri": "صبري",
    "el saidi": "السعيدي",
    "saidi": "السعيدي",
    "tazi": "التازي",
    "el tazi": "التازي",
    "wahbi": "وهبي",
    "el yousfi": "اليوسفي",
    "yousfi": "اليوسفي",
    "ziani": "زياني",
    "zouhir": "زهير",
    "zouhair": "زهير",
}

# Heuristic transliteration rules for personal names.
# This is intentionally deterministic and only used as a fallback when
# no Arabic source value already exists and the name is not in the dictionary.
_DIGRAPHS = [
    ("sch", "ش"),
    ("sh", "ش"),
    ("ch", "ش"),
    ("gh", "غ"),
    ("kh", "خ"),
    ("th", "ث"),
    ("dh", "ذ"),
    ("ph", "ف"),
    ("qu", "كو"),
    ("ou", "و"),
    ("oi", "وا"),
    ("ai", "اي"),
    ("ay", "اي"),
    ("ei", "ي"),
    ("ey", "ي"),
    ("ng", "نغ"),
    ("nn", "ن"),
    ("mm", "م"),
    ("ll", "ل"),
    ("ss", "س"),
    ("tt", "ت"),
    ("dd", "د"),
    ("rr", "ر"),
    ("ee", "ي"),
    ("oo", "و"),
]

_LETTERS = {
    "a": "ا",
    "b": "ب",
    "c": "ك",
    "d": "د",
    "e": "ي",
    "f": "ف",
    "g": "ج",
    "h": "ه",
    "i": "ي",
    "j": "ج",
    "k": "ك",
    "l": "ل",
    "m": "م",
    "n": "ن",
    "o": "و",
    "p": "ب",
    "q": "ق",
    "r": "ر",
    "s": "س",
    "t": "ت",
    "u": "و",
    "v": "ف",
    "w": "و",
    "x": "كس",
    "y": "ي",
    "z": "ز",
}

# Prefixes that should be handled specially (common in Moroccan names)
_PREFIXES = {
    "es-": "الـ",
    "el ": "الـ",
    "el-": "الـ",
    "es": "الـ",
    "el": "الـ",
    "ech": "الـ",
    "ech-": "الـ",
    "ben ": "بن ",
    "ben-": "بن",
    "ben": "بن",
    "abd ": "عبد ",
    "abd-": "عبد",
    "abd": "عبد",
    "bel ": "بل ",
    "bel-": "بل",
    "bel": "بل",
}


def _strip_diacritics(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _transliterate_token(token: str) -> str:
    """Transliterate a single token (no spaces) using digraphs and letter rules."""
    if not token:
        return token

    # Check common names dictionary first (whole token)
    if token in _COMMON_NAMES:
        return _COMMON_NAMES[token]

    # Check prefixes
    for prefix, arabic_prefix in _PREFIXES.items():
        if token.startswith(prefix):
            rest = token[len(prefix):]
            if rest:
                return arabic_prefix + _transliterate_token(rest)

    i = 0
    pieces = []
    while i < len(token):
        matched = False
        for source, target in _DIGRAPHS:
            if token.startswith(source, i):
                pieces.append(target)
                i += len(source)
                matched = True
                break
        if matched:
            continue

        char = token[i]
        pieces.append(_LETTERS.get(char, char))
        i += 1

    return "".join(pieces)


def transliterate_latin_name_to_arabic(text: str) -> str:
    """Transliterate a Latin personal name into Arabic script.

    The function is a fallback only: it never overwrites an existing Arabic value.
    It also leaves already-Arabic text untouched.
    """
    if not text:
        return ""

    stripped = text.strip()
    if not stripped:
        return ""

    if _ARABIC_RE.search(stripped):
        return stripped

    # Check the full name in the dictionary first (e.g. "fatima zahrae")
    ascii_text = _strip_diacritics(stripped).lower()
    if ascii_text in _COMMON_NAMES:
        return _COMMON_NAMES[ascii_text]

    tokens = re.split(r"(\s+|-|'|’)", ascii_text)
    translated = []
    skip_next_token = None

    for idx, token in enumerate(tokens):
        if not token:
            continue
        if token.isspace() or token in {"-", "'", "’"}:
            translated.append(" ")
            continue

        if skip_next_token is not None:
            if token == skip_next_token:
                skip_next_token = None
                continue
            skip_next_token = None

        # Check if this token is a bare prefix (e.g. "es", "el", "ben", "abd")
        # and the next non-separator token exists — combine them
        if token in _PREFIXES and not token.endswith("-") and not token.endswith(" "):
            # Look ahead for the next meaningful token, skipping separators
            next_token = None
            for j in range(idx + 1, len(tokens)):
                if not tokens[j]:
                    continue
                if tokens[j].isspace() or tokens[j] in {"-", "'", "’"}:
                    continue
                next_token = tokens[j]
                break

            if next_token:
                arabic_prefix = _PREFIXES[token]
                rest_arabic = _transliterate_token(next_token)
                translated.append(arabic_prefix + rest_arabic)
                skip_next_token = next_token
                continue

        translated.append(_transliterate_token(token))

    result = "".join(translated).strip()
    return re.sub(r"\s+", " ", result)


# ---------------------------------------------------------------------------
# Semantic translation of filiere names (French → Arabic)
# ---------------------------------------------------------------------------

_FILIERE_DICTIONARY = {
    # DCA filieres
    "finance, audit et controle": "المالية، التدقيق و المراقبة",
    "finance, audit et contrôle": "المالية، التدقيق و المراقبة",
    "gestion fiscale comptable et financiere": "التدبير الضريبي المحاسبي و المالي",
    "gestion fiscale comptable et financière": "التدبير الضريبي المحاسبي و المالي",
    # DCESS filieres
    "audit, finance et controle de gestion": "التدقيق، المالية و مراقبة التدبير",
    "audit, finance et contrôle de gestion": "التدقيق، المالية و مراقبة التدبير",
    "intelligence artificielle et ntic au service de la decision publique. enjeux, outils et gouvernance": "الذكاء الاصطناعي و تكنولوجيات الإعلام و الاتصال في خدمة القرار العمومي. الرهانات، الأدوات و التدبير",
    # Master filieres
    "intelligence artificielle pour l'economie numerique et la gestion": "الذكاء الإصطناعي للإقتصاد الرقمي و التدبير",
    "droit des affaires et e.business": "قانون الأعمال و التجارة الإلكترونية",
    "droit international public": "القانون الدولي العمومي",
    "droit public des affaire et de commerce international": "القانون العمومي للأعمال و التجارة الدولية",
    "finance fiscalite & comptabilite": "المالية، الجباية و المحاسبة",
    "logistique portuaire et transport international (lpti)": "اللوجستيك المينائي و النقل الدولي",
    "management des ressources humaines et de la qualite": "تدبير الموارد البشرية و الجودة",
    "economie de developpement durable et d'innovation": "اقتصاد التنمية المستدامة و الابتكار",
    "etudes immobilieres et documentation digitale": "الدراسات العقارية و التوثيق الرقمي",
    "politique penale, suivi et analyse des phenomenes criminelles": "السياسة الجنائية و رصد وتحليل الظاهرة الاجرامية",
    "le droit penal des affaires et la justice numerique": "القانون الجنائي للأعمال والعدالة الرقمية",
    "droit civil, affaires et des operations de credit": "القانون المدني والأعمال والمعاملات الائتمانية",
    "droit des affaires compare": "القانون المقارن للأعمال",
    "droit et sciences administratifs et financiers de developpement": "القانون والعلوم الإدارية والمالية للتنمية",
    "procedures juridiques et modes alternatifs de reglement des litigs": "المساطر القانونية و الوسائل البديلة لتسوية المنازعات",
    "contentieux contractuels et technologies modernes": "المنازعات العقدية والتكنولوجيات الحديثة",
    "litiges civils et commerciaux": "المنازعات المدنية و التجارية",
    "professions juridiques et judiciaires et transformations economiques et numeriques": "المهن القانونية و القضائية و التحولات الاقتصادية و الرقمية",
    "le systeme douanier et litiges d'investissement": "النظام الجمركي ومنازعات الاستثمار",
    "droit de l'investissement et les mecanismes de gestion des conflits": "قانون الاستثمار وآليات تدبير المنازعات",
    "droit des contentieux": "قانون المنازعات",
    "les lois du commerce, des affaires et de la transformation numerique": "قوانين التجارة والأعمال والتحول الرقمي",
}

_FILIERE_WORD_MAP = {
    "finance": "المالية",
    "audit": "التدقيق",
    "controle": "المراقبة",
    "contrôle": "المراقبة",
    "gestion": "التدبير",
    "fiscale": "الضريبية",
    "comptable": "المحاسبي",
    "financiere": "المالية",
    "financière": "المالية",
    "droit": "القانون",
    "affaires": "الأعمال",
    "commerce": "التجارة",
    "international": "الدولي",
    "public": "العمومي",
    "civil": "المدني",
    "penal": "الجنائي",
    "pénal": "الجنائي",
    "logistique": "اللوجستيك",
    "portuaire": "المينائي",
    "transport": "النقل",
    "management": "التدبير",
    "ressources": "الموارد",
    "humaines": "البشرية",
    "qualite": "الجودة",
    "qualité": "الجودة",
    "economie": "الاقتصاد",
    "économie": "الاقتصاد",
    "developpement": "التنمية",
    "développement": "التنمية",
    "durable": "المستدامة",
    "innovation": "الابتكار",
    "etudes": "الدراسات",
    "études": "الدراسات",
    "immobilieres": "العقارية",
    "immobilières": "العقارية",
    "documentation": "التوثيق",
    "digitale": "الرقمي",
    "intelligence": "الذكاء",
    "artificielle": "الاصطناعي",
    "numerique": "الرقمي",
    "numérique": "الرقمي",
    "technologies": "التكنولوجيات",
    "contentieux": "المنازعات",
    "litiges": "النزاعات",
    "litige": "النزاع",
    "procedures": "المساطر",
    "procédures": "المساطر",
    "juridiques": "القانونية",
    "justice": "العدالة",
    "systeme": "النظام",
    "système": "النظام",
    "douanier": "الجمركي",
    "investissement": "الاستثمار",
    "conflits": "المنازعات",
    "conflit": "المنزاع",
    "professions": "المهن",
    "judiciaires": "القضائية",
    "transformations": "التحولات",
    "transformation": "التحول",
    "lois": "قوانين",
    "loi": "قانون",
    "sciences": "العلوم",
    "administratifs": "الإدارية",
    "financiers": "المالية",
    "compare": "المقارن",
    "comparé": "المقارن",
    "decision": "القرار",
    "décision": "القرار",
    "enjeux": "الرهانات",
    "outils": "الأدوات",
    "gouvernance": "التدبير",
    "service": "خدمة",
    "ntic": "تكنولوجيات الإعلام و الاتصال",
    "e.business": "التجارة الإلكترونية",
    "credit": "الائتمان",
    "crédit": "الائتمان",
    "operations": "المعاملات",
    "opérations": "المعاملات",
    "modes": "الوسائل",
    "alternatifs": "البديلة",
    "reglement": "تسوية",
    "règlement": "تسوية",
    "analyse": "تحليل",
    "suivi": "رصد",
    "phenomenes": "الظواهر",
    "phénomènes": "الظواهر",
    "criminelles": "الإجرامية",
    "humain": "الإنسان",
    "droits": "الحقوق",
    "investissement": "الاستثمار",
    "mecanismes": "الآليات",
    "mécanismes": "الآليات",
    "didactique": "الديداكتيك",
}


def translate_filiere_to_arabic(text: str) -> str:
    """Translate a French filiere name to Arabic semantically.

    Unlike ``transliterate_latin_name_to_arabic`` which is phonetic,
    this function performs a semantic translation using a dictionary
    of known filiere names and a word-by-word fallback.
    """
    if not text:
        return ""
    stripped = text.strip()
    if not stripped:
        return ""
    if _ARABIC_RE.search(stripped):
        return stripped

    ascii_text = _strip_diacritics(stripped).lower().strip()

    if ascii_text in _FILIERE_DICTIONARY:
        return _FILIERE_DICTIONARY[ascii_text]

    # Fallback: word-by-word translation
    words = re.split(r"[\s,;&]+", ascii_text)
    translated_words = []
    for word in words:
        if not word:
            continue
        if word in _FILIERE_WORD_MAP:
            translated_words.append(_FILIERE_WORD_MAP[word])
        else:
            translated_words.append(transliterate_latin_name_to_arabic(word))

    return " ".join(translated_words)
