import re
import time

# Basic English profanity list for MVP
BAD_WORDS = [
    'fuck', 'shit', 'bitch', 'asshole', 'cunt', 'dick', 'pussy', 'bastard', 'slut', 'whore', 'nigger', 'faggot'
]

# Regex patterns for PII
# Email pattern
EMAIL_PATTERN = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
# Simple phone number pattern (matches basic international/domestic formats)
PHONE_PATTERN = r'\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'

# In-memory store for rate limiting: { user_id: [timestamps of last few messages] }
user_activity = {}
SPAM_LIMIT = 5 # max messages
SPAM_WINDOW = 10 # seconds

def mask_profanity(text):
    for word in BAD_WORDS:
        # Case insensitive replace with ***
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        text = pattern.sub('***', text)
    return text

def mask_pii(text):
    text = re.sub(EMAIL_PATTERN, '[EMAIL PROTECTED]', text)
    text = re.sub(PHONE_PATTERN, '[PHONE PROTECTED]', text)
    return text

def check_spam(user_id):
    """Returns an error message if the user is spamming, else None."""
    now = time.time()
    
    if user_id not in user_activity:
        user_activity[user_id] = []
        
    # Keep only timestamps within the SPAM_WINDOW
    user_activity[user_id] = [ts for ts in user_activity[user_id] if now - ts < SPAM_WINDOW]
    
    if len(user_activity[user_id]) >= SPAM_LIMIT:
        return "You are sending messages too fast. Please wait a moment."
        
    user_activity[user_id].append(now)
    return None

def process_message(user_id, text):
    """
    Passes text through all moderation filters.
    Returns (success: bool, processed_text: str or error_msg: str)
    """
    spam_err = check_spam(user_id)
    if spam_err:
        return False, spam_err
        
    text = mask_profanity(text)
    text = mask_pii(text)
    
    return True, text
