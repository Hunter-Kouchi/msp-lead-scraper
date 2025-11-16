import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import json
from datetime import datetime

# ==================== CONFIGURATION ====================
URL = "https://clutch.co/us/it-services/msp?agency_size=2+-+9&agency_size=Freelancer&agency_size=10+-+49"
HEADLESS = False
WAIT_AFTER_LOAD = 3
WAIT_BETWEEN_PAGES = 2
OUTPUT_FILE = f"clutch_companies_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"


def setup_driver(headless=False):
    """Initialize undetected Chrome driver"""
    options = uc.ChromeOptions()
    if headless:
        options.add_argument('--headless')
    
    # macOS specific fixes
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-blink-features=AutomationControlled')
    
    try:
        driver = uc.Chrome(options=options, use_subprocess=True)
        driver.maximize_window()
        time.sleep(1)
        return driver
    except Exception as e:
        print(f"Error creating driver with subprocess, trying without: {e}")
        driver = uc.Chrome(options=options)
        driver.maximize_window()
        time.sleep(1)
        return driver


def extract_companies(driver):
    """Extract company data from the current page"""
    companies = []
    
    # Find all provider containers
    provider_elements = driver.find_elements(By.CSS_SELECTOR, "div.provider.provider-row")
    
    for idx, provider in enumerate(provider_elements, 1):
        try:
            company_data = {}
            
            # Extract company name and profile link
            try:
                title_link = provider.find_element(By.CSS_SELECTOR, "a.provider__title-link")
                company_data['name'] = title_link.text.strip()
                company_data['profile_url'] = title_link.get_attribute('href')
            except Exception as e:
                continue
            
            # Extract "Visit Website" link
            try:
                website_links = provider.find_elements(By.CSS_SELECTOR, "a.provider__cta-link")
                company_data['website_url'] = None
                
                for link in website_links:
                    if "Visit Website" in link.text:
                        company_data['website_url'] = link.get_attribute('href')
                        break
                    
            except Exception as e:
                company_data['website_url'] = None
            
            companies.append(company_data)
            
        except Exception as e:
            continue
    
    return companies


def save_to_json(data, filename):
    """Save scraped data to JSON file"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump({
            'total_companies': len(data),
            'last_updated': datetime.now().isoformat(),
            'companies': data
        }, f, indent=2, ensure_ascii=False)


def has_next_page(driver):
    """Check if there's a next page available by looking for the disabled class"""
    try:
        next_button = driver.find_element(By.CSS_SELECTOR, "a.sg-pagination-v2-next")
        
        # Check if it has the 'sg-pagination-v2-disabled' class
        classes = next_button.get_attribute('class')
        
        if 'sg-pagination-v2-disabled' in classes:
            return False
        return True
    except NoSuchElementException:
        return False


def click_next_page(driver):
    """Click the next page button"""
    try:
        # Wait for the next button to be present
        next_button = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "a.sg-pagination-v2-next:not(.sg-pagination-v2-disabled)"))
        )
        
        # Scroll to the pagination area
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_button)
        time.sleep(1)
        
        # Try JavaScript click first (more reliable)
        try:
            driver.execute_script("arguments[0].click();", next_button)
            print("    ✓ Clicked Next button using JavaScript")
        except:
            # Fallback to regular click
            next_button.click()
            print("    ✓ Clicked Next button using Selenium")
        
        return True
        
    except Exception as e:
        print(f"    ✗ Error clicking next button: {e}")
        return False


def main():
    driver = None
    all_companies = []
    page_number = 1
    
    try:
        # Setup driver
        print("="*70)
        print("CLUTCH.CO MULTI-PAGE SCRAPER")
        print("="*70)
        print(f"Output file: {OUTPUT_FILE}\n")
        
        print("Initializing browser...")
        driver = setup_driver(headless=HEADLESS)
        print("✓ Browser initialized successfully\n")
        
        # Load first page
        print(f"Loading first page...")
        driver.get(URL)
        print("✓ Page loaded\n")
        
        # Wait for page to load
        print("Waiting for companies to load...")
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.provider.provider-row"))
        )
        time.sleep(WAIT_AFTER_LOAD)
        print("✓ Companies loaded\n")
        
        while True:
            print(f"{'='*70}")
            print(f"PAGE {page_number}")
            print(f"{'='*70}")
            
            # Extract companies from current page
            print(f"Extracting companies from page {page_number}...")
            page_companies = extract_companies(driver)
            
            if page_companies:
                all_companies.extend(page_companies)
                print(f"✓ Found {len(page_companies)} companies on this page")
                print(f"✓ Total companies so far: {len(all_companies)}")
                
                # Show sample from this page
                with_website = sum(1 for c in page_companies if c['website_url'])
                print(f"  - Companies with website links: {with_website}/{len(page_companies)}")
                
                # Show first company as example
                if page_companies:
                    print(f"  - Example: {page_companies[0]['name']}")
                
                # Save progress after each page
                save_to_json(all_companies, OUTPUT_FILE)
                print(f"✓ Progress saved to {OUTPUT_FILE}")
                
            else:
                print("⚠ No companies found on this page")
            
            # Check if there's a next page
            if has_next_page(driver):
                print(f"\n→ Next page button is available")
                
                # Click next button
                if click_next_page(driver):
                    print(f"→ Waiting for page {page_number + 1} to load...")
                    time.sleep(WAIT_BETWEEN_PAGES)
                    
                    # Wait for new page to load
                    try:
                        WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "div.provider.provider-row"))
                        )
                        time.sleep(WAIT_AFTER_LOAD)
                        page_number += 1
                        print(f"✓ Page {page_number} loaded successfully\n")
                    except TimeoutException:
                        print("⚠ Timeout waiting for next page to load")
                        break
                else:
                    print("⚠ Failed to click next button")
                    break
            else:
                print(f"\n{'='*70}")
                print("🏁 REACHED LAST PAGE - Next button is disabled")
                print(f"{'='*70}")
                break
        
        # Final summary
        print(f"\n{'='*70}")
        print("SCRAPING COMPLETE!")
        print(f"{'='*70}")
        print(f"Total pages scraped: {page_number}")
        print(f"Total companies extracted: {len(all_companies)}")
        print(f"Companies with website links: {sum(1 for c in all_companies if c['website_url'])}")
        print(f"Companies without website links: {sum(1 for c in all_companies if not c['website_url'])}")
        print(f"\nFinal data saved to: {OUTPUT_FILE}")
        
        # Show sample of final data
        print(f"\n{'='*70}")
        print("SAMPLE OF EXTRACTED DATA (First 5 companies):")
        print(f"{'='*70}")
        for i, company in enumerate(all_companies[:5], 1):
            print(f"\n{i}. {company['name']}")
            print(f"   Profile: {company['profile_url']}")
            print(f"   Website: {company['website_url'] or 'N/A'}")
        
        if len(all_companies) > 5:
            print(f"\n... and {len(all_companies) - 5} more companies")
        
    except KeyboardInterrupt:
        print("\n\n⚠ Scraping interrupted by user")
        if all_companies:
            save_to_json(all_companies, OUTPUT_FILE)
            print(f"Progress saved! {len(all_companies)} companies in {OUTPUT_FILE}")
    
    except Exception as e:
        print(f"\n❌ Error occurred: {e}")
        import traceback
        traceback.print_exc()
        
        if all_companies:
            save_to_json(all_companies, OUTPUT_FILE)
            print(f"\nPartial data saved: {len(all_companies)} companies in {OUTPUT_FILE}")
    
    finally:
        if driver:
            print("\n\nPress Enter to close browser...")
            input()
            driver.quit()


if __name__ == "__main__":
    main()