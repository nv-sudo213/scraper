import os
import requests
import sqlite3
import time
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- Configuration ---
DB_FILE = "representatives.db"
# It's best practice to get API keys from environment variables
# In your terminal, run: export GOOGLE_API_KEY="your_actual_key"
API_KEY = os.getenv("GOOGLE_API_KEY")

# --- Database Management ---
def setup_database():
    """Creates the database and the representatives table if they don't exist."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS representatives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            title TEXT,
            party TEXT,
            state TEXT,
            source TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    print("✅ Database is set up.")

def insert_representative(cursor, name, title, party, state, source):
    """Inserts a single representative into the DB using an existing cursor."""
    cursor.execute("""
        INSERT INTO representatives (name, title, party, state, source)
        VALUES (?, ?, ?, ?, ?)
    """, (name, title, party, state, source))

# --- Scraping & API Functions ---

def fetch_senators(cursor, state_name):
    """Fetches senators for a given state from senate.gov."""
    print(f"Fetching senators for {state_name}...")
    url = "https://www.senate.gov/senators/index.htm"
    
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    
    driver = webdriver.Chrome(options=options)
    try:
        driver.get(url)
        # Use an explicit wait for the table to be present
        table_element = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "table.standard01"))
        )
        html = table_element.get_attribute("outerHTML")
        soup = BeautifulSoup(html, "html.parser")

        rows = soup.find_all("tr")[1:]  # Skip header row
        count = 0
        for row in rows:
            cols = [td.get_text(strip=True) for td in row.find_all("td")]
            if len(cols) >= 4:
                # The state name in the table is the full name
                if cols[3].lower() == state_name.lower():
                    name = cols[0]
                    party = cols[2]
                    state = cols[3]
                    insert_representative(cursor, name, "U.S. Senator", party, state, "senate.gov")
                    count += 1
        print(f"✅ Found and added {count} senators for {state_name}.")

    finally:
        driver.quit()

def fetch_governor(cursor, state_name):
    """Fetches the governor for a given state from nga.org."""
    print(f"Fetching governor for {state_name}...")
    url = "https://www.nga.org/governors/"

    options = Options()
    options.add_argument("--headless")
    
    driver = webdriver.Chrome(options=options)
    try:
        driver.get(url)
        # Use an explicit wait for the cards to be present
        cards = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((By.CLASS_NAME, "governor-card"))
        )
        
        for card in cards:
            state = card.find_element(By.CLASS_NAME, "governor-state").text.strip()
            if state.lower() == state_name.lower():
                name = card.find_element(By.CLASS_NAME, "governor-name").text.strip()
                party = card.find_element(By.CLASS_NAME, "governor-party").text.strip()
                insert_representative(cursor, name, f"Governor, {state}", party, state, "nga.org")
                print(f"✅ Found and added the governor of {state_name}.")
                return # Exit after finding the correct governor
                
    finally:
        driver.quit()

def fetch_house_reps(cursor, zip_code, state_name):
    """Fetches House representatives for a ZIP code from the Google Civic Info API."""
    if not API_KEY:
        print("❌ ERROR: GOOGLE_API_KEY environment variable not set. Skipping House Reps.")
        return

    print(f"Fetching House representatives for ZIP code {zip_code}...")
    url = f"https://civicinfo.googleapis.com/civicinfo/v2/representatives?address={zip_code}&key={API_KEY}"
    
    try:
        resp = requests.get(url)
        resp.raise_for_status() # Will raise an error for bad responses (4xx or 5xx)
        data = resp.json()
        count = 0
        for office in data.get("offices", []):
            if "United States House of Representatives" in office["name"]:
                for index in office["officialIndices"]:
                    person = data["officials"][index]
                    name = person["name"]
                    title = office["name"]
                    party = person.get("party", "Unknown")
                    insert_representative(cursor, name, title, party, state_name, "civicinfo.googleapis.com")
                    count += 1
        print(f"✅ Found and added {count} House representatives for ZIP {zip_code}.")
    except requests.exceptions.RequestException as e:
        print(f"❌ Could not fetch House reps: {e}")

# --- Main Execution ---
if __name__ == "__main__":
    setup_database()

    # --- Example Run ---
    target_state = "California"
    target_zip = "90210" # A ZIP in California

    #


