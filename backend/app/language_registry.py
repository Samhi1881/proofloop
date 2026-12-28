"""Language and writing-format registry.

Coverage describes documented provider capability, not ProofLoop validation.
The chat model accepts prompts without a language_code; its documented coverage
must not be confused with translation or speech API coverage.
"""
LANGUAGES = [
    {"name":"English","code":"en-IN","script":"Latin","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Assamese","code":"as-IN","script":"Assamese","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Bengali","code":"bn-IN","script":"Bengali","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Bodo","code":"brx-IN","script":"Devanagari","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Dogri","code":"doi-IN","script":"Devanagari","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Gujarati","code":"gu-IN","script":"Gujarati","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Hindi","code":"hi-IN","script":"Devanagari","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Kannada","code":"kn-IN","script":"Kannada","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Kashmiri","code":"ks-IN","script":"Perso-Arabic / Devanagari","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Konkani","code":"kok-IN","script":"Devanagari / Latin","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Maithili","code":"mai-IN","script":"Devanagari","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Malayalam","code":"ml-IN","script":"Malayalam","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Manipuri (Meitei)","code":"mni-IN","script":"Meitei Mayek / Bengali","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Marathi","code":"mr-IN","script":"Devanagari","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Nepali","code":"ne-IN","script":"Devanagari","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Odia","code":"od-IN","script":"Odia","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Punjabi","code":"pa-IN","script":"Gurmukhi","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Sanskrit","code":"sa-IN","script":"Devanagari","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Santali","code":"sat-IN","script":"Ol Chiki / Devanagari","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Sindhi","code":"sd-IN","script":"Perso-Arabic / Devanagari","sarvam_translate":True,"sarvam_105b":False},
    {"name":"Tamil","code":"ta-IN","script":"Tamil","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Telugu","code":"te-IN","script":"Telugu","sarvam_translate":True,"sarvam_105b":True},
    {"name":"Urdu","code":"ur-IN","script":"Perso-Arabic","sarvam_translate":True,"sarvam_105b":False},
]
FORMATS = [
    {"id":"native","label":"Native script"},
    {"id":"romanized","label":"Romanized"},
    {"id":"code_mixed","label":"Code-mixed"},
]

def get_registry():
    return {
        "items": [
            {**language, "proofloop_status":"NOT_TESTED",
             "formats": [item["id"] for item in FORMATS],
             "coverage_note": (
                 "Documented Sarvam-105B language coverage"
                 if language["sarvam_105b"] else
                 "Input can be submitted; Sarvam-105B language quality is not documented here"
             )}
            for language in LANGUAGES
        ],
        "formats": FORMATS,
        "count": len(LANGUAGES),
        "tested_count": 0,
        "validation_policy": "Provider capability is not ProofLoop validation. Mark a language verified only after human-reviewed evaluation records exist.",
    }
