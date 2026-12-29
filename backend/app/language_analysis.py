"""Conservative script and code-mixing diagnostics for Indian-language text.

This module detects Unicode script patterns only. Latin text may be English,
Romanized Indian language, or mixed; the module deliberately does not guess.
"""
import re
from collections import Counter

SCRIPT_RANGES = (
    ("Devanagari", 0x0900, 0x097F),
    ("Bengali", 0x0980, 0x09FF),
    ("Gurmukhi", 0x0A00, 0x0A7F),
    ("Gujarati", 0x0A80, 0x0AFF),
    ("Odia", 0x0B00, 0x0B7F),
    ("Tamil", 0x0B80, 0x0BFF),
    ("Telugu", 0x0C00, 0x0C7F),
    ("Kannada", 0x0C80, 0x0CFF),
    ("Malayalam", 0x0D00, 0x0D7F),
    ("Sinhala", 0x0D80, 0x0DFF),
    ("Meetei_Mayek", 0xABC0, 0xABFF),
    ("Ol_Chiki", 0x1C50, 0x1C7F),
    ("Arabic", 0x0600, 0x06FF),
)


def script_of(character):
    codepoint = ord(character)
    if character.isascii() and character.isalpha():
        return "Latin"
    for name, start, end in SCRIPT_RANGES:
        if start <= codepoint <= end:
            return name
    return None


def analyze_text(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text must be a non-empty string.")
    counts = Counter()
    token_scripts = []
    for token in re.findall(r"[^\W_]+", text, flags=re.UNICODE):
        scripts = [script_of(char) for char in token]
        scripts = [script for script in scripts if script]
        if not scripts:
            continue
        dominant = Counter(scripts).most_common(1)[0][0]
        token_scripts.append({"token": token, "script": dominant,
                              "mixed_script_token": len(set(scripts)) > 1})
        counts.update(scripts)
    present = sorted(counts)
    has_latin = "Latin" in counts
    has_indic_or_arabic = any(script not in {"Latin"} for script in counts)
    return {
        "character_script_counts": dict(sorted(counts.items())),
        "scripts_detected": present,
        "script_mixed": len(present) > 1,
        "possible_code_mixing": has_latin and has_indic_or_arabic,
        "token_script_annotations": token_scripts,
        "language_identification": "NOT_INFERRED",
        "romanized_language_identification": "NOT_SUPPORTED",
        "warning": "Script mixing is not language identification. Latin tokens may be English, Romanized Indian language, names, or abbreviations; fluent review is required."
    }
