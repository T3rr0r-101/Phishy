import re
import string
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer

nltk.download('stopwords', quiet=True)
nltk.download('wordnet', quiet=True)
nltk.download('punkt', quiet=True)
nltk.download('omw-1.4', quiet=True)

lemmatizer = WordNetLemmatizer()

STOP_WORDS = set(stopwords.words('english'))


KEEP_WORDS = {'click', 'verify', 'urget', 'suspend', 'login', 'confirm', 'update', 'free', 'win', 'prize'}

STOP_WORDS = STOP_WORDS - KEEP_WORDS

def remove_html(text):
    """
    Remove HTML tags from email text.
    
    Phishing emails are ofter sent as HTML.
    <html><b>Click HERE</b></html> -> CLICK HERE
    
    re.sub() finds patterns and replaces them.
    '<.*?>' matches anything between < and >
    The ? makes it non-greedy (stops at first >)
    without ?: '<b>hello</b>' might match the whole thing
    With ?:    '<b>hello</b>' matches '<b>' and '</b>' separately
    """
    
    
    clean = re.sub(r'<.*?>', ' ', text, flags=re.DOTALL)
    return clean

def remove_urls(text):
    r"""
    Remove URLs from text.
    
    We extract URL features separately in features.py.
    Inside the text, URLs are just noise - random characters
    that don't help with word-based classification.
    
    Pattern explanation:
    https? -> matches 'http' or 'https' (? makes s optional)
    :// -> literal characters
    \S+ -> one or more non-whitespace characterrs
    |   -> OR
    www\.\S+ ->matches www.anything
    """
    url_pattern = re.compile(
        r'https?://\S+|www\.\S+',
        re.IGNORECASE
    )
    return url_pattern.sub(' ',text)

def remove_email_addresses(text):
    """
    Remove email addresses from text.
    
    Email addresses like support@fake-bank.xyz add noise.
    We handle sender analysis separately in feature engineering.
    
    Pattern: word characters + @ + word characters + . + word chars
    """
    email_pattern = re.compile(r'\S+@\S+\.\S+')
    return email_pattern.sub(' ',text)

def remove_punctuation(text):
    r"""
    Remove punctuation characters.
    
    string.punctuation = !"#$%&'()*+,-./:;<=>?@[\]^_`{|}-
    
    str.maketrans() creates a translation table
    translate() applies it - much faster than re.sub for punctuation
    
    Why keep numbers?
    "win $1000000" - the number hints at lottery scam
    We'll extract number features sepately
    """
    
    translator = str.maketrans(string.punctuation,' ' * len(string.punctuation))
    return text.translate(translator)

def remove_extra_spaces(text):
    r"""
    Remove extra whitespace creates by previous steps.
    
    After removing HTML/URLs/punctuation, we get:
    "click here to verify" (multiple spaces)
    
    re.sub(r'\s+',' ') replaces one or more spaces with single space
    .strip() removes leading/trailing spaces
    """
    return re.sub(r'\s+',' ', text).strip()

def tokenize(text):
    """
    Split text into list of individual words (tokens).
    
    "click here verify account"
    ->["click", "here", "verify", "account"]
    
    .split() splits on whitspace by default.
    Simple and effective for our cleaned text.
    """
    return text.split()

def remove_stopwords(tokens):
    """
    Remove common words that add no meaning.
    
    Input: ["click", "here", "to", "verify", "your", "account"]
    Output:["click", "verify", "account"]
    
    'word not in STOP_WORDS' keeps only words outside our stop list
    len(word) > 2 removes very short words like "a", "an", "is"
    """
    filtered = [
        word for word in tokens
        if word not in STOP_WORDS and len(word) > 2
    ]
    return filtered

def lemmatize_tokens(tokens):
    """
    Convert each word to its base dictionary form.
    
    Input: ["clicking", "verifying", "suspended", "accounts"]
    Output:["click", "verify", "suspend", "account"]
    
    lemmatizer.lematize(word, pos='v') tells it to treat word as a verb
    pos='v' = verb, pos='n' = noun (default)
    Using verb form handles action words better:
    "suspended" as verb -> "suspend"
    "suspended" as noun -> "suspended" (wrong)
    
    We try verb first, then noun if unchanged
    """
    lemmatized = []
    for word in tokens:
        verb_form = lemmatizer.lemmatize(word, pos='v')
        if verb_form != word:
            lemmatized.append(verb_form)
        else:
            noun_form = lemmatizer.lemmatize(word, pos='n')
            lemmatized.append(noun_form)
    return lemmatized

def remove_numbers_only_tokens(tokens):
    """
    Remove tokens that are purely numeric.
    
    After processing, we might have tokens like "123", "4521", "2024"
    Pure numbers with no context add noise.
    Words with numbers like "2fa" are kept (they have meaaning).
    
    .isdigit() returns True if ALL characters are digits
    """ 
    return [word for word in tokens if not word.isdigit()]

def preprocess_text(text):
    """
    Master function: runs full preprocessing pipeline on email text.
    
    Input:  Raw email string (any format)
    Output: Clean string ready for TF-IDF vectorization
    
    This function is called:
    - In train.py: on entire dataset before training 
    - In main.py: on each new email before prediction
    
    IMPORTANT: Both must use identical preprocessing.
    If training uses lowercase but prediction doesn't,
    the model will perform poorly on new inputs.
    """
    
    if not isinstance(text, str):
        return ""
    
    if len(text.strip()) == 0:
        return ""
    
    text = remove_html(text)

    text = text.lower()

    text = remove_email_addresses(text)

    text = remove_urls(text)

    text = remove_punctuation(text)

    text = remove_extra_spaces(text)

    tokens = tokenize(text)

    tokens = remove_stopwords(tokens)

    tokens = lemmatize_tokens(tokens)

    tokens = remove_numbers_only_tokens(tokens)

    clean_text = " ".join(tokens)

    return clean_text

def preprocess_dataframe(df, text_column='text'):
    """
    Apply preprocessing to every row of a DataFrame.
    
    Input: pandas DataFrame with raw text column
    Output: DataFrame with new 'clean_text' column added
    
    .apply() runs a function on every row
    Like doing a for loop but faster (vectorized)
    """
    print(f"Preprocessing {len(df)} emails...")
    
    df['clean_text'] = df[text_column].apply(preprocess_text)
    
    
    before = len(df)
    df = df[df['clean_text'].str.len() > 0]
    after = len(df)
    
    if before - after > 0:
        print(f"Removed {before - after} emails that became empty after cleaning")
        
    print(f"Preprocessing complete. {after} emails ready.")
    return df