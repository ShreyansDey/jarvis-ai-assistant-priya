"""
Dictionary client service using Free Dictionary API.
Provides definitions, phonetics, and grammatical parts of speech.
"""
import requests


def get_word_definition(word: str) -> str:
    """Fetches clean word definition from the Free Dictionary API."""
    clean_word = word.strip().lower()
    if not clean_word:
        return "Which word would you like me to look up?"

    url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{clean_word}"
    try:
        res = requests.get(url, timeout=5)
        if res.status_code == 200:
            data = res.json()
            # Extract first meaning and definition
            meaning = data[0]["meanings"][0]
            part_of_speech = meaning.get("partOfSpeech", "word")
            definition = meaning["definitions"][0]["definition"]

            # Format strictly for natural human speech (no markdown/bullets)
            return f"{clean_word.capitalize()} is {part_of_speech}: {definition}"
        elif res.status_code == 404:
            return f"I couldn't find a definition for {clean_word}."
    except Exception:
        pass

    return "Sorry, I had trouble reaching the dictionary service."

