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
    """Fetches the GIFT Nifty value from Moneycontrol."""
    try:
        # Use curl_cffi with Chrome impersonation to bypass CDN blocks
        session = cffi_requests.Session(impersonate="chrome")
        response = session.get(URL, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # --- Extraction Logic ---
        # Moneycontrol structures can change. We look for the main price display.
        # This tries a few common selectors used for the index value.
        price_element = soup.select_one("div.inprice1") or soup.select_one("span#inp_price") or soup.find("div", class_="pcstksper")
        
        if price_element:
            return price_element.get_text(strip=True)
        
        # Fallback: Look for the price near the header
        # Sometimes the value is in a specific span near the title
        header = soup.find("h1")
        if header:
            # Look for numeric patterns in the surrounding text
            # This is a generic fallback if specific IDs fail
            text = soup.get_text()
            match = re.search(r'GIFT NIFTY\s*([\d,]+\.\d+)', text)
            if match:
                return match.group(1)
                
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
