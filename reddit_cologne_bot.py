import os
import praw
import time
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import json

# ===== SETTINGS =====
KEYWORDS = [
    "grand soir",
    "mfk grand soir",
    "layton",
    "parfums de marly layton",
    "pdm layton"
]
SUBREDDIT = "fragranceswap"
CHECK_INTERVAL = 60  # seconds
SEEN_FILE = "seen_posts.json"

# ===== ENV VARIABLES =====
EMAIL_SENDER = os.environ.get("EMAIL_SENDER")
EMAIL_APP_PASSWORD = os.environ.get("EMAIL_APP_PASSWORD")
EMAIL_RECEIVER = os.environ.get("EMAIL_RECEIVER")
CLIENT_ID = os.environ.get("CLIENT_ID")
CLIENT_SECRET = os.environ.get("CLIENT_SECRET")
REDDIT_USERNAME = os.environ.get("REDDIT_USERNAME")
REDDIT_PASSWORD = os.environ.get("REDDIT_PASSWORD")

# ===== LOAD SEEN POSTS =====
seen_posts = set()
if os.path.exists(SEEN_FILE):
    with open(SEEN_FILE, "r") as f:
        seen_posts = set(json.load(f))

def save_seen():
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen_posts), f)

# ===== EMAIL FUNCTION =====
def send_email(subject, body):
    msg = MIMEMultipart()
    msg["From"] = EMAIL_SENDER
    msg["To"] = EMAIL_RECEIVER
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_SENDER, EMAIL_APP_PASSWORD)
            server.send_message(msg)
        print(f"📧 Email sent: {subject}")
    except Exception as e:
        print(f"❌ Email failed: {e}")

# ===== REDDIT LOGIN =====
reddit = praw.Reddit(
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    user_agent=f"CologneTracker/1.0 by {REDDIT_USERNAME}",
    username=REDDIT_USERNAME,
    password=REDDIT_PASSWORD
)

# ===== MAIN LOOP =====
print("Bot started, monitoring r/fragranceswap...")
try:
    while True:
        print("Checking new posts...")
        for submission in reddit.subreddit(SUBREDDIT).new(limit=25):
            if submission.id in seen_posts:
                continue

            title_text = (submission.title or "").lower()
            selftext = (submission.selftext or "").lower()
            full_text = title_text + " " + selftext

            match_keyword = None
            for kw in KEYWORDS:
                if kw.lower() in full_text:
                    match_keyword = kw
                    break

            if match_keyword:
                # Try to extract a price like $123 or 123$
                price_match = re.search(r"\$\s?\d+|\d+\s?\$", full_text)
                price = price_match.group(0) if price_match else "n/a"

                subject = f"{match_keyword.title()} - price: {price}"
                body = f"{submission.title}\n\nhttps://reddit.com{submission.permalink}\n\n{submission.selftext[:1000]}"
                send_email(subject, body)
                print(f"💥 Found match: {submission.title}")

            seen_posts.add(submission.id)
        save_seen()
        time.sleep(CHECK_INTERVAL)
except KeyboardInterrupt:
    print("Stopped. Saving seen posts...")
    save_seen()
