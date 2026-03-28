import re

BAD_WORDS = [
    'казино', 'война', 'оскорбление', 'spam', 'xxx', 'терроризм', 'наркотики'
    'порно', 'убийства'
]

def contains_bad_words(text):
    text_lower = text.lower()
    for word in BAD_WORDS:
        if re.search(r'\b' + re.escape(word) + r'\b', text_lower):
            return True
    return False

def normalize_search_query(query):
    query = query.lower().strip()
    query = re.sub(r'\s+', ' ', query)
    return query