import requests
from bs4 import BeautifulSoup
import json
import os
from datetime import datetime
import smtplib
from email.mime.text import MIMEText

# ----------------------
# CONFIG
# ----------------------
SEARCH_TERMS = ["kia sedona"]
YEARS = ["2015", "2016", "2017", "2018"]

BLACK_KEYWORDS = ["black", "blk", "ebony", "dark", "aurora"]

DATA_FILE = "seen_results.json"

SOURCES = [
    {
        "name": "U-Pull Denver",
        "url": "https://www.upullandpay.com/locations/colorado/denver/"
    },
    {
        "name": "LKQ Denver",
        "url": "https://locations.lkqpickyourpart.com/en-us/co/denver/"
    }
]

EMAIL_FROM = os.getenv("EMAIL_FROM")
EMAIL_TO = os.getenv("EMAIL_TO")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

# ----------------------
# EMAIL FUNCTION
# ----------------------
def send_email(subject, body):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = EMAIL_FROM
    msg["To"] = EMAIL_TO

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(EMAIL_FROM, EMAIL_PASSWORD)
        server.send_message(msg)

# ----------------------
# HELPERS
# ----------------------
def is_black_vehicle(text):
    return any(keyword in text for keyword in BLACK_KEYWORDS)

def scrape_site(source):
    results = []

    try:
        r = requests.get(source["url"], timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")

        for link in soup.find_all("a"):
            raw_text = link.get_text().strip()
            text = raw_text.lower()

            if any(term in text for term in SEARCH_TERMS):
                if any(year in text for year in YEARS):

                    results.append({
                        "title": raw_text,
                        "url": source["url"],
                        "source": source["name"],
                        "is_black": is_black_vehicle(text),
                        "timestamp": datetime.now().isoformat()
                    })

    except Exception as e:
        print(f"Error with {source['name']}: {e}")

    return results

def load_old():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return []

def save(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ----------------------
# MAIN
# ----------------------
def main():
    print("Checking yards...")

    old_results = load_old()
    new_results = []

    for source in SOURCES:
        results = scrape_site(source)
        new_results.extend(results)

    old_titles = {r["title"] for r in old_results}
    fresh = [r for r in new_results if r["title"] not in old_titles]

    black_hits = [r for r in fresh if r["is_black"]]
    other_hits = [r for r in fresh if not r["is_black"]]

    if black_hits:
        message = f"Checked at {datetime.now()}\n\n🔥 BLACK SEDONA FOUND:\n\n"
        for item in black_hits:
            message += f"{item['source']}\n{item['title']}\n{item['url']}\n\n"

        send_email("🔥 Black Sedona Found", message)

    elif other_hits:
        message = f"Checked at {datetime.now()}\n\n🚐 Sedona Found (not black):\n\n"
        for item in other_hits:
            message += f"{item['source']}\n{item['title']}\n{item['url']}\n\n"

        send_email("Sedona Found", message)

    else:
        print("No new Sedonas today.")

    save(old_results + fresh)

if __name__ == "__main__":
    main()
