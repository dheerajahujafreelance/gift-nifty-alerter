import os
import re
import requests
from bs4 import BeautifulSoup
from curl_cffi import requests as cffi_requests

# --- Configuration from GitHub Secrets ---
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID").strip()
URL = "https://www.moneycontrol.com/live-index/gift-nifty?symbol=in;gsx"


def fetch_gift_nifty():
    """Fetches the GIFT Nifty value from Moneycontrol's hidden input field."""
    try:
        session = cffi_requests.Session(impersonate="chrome")
        response = session.get(URL, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Primary target: hidden input with id="spotValue"
        price_input = soup.select_one("input#spotValue")
        if price_input and price_input.get("value"):
            return price_input["value"].strip()

        # Fallback: look for any hidden input whose id contains 'spotValue'
        for inp in soup.find_all("input", {"type": "hidden"}):
            if "spotValue" in (inp.get("id") or ""):
                return inp["value"].strip()

        return "Price element not found (HTML structure may have changed)"
    except Exception as e:
        return f"Error fetching data: {str(e)}"

def send_telegram_alert(message):
    """Sends a message to the configured Telegram chat."""
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram credentials missing.")
        return

    # Basic sanity check: bot tokens look like 123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
    if ":" not in TELEGRAM_TOKEN or "\n" in TELEGRAM_TOKEN:
        print(f"Invalid TELEGRAM_TOKEN format (len={len(TELEGRAM_TOKEN)}). "
              "Check for trailing whitespace/newline in GitHub Secrets.")
        return

    api_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML"
    }

    try:
        resp = requests.post(api_url, json=payload, timeout=10)
        if resp.status_code != 200:
            print(f"Telegram API error {resp.status_code}: {resp.text}")
        resp.raise_for_status()
        print("Telegram alert sent successfully.")
    except Exception as e:
        print(f"Failed to send Telegram message: {e}")

if __name__ == "__main__":
    value = fetch_gift_nifty()
    
    # Format the message
    msg = f"<b>📈 GIFT NIFTY Update</b>\n\nCurrent Value: <code>{value}</code>"
    
    # Send it
    send_telegram_alert(msg)
