"""
CloudTango Scraper - FRESH BROWSER PER CITY
Opens a new browser instance for each city to avoid state issues
"""

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import json
from datetime import datetime

# ==================== CONFIGURATION ====================
URL = "https://www.cloudtango.net/"
HEADLESS = False
SCROLL_PAUSE_TIME = 2
WAIT_AFTER_CLICK = 3
SCROLL_ATTEMPTS_BEFORE_LOAD_MORE = 50  # Keep scrolling to trigger auto-load
# =======================================================

# Major US cities
US_CITIES = [
    "New York, NY", "Los Angeles, CA", "Chicago, IL", "Houston, TX", "Phoenix, AZ",
    "Philadelphia, PA", "San Antonio, TX", "San Diego, CA", "Dallas, TX", "San Jose, CA",
    "Austin, TX", "Jacksonville, FL", "Fort Worth, TX", "Columbus, OH", "Charlotte, NC",
    "San Francisco, CA", "Indianapolis, IN", "Seattle, WA", "Denver, CO", "Washington, DC",
    "Boston, MA", "El Paso, TX", "Nashville, TN", "Detroit, MI", "Oklahoma City, OK",
    "Portland, OR", "Las Vegas, NV", "Memphis, TN", "Louisville, KY", "Baltimore, MD",
    "Milwaukee, WI", "Albuquerque, NM", "Tucson, AZ", "Fresno, CA", "Mesa, AZ",
    "Sacramento, CA", "Atlanta, GA", "Kansas City, MO", "Colorado Springs, CO", "Omaha, NE",
    "Raleigh, NC", "Miami, FL", "Long Beach, CA", "Virginia Beach, VA", "Oakland, CA",
    "Minneapolis, MN", "Tulsa, OK", "Tampa, FL", "Arlington, TX", "New Orleans, LA",
    "Wichita, KS", "Cleveland, OH", "Bakersfield, CA", "Aurora, CO", "Anaheim, CA",
    "Honolulu, HI", "Santa Ana, CA", "Riverside, CA", "Corpus Christi, TX", "Lexington, KY",
    "Henderson, NV", "Stockton, CA", "Saint Paul, MN", "Cincinnati, OH", "St. Louis, MO",
    "Pittsburgh, PA", "Greensboro, NC", "Lincoln, NE", "Anchorage, AK", "Plano, TX",
    "Orlando, FL", "Irvine, CA", "Newark, NJ", "Durham, NC", "Chula Vista, CA",
    "Toledo, OH", "Fort Wayne, IN", "St. Petersburg, FL", "Laredo, TX", "Jersey City, NJ",
    "Chandler, AZ", "Madison, WI", "Lubbock, TX", "Scottsdale, AZ", "Reno, NV",
    "Buffalo, NY", "Gilbert, AZ", "Glendale, AZ", "North Las Vegas, NV", "Winston-Salem, NC",
    "Chesapeake, VA", "Norfolk, VA", "Fremont, CA", "Garland, TX", "Irving, TX",
    "Hialeah, FL", "Richmond, VA", "Boise, ID", "Spokane, WA", "Baton Rouge, LA"
]

def save_companies(all_companies, city_name=""):
    """Save companies to files"""
    companies_list = []
    for url in sorted(all_companies):
        name = url.split('/')[-1].replace('-', ' ').title()
        company_id = url.split('/')[-2] if len(url.split('/')) >= 2 else 'unknown'
        companies_list.append({
            'id': company_id,
            'name': name,
            'url': url
        })
    
    with open('companies.json', 'w', encoding='utf-8') as f:
        json.dump(companies_list, f, indent=2)
    
    with open('companies.txt', 'w', encoding='utf-8') as f:
        for company in companies_list:
            f.write(f"{company['url']}\n")
    
    with open('companies.csv', 'w', encoding='utf-8') as f:
        f.write("ID,Name,URL\n")
        for company in companies_list:
            safe_name = company['name'].replace(',', ';')
            f.write(f"{company['id']},{safe_name},{company['url']}\n")
    
    timestamp = datetime.now().strftime("%H:%M:%S")
    city_info = f" ({city_name})" if city_name else ""
    print(f"💾 [{timestamp}] SAVED {len(companies_list)} total companies{city_info}")
    
    return companies_list


def extract_companies(driver):
    """Extract all company URLs from current page"""
    companies = set()
    links = driver.find_elements(By.CSS_SELECTOR, 'a[href^="/providers/"]')
    
    for link in links:
        try:
            url = link.get_attribute('href')
            if url and '/providers/' in url and url.count('/') >= 4:
                companies.add(url)
        except:
            continue
    
    return companies


def check_for_limit_message(driver):
    """Check if 'list is too long' message appears"""
    try:
        limit_msg = driver.find_elements(By.XPATH, "//*[contains(text(), 'list is too long')]")
        return len(limit_msg) > 0
    except:
        return False


def search_city(driver, city_name):
    """
    Enter city name in search box, click search button, and wait for user confirmation
    """
    try:
        print(f"🔍 Searching for: {city_name}")
        
        # Find the search input
        search_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "autocomplete"))
        )
        
        # Clear and type city name
        search_input.clear()
        time.sleep(0.5)
        search_input.send_keys(city_name)
        time.sleep(1)
        
        # Click the search button
        search_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "search"))
        )
        search_button.click()
        
        print(f"⏳ Waiting for page to load...")
        time.sleep(5)
        
        # Wait for user to verify page loaded correctly
        print(f"\n{'─'*70}")
        print(f"👉 Verify the page loaded correctly for {city_name}")
        print(f"👉 Solve any CAPTCHA if needed")
        print(f"👉 Press ENTER to continue scraping")
        print(f"{'─'*70}")
        input("Press ENTER to continue: ")
        print(f"✅ Continuing...\n")
        
        return True
        
    except Exception as e:
        print(f"❌ Error searching for {city_name}: {e}")
        return False


def scrape_current_city(driver, all_companies, city_name):
    """Scrape all companies for current city with aggressive scrolling"""
    initial_count = len(all_companies)
    scroll_count = 0
    load_more_clicks = 0
    
    print(f"{'─'*70}")
    print(f"📍 Scraping: {city_name}")
    print(f"{'─'*70}")
    
    while True:
        # Check if we hit the limit message
        if check_for_limit_message(driver):
            print(f"  ⚠️  Hit 'list too long' limit - stopping for this city")
            break
        
        # Extract companies
        before = len(all_companies)
        current = extract_companies(driver)
        all_companies.update(current)
        after = len(all_companies)
        new_found = after - before
        
        if new_found > 0:
            print(f"  📊 +{new_found} new | Total: {after} | City: {after - initial_count}")
        
        # Try to find "Load more" button
        load_more_button = None
        try:
            load_more_button = driver.find_element(By.CSS_SELECTOR, 'a.next-selector')
            if load_more_button.is_displayed():
                # Found the button, click it
                print(f"  🔘 Found 'Load more' button - clicking...")
                
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", load_more_button)
                time.sleep(0.5)
                
                try:
                    load_more_button.click()
                except:
                    driver.execute_script("arguments[0].click();", load_more_button)
                
                load_more_clicks += 1
                print(f"  ✅ Clicked 'Load more' (#{load_more_clicks})")
                time.sleep(WAIT_AFTER_CLICK)
                
                # Reset scroll count after clicking load more
                scroll_count = 0
                continue
        except:
            pass
        
        # If no load more button visible, keep scrolling to trigger auto-load
        if scroll_count < SCROLL_ATTEMPTS_BEFORE_LOAD_MORE:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            scroll_count += 1
            
            if scroll_count % 5 == 0:
                print(f"  📜 Scrolling... ({scroll_count}/{SCROLL_ATTEMPTS_BEFORE_LOAD_MORE})")
            
            time.sleep(SCROLL_PAUSE_TIME)
        else:
            # Scrolled enough times without finding load more button
            print(f"  ℹ️  No more content to load after {scroll_count} scrolls")
            break
    
    city_total = len(all_companies) - initial_count
    print(f"  ✅ {city_name}: {city_total} companies")
    
    return city_total


def scrape_single_city(city_name, all_companies):
    """Open fresh browser, scrape one city, close browser"""
    options = uc.ChromeOptions()
    if HEADLESS:
        options.add_argument('--headless')
    
    # Add options to prevent crashes and detection
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-blink-features=AutomationControlled')
    
    driver = None
    city_results = 0
    
    try:
        print(f"\n🌐 Opening fresh browser for {city_name}...")
        driver = uc.Chrome(options=options, version_main=None, use_subprocess=True)
        print(f"✅ Browser opened successfully")
        
        # Give browser time to fully initialize
        time.sleep(3)
        
        # Navigate to site
        print(f"🌐 Navigating to {URL}...")
        try:
            driver.get(URL)
            print(f"✅ Page loaded")
        except Exception as nav_error:
            print(f"❌ Navigation error: {nav_error}")
            return 0
        
        time.sleep(5)
        
        # Search city and wait for user confirmation
        if not search_city(driver, city_name):
            print(f"⚠️  Failed to search {city_name}")
            return 0
        
        # Scrape this city
        city_results = scrape_current_city(driver, all_companies, city_name)
        
        return city_results
        
    except Exception as e:
        print(f"\n❌ ERROR in {city_name}: {e}")
        import traceback
        traceback.print_exc()
        return 0
        
    finally:
        if driver:
            try:
                driver.quit()
                print(f"🔒 Browser closed for {city_name}\n")
            except:
                print(f"⚠️  Browser already closed\n")


def main():
    all_companies = set()
    
    try:
        print(f"\n{'='*70}")
        print(f"CloudTango Scraper - FRESH BROWSER PER CITY")
        print(f"{'='*70}")
        print(f"📍 Cities to search: {len(US_CITIES)}")
        print(f"🔄 Opens a fresh browser for each city")
        print(f"👉 You'll be prompted to press ENTER after each city loads")
        print(f"{'='*70}\n")
        
        cities_processed = 0
        cities_with_results = 0
        
        for i, city in enumerate(US_CITIES, 1):
            print(f"\n{'='*70}")
            print(f"CITY {i}/{len(US_CITIES)}")
            print(f"{'='*70}")
            
            # Scrape this city with fresh browser
            city_results = scrape_single_city(city, all_companies)
            
            if city_results >= 0:  # Even if 0 results, it was processed
                cities_processed += 1
                
            if city_results > 0:
                cities_with_results += 1
            
            # Save after each city
            save_companies(all_companies, city)
            
            print(f"📊 OVERALL: {cities_processed} cities | {len(all_companies)} total companies")
            print(f"{'─'*70}\n")
            
            # Brief pause between cities
            time.sleep(2)
        
        # Final summary
        print(f"\n{'='*70}")
        print(f"✅ COMPLETE!")
        print(f"{'='*70}")
        print(f"📍 Cities: {cities_processed}/{len(US_CITIES)}")
        print(f"📍 Cities with results: {cities_with_results}")
        print(f"📊 Total companies: {len(all_companies)}")
        print(f"📁 Saved to: companies.json, companies.txt, companies.csv")
        print(f"{'='*70}\n")
        
    except KeyboardInterrupt:
        print(f"\n⚠️  INTERRUPTED - Saved {len(all_companies)} companies")
        save_companies(all_companies, "INTERRUPTED")
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        save_companies(all_companies, "ERROR")


if __name__ == "__main__":
    main()