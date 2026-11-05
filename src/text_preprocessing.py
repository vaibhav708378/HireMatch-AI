import spacy
import re

nlp = spacy.load("en_core_web_sm")

def preprocess_text(text):
    """
    Preprocess the input text by removing special characters, extra spaces, and converting to lowercase.

    Args:
        text (str): Input text.
    Returns:
        str: Preprocessed text.
    """

    #Remove URLs and email addresses
    text = re.sub(r'https?://\S+|www\.\S+', ' ', text)
    text = re.sub(
        r'\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b',
        ' ',
        text
    )

    #Remove special characters and digits
    text = re.sub(r'[^a-zA-Z0-9+#.\s]', ' ', text)

    #Process text with spaCy to remove stop words and lemmatize
    doc = nlp(text)

    cleaned_tokens = []

    for token in doc:
        if not token.is_stop and not token.is_punct:
            if token.text.strip():
                cleaned_tokens.append(token.lemma_.lower())

    return ' '.join(cleaned_tokens)

if __name__ == "__main__":
    sample = """
    I am working on Python programming
    and developing machine learning projects.
    """

    print(preprocess_text(sample))