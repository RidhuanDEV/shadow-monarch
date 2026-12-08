"""Rewrite everyday Indonesian engineering slang into the wording the routing rules understand.

Only forms that are informal by themselves are rewritten, so formal Indonesian and English stay unchanged. The
rewrite is used for routing signals only; the user's request is never altered.
"""

from __future__ import annotations

import re

# Informal verbs, mostly the colloquial "-in" suffix.
VERBS = {
    "bikinin": "buat", "bikin": "buat", "buatin": "buat", "tambahin": "tambah", "nambah": "tambah", "benerin": "perbaiki",
    "benarin": "perbaiki", "betulin": "perbaiki", "beresin": "perbaiki", "bagusin": "perbaiki", "enakin": "perbaiki",
    "rapiin": "rapikan", "rapihin": "rapikan", "gantiin": "ganti", "ubahin": "ubah", "cekin": "cek", "hapusin": "hapus",
    "pasangin": "pasang", "kerjain": "implementasikan", "gabungin": "merge", "balikin": "rollback", "naikin": "deploy",
    "simpen": "simpan", "nyimpen": "menyimpan",
}
# Chat abbreviations, expanded so the rules and the example model see ordinary words.
ABBREVIATIONS = {
    "yg": "yang", "udh": "sudah", "sdh": "sudah", "sudh": "sudah", "blm": "belum", "bs": "bisa", "gmn": "bagaimana", "jg": "juga",
    "utk": "untuk", "dgn": "dengan", "tdk": "tidak", "sya": "saya", "dlu": "dulu", "krn": "karena", "krna": "karena",
    "sprti": "seperti", "tlong": "tolong", "tlg": "tolong", "knp": "kenapa", "brrti": "berarti", "trs": "terus", "tpi": "tapi",
    "jdi": "jadi", "dri": "dari", "bnyk": "banyak", "brau": "baru", "ttp": "tetap", "masi": "masih", "sja": "saja", "lg": "lagi",
}
WORDS = {
    "ga":"tidak", "gak": "tidak", "gk": "tidak", "nggak": "tidak", "ngga": "tidak", "enggak": "tidak",
    "lemot": "lambat", "lelet": "lambat", "lola": "lambat", "dobel": "duplikat", "ribet": "rumit", "amburadul": "berantakan",
}
PHRASES: tuple[tuple[str, str], ...] = (
    (r"pop[- ]?up", "modal"),
    (r"(?:kalender\s+)?(?:buat\s+)?pilih\s+tanggal(?:nya)?", "date picker"),
    (r"tampilan(?:nya)?", "UI"),
    (r"bawaan\s+browser", "native"),
    (r"(?:buat\s+)?bayar\s+tagihan", "pembayaran"),
    (r"(?:di\s+)?(?:layar\s+kecil|hp)\b(?=[^\n.]{0,40}\b(?:kepotong|numpuk|berantakan|keluar\s+layar))", "mobile responsive"),
    (r"(?:web|aplikasi|app|server|situs)(?:nya)?\s+(?:lagi\s+)?(?:down|mati|tumbang)", "production down outage"),
    (r"(?:web|aplikasi|app|server|situs)(?:nya)?\s+(?:tidak|ga|gak|ngga|nggak)\s+bisa\s+di(?:akses|buka)", "production down outage"),
    (r"deploy\s+ke\s+server", "deploy ke production"),
    (r"(?:password|sandi|kunci|token)(?:nya)?\s+(?:\w+\s+){0,2}?bocor|bocor\w*\s+(?:\w+\s+){0,2}?(?:password|sandi|kunci|token)", "secret leak"),
)
# "-nya" is only stripped from nouns where it is plainly the article, never from words such as "punya" or "hanya".
NOUNS = r"(?:ui|ux|web|api|form|data|kode|dropdown|tombol|tabel|halaman|aplikasi|server|menu|login|query|branch)"
ARTICLE_NOUNS = rf"({NOUNS})nya"
NAIK = re.compile(r"\bnaik(?:in)?\s+(?:\w+\s+){0,2}?ke\s+server\b", re.IGNORECASE)
# "naikin penjualan" raises a number; only "naikin ... server/production" means shipping.
RAISE = re.compile(r"\bnaikin\b(?=\s+(?:\w+\s+){0,1}?(?:penjualan|omzet|konversi|traffic|trafik|engagement|rating|harga|limit))", re.IGNORECASE)

# Casual requests usually name a symptom, not a task. These broad symptoms pick an owner only when no rule,
# example evidence or lexical match did; they never override one.
SYMPTOMS: tuple[tuple[str, str], ...] = (
    ("shadow-maintain", r"production\s+down\s+outage|\buser\b[^\n.]{0,30}\btidak\s+bisa\s+(?:masuk|akses|login)\b[^\n.]{0,20}\bsemua\b"),
    ("shadow-sec", r"\bsecret\s+leak\b"),
    ("shadow-concurrency", r"\b(?:duplikat|dua\s+kali|minus)\b[^\n.]{0,50}\b(?:klik|simpan|submit|stok|transaksi|pembayaran)\b|"
                           r"\b(?:klik|simpan|submit|stok|data|transaksi)\b[^\n.]{0,50}\b(?:duplikat|dua\s+kali|minus)\b"),
    ("shadow-design", r"\b(?:UI|UX)\b[^\n.]{0,50}\b(?:berantakan|jelek|rapikan|perbaiki|membingungkan)\b|"
                      r"\b(?:rapikan|perbaiki)\b[^\n.]{0,30}\b(?:UI|UX)\b|\b(?:user|pengguna)\b[^\n.]{0,30}\bbingung\b"),
    ("shadow-frontend", r"\b(?:dropdown|modal|date\s*picker|toast|combobox)\b[^\n.]{0,40}\b(?:native|ganti|buat|tambah)\b|"
                        r"\b(?:native|ganti|buat|tambah)\b[^\n.]{0,40}\b(?:dropdown|modal|date\s*picker|toast|combobox)\b"),
    ("shadow-db", r"\bquery\b[^\n.]{0,40}\blambat\b|\blambat\b[^\n.]{0,40}\bquery\b"),
    ("shadow-api", r"\b(?:buat|tambah)\b[^\n.]{0,20}\b(?:endpoint|API)\b"),
    # Everyday work requests, still only when nothing else matched.
    ("shadow-release", r"\b(?:terbitkan|publish|rilis(?:kan)?)\b[^\n.]{0,30}\b(?:versi|version|v\d)|\b(?:versi|version)\s+\d+\b[^\n.]{0,20}\bterbit"),
    ("shadow-sec", r"\b(?:mencurigakan|jahat|malware|karantina\w*)\b|\b(?:scan|audit)\b[^\n.]{0,40}\b(?:file|akses|script|skrip|aman\w*|keamanan|skill)\b|"
                   r"\bsiapa\s+yang\s+menjalankan\b|\bshadow\s+sec\b"),
    ("shadow-ops", r"\bbackup\b[^\n.]{0,40}\b(?:key|kunci|folder|drive|server)\b|\b(?:ssh|vps)\b[^\n.]{0,40}\b(?:server|hapus|ubah|setup|atur)\b|"
                   r"\b(?:hapus|bersihkan)\b[^\n.]{0,50}\b(?:docker|server|cache\s+build)\b|\b(?:batasi|limit)\b[^\n.]{0,30}\b(?:cpu|ram|memori|disk)\b|"
                   r"\bpassword\s+authentication\b|\bserver\b[^\n.]{0,30}\b(?:upgrade|core)\b"),
    ("shadow-frontend", r"\b(?:component|komponen)\b[^\n.]{0,60}\b(?:native|custom\w*)\b"),
    ("shadow-git", r"\b(?:commit|push|pull|merge|rebase)\b"),
    ("shadow-quality", r"\b(?:enhance|tingkatkan)\b[^\n.]{0,20}\b(?:quality|kualitas)\b|\buji\s+routing\b"),
    ("shadow-plan", r"\b(?:checklist|list\s*kan)\b[^\n.]{0,60}\b(?:pengerjaan|task|enhancement|done|belum)\b|"
                    r"\b(?:enhancement|task)\b[^\n.]{0,40}\b(?:checklist|belum)\b"),
    ("shadow-test", r"\b(?:test|tes|uji)\b[^\n.]{0,40}\b(?:clone|file|PASS)\b"),
    ("shadow-debug", r"\b(?:lambat|sering\s+gagal|suka\s+gagal|error\b[^\n.]{0,20}\b(?:random|acak)|tiba[- ]tiba|time\s*out)\b"),
)
_SYMPTOMS = tuple((skill, re.compile(pattern, re.IGNORECASE)) for skill, pattern in SYMPTOMS)


def symptom_owner(original: str, routed: str) -> str | None:
    """Owner for a casual request that describes a symptom; None for formal text or an unknown symptom."""
    if not _MARKERS.search(original):
        return None
    return next((skill for skill, pattern in _SYMPTOMS if pattern.search(routed)), None)


_PHRASES = tuple((re.compile(rf"\b(?:{pattern})", re.IGNORECASE), value) for pattern, value in PHRASES)
_ARTICLE = re.compile(rf"\b{ARTICLE_NOUNS}\b", re.IGNORECASE)
_WORD = re.compile(r"[A-Za-z]+")
# Without one of these the text is not casual Indonesian and is returned untouched.
_MARKERS = re.compile(
    r"\b(?:dong|nih|sih|deh|gue|gw|lo|lu|banget|udah|belom|gimana|kalo|biar|pake|doang|aja|nya|abis|oiya|oke|ya|kah|"
    + "|".join(sorted({*VERBS, *WORDS, *ABBREVIATIONS}, key=len, reverse=True))
    + rf"|{NOUNS}nya|tampilan\w*|pop[- ]?up|bawaan\s+browser)\b",
    re.IGNORECASE,
)


def normalize(text: str) -> str:
    """Return the routing form of a request; identical to the input when it carries no informal marker."""
    if not _MARKERS.search(text):
        return text
    result = RAISE.sub("tingkatkan", text)
    result = NAIK.sub("deploy ke production", result)
    result = _ARTICLE.sub(lambda match: match[1], result)
    for pattern, value in _PHRASES:
        result = pattern.sub(value, result)
    table = {**VERBS, **WORDS, **ABBREVIATIONS}
    result = _WORD.sub(lambda match: table.get(match[0].lower(), match[0]), result)
    for pattern, value in _PHRASES:  # a verb rewrite can complete a phrase, for example "naikin ... server"
        result = pattern.sub(value, result)
    return result
