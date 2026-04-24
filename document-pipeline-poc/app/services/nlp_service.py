import spacy

_nlp = None

def get_nlp():
    global _nlp
    if _nlp is None:
        _nlp = spacy.load("en_core_web_sm")
    return _nlp


def extract_entities(text: str) -> list[dict]:
    doc = get_nlp()(text)
    results = []
    for ent in doc.ents:
        sent = ent.sent
        results.append({
            "text": ent.text,
            "nlp_label": ent.label_,
            "start_char": ent.start_char,
            "end_char": ent.end_char,
            "sentence": sent.text,
            "sentence_number": len(results) + 1,
            "page_number": 1,
        })
    return results
