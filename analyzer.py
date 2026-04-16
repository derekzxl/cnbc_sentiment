import feedparser
import spacy
from finvader import finvader
import time
from threading import Lock

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    # This might happen if the model isn't downloaded yet. 
    # In production/deployment, the build command should handle this.
    nlp = None

FEEDS = {
    "Top News": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "World News": "https://www.cnbc.com/id/100727362/device/rss/rss.html",
    "Earnings": "https://www.cnbc.com/id/15839135/device/rss/rss.html",
    "Economy": "https://www.cnbc.com/id/20910258/device/rss/rss.html",
    "Technology": "https://www.cnbc.com/id/19854910/device/rss/rss.html"
}

# Simple in-memory cache
cache = {
    "data": None,
    "last_updated": 0
}
cache_lock = Lock()
CACHE_TTL = 600  # 10 minutes

def get_sentiment(text):
    """
    Analyzes sentiment using FinVADER which is optimized for financial text.
    Returns a dict with label and compound score.
    """
    if not text:
        return {"label": "Neutral", "score": 0.0}
    
    # finvader returns a dict: {'neg': ..., 'neu': ..., 'pos': ..., 'compound': ...}
    # It uses VADER + financial lexicons (SentiBignomics + Henry)
    scores = finvader(text, use_sentibignomics=True, use_henry=True, indicator='compound')
    score = scores
    
    if score > 0.05:
        label = "Bullish"
    elif score < -0.05:
        label = "Bearish"
    else:
        label = "Neutral"
        
    return {"label": label, "score": round(float(score), 4)}

def extract_nlp_features(text):
    """
    Uses spaCy to extract key subjects (nsubj, nsubjpass, pobj) and adjectives.
    """
    if not nlp or not text:
        return "N/A", []
    
    doc = nlp(text)
    subject_list = []
    adjectives = []
    
    # Dependencies we are interested in for main subjects/objects
    target_deps = {"nsubj", "nsubjpass", "pobj"}
    
    for token in doc:
        # Subject/Object extraction. Ignore pronouns.
        if token.dep_ in target_deps and token.pos_ != "PRON":
            # Gather compound words preceding the token (e.g., "Tech" in "Tech Giant")
            # Sort by index to ensure correct word order
            parts = [t.text for t in sorted(token.lefts, key=lambda x: x.i) if t.dep_ == "compound"]
            parts.append(token.text)
            subject_list.append(" ".join(parts))
            
        # Adjective extraction
        if token.pos_ == "ADJ":
            adjectives.append(token.text)

    # De-duplicate subjects while maintaining order
    seen = set()
    unique_subjects = [x for x in subject_list if not (x in seen or seen.add(x))]
    
    # Fallback to noun chunks if no specific dependencies were found
    if not unique_subjects:
        chunks = [chunk.text for chunk in doc.noun_chunks]
        if chunks:
            # Use the longest noun chunk as a primary subject fallback
            unique_subjects = [sorted(chunks, key=len, reverse=True)[0]]

    # Format the display string with commas
    display_subject = ", ".join(unique_subjects) if unique_subjects else "News"
    
    # Clean up adjectives (unique, max 4)
    adjs = list(dict.fromkeys(adjectives)) # Unique preserving order
    
    return display_subject, adjs[:4]

def fetch_and_analyze_feeds():
    """
    Fetches all CNBC feeds and runs analysis.
    """
    global cache
    
    now = time.time()
    with cache_lock:
        if cache["data"] and (now - cache["last_updated"] < CACHE_TTL):
            return cache["data"]
    
    results = []
    
    for name, url in FEEDS.items():
        feed = feedparser.parse(url)
        articles = []
        
        # Limit to top 15 articles per feed for performance/readability
        for entry in feed.entries[:15]:
            title_text = entry.get("title", "No Title")
            description_text = entry.get("description", "")
            sentiment = get_sentiment(description_text)
            
            # Extract subjects from title
            title_subjects, _ = extract_nlp_features(title_text)
            # Extract subjects and adjectives from description
            desc_subjects, adjectives = extract_nlp_features(description_text)
            
            articles.append({
                "title": title_text,
                "link": entry.get("link", "#"),
                "published": entry.get("published", ""),
                "description": description_text,
                "sentiment": sentiment,
                "title_subjects": title_subjects,
                "desc_subjects": desc_subjects,
                "adjectives": adjectives
            })
            
        results.append({
            "feed_name": name,
            "articles": articles
        })
        
    with cache_lock:
        cache["data"] = results
        cache["last_updated"] = now
        
    return results
