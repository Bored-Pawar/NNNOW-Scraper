# necessary libraries
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
import time
import logging
import re
import json
import os
import hashlib
from datetime import datetime

# setup logging
logging.basicConfig(
    filename="scraper.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filemode="w"  # overwrite each run
)

# get_driver block
def get_driver(headless: bool = False):
    options_settings = Options()

    if headless:
        options_settings.add_argument('--headless')
        options_settings.add_argument('--disable-gpu')
        options_settings.add_argument('--window-size=1980,1080')

    driver = webdriver.Chrome(options=options_settings)
    driver.maximize_window()
    logging.info("Chrome driver started successfully")
    return driver


# dynamic input block 
def dynamic_input(driver, start_url, Product_user_input, wait_time=20):
    driver.get(start_url)
    logging.info(f"Opened URL: {start_url}")

    # Find search container 
    try:
        try:
            search_div = driver.find_element(By.CLASS_NAME, "nwc-grid-col.nwc-grid-col-xs.nw-desktopheader-searchbarcol")  
            logging.info("Search div found by CLASS_NAME")
        except:
            try:
                search_div = driver.find_element(By.CSS_SELECTOR, "#root > div > div > header > div.nwc-grid-container > div.nwc-grid-row.nw-desktopheader-mainbarrow > div.nwc-grid-col.nw-desktopheader-mainbarcol > div > div.nwc-grid-col.nwc-grid-col-xs.nw-desktopheader-searchbarcol")  
                logging.info("Search div found by CSS_SELECTOR")
            except:
                search_div = driver.find_element(By.XPATH, "/html/body/div[1]/div/div/header/div[1]/div[2]/div[2]/div/div[1]")  
                logging.info("Search div found by XPATH")
    except Exception as e:
        logging.error(f"Failed to locate search div: {e}")
        return None

    # Find search input box inside div 
    try:
        try:
            search_box = search_div.find_element(By.ID, "7417586944")  
            logging.info("Search input found by ID")
        except:
            try:
                search_box = search_div.find_element(By.CLASS_NAME, "nwc-inp.nw-searchbar-input")  
                logging.info("Search input found by CLASS_NAME")
            except:
                try:
                    search_box = search_div.find_element(By.CSS_SELECTOR, "#\37 417586944") 
                    logging.info("Search input found by CSS_SELECTOR")
                except:
                    search_box = search_div.find_element(By.XPATH, "/html/body/div[1]/div/div/header/div[1]/div[2]/div[2]/div/div[1]/div/div[1]/div/form/input")  
                    logging.info("Search input found by XPATH")
    except Exception as e:
        logging.error(f"Failed to locate search input: {e}")
        return None

    # Sleep before typing
    logging.info("Sleeping 5 seconds to view main page")
    time.sleep(5)

    # Enter product and search
    try:
        search_box.clear()
        search_box.send_keys(Product_user_input)
        search_box.send_keys(Keys.ENTER)
        logging.info(f"Entered product '{Product_user_input}' and pressed Enter")
    except Exception as e:
        logging.error(f"Failed to send keys to search box: {e}")
        return None

    # Wait for page change
    try:
        WebDriverWait(driver, wait_time).until(EC.url_changes(start_url))
        logging.info("Search results page loaded successfully")
    except Exception as e:
        logging.warning(f"URL might not have changed after search: {e}")

    # Freeze after search 
    logging.info("Sleeping 10 seconds to view results page")
    time.sleep(5)

    return driver.current_url

# scrolling function
def scroll_until_all_loaded(driver, wait_time=20, max_items=-1):
    logging.info("Starting infinite scroll ...")

    product_container = None
    # Find main container div that contains all product blocks
    try:
        try:
            product_container = WebDriverWait(driver, wait_time).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".nwc-grid-col.nwc-grid-col-xs.nw-listingpage-list"))
            )
            logging.info("Product container found by CSS_SELECTOR")
        except Exception:
            try:
                product_container = WebDriverWait(driver, wait_time).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#root > div > div > div > div.nwc-grid-container.nw-listingpage-container > div > div.nwc-grid-col.nwc-grid-col-xs.nw-listingpage-list"))
                )
                logging.info("Product container found by CSS_SELECTOR (full path)")
            except Exception:
                product_container = WebDriverWait(driver, wait_time).until(
                    EC.presence_of_element_located((By.XPATH, "/html/body/div[1]/div/div/div/div[3]/div/div[2]"))
                )
                logging.info("Product container found by XPATH")
    except Exception as e:
        logging.error(f"Failed to locate the main product container: {e}")
        return

    # Inside the container, find the counter element
    counter_el = None
    try:
        try:
            counter_el = WebDriverWait(driver, wait_time).until(
                lambda d: product_container.find_element(By.CLASS_NAME, "nw-listingpage-productcount")
            )
            logging.info("Counter found inside container by CLASS_NAME")
        except Exception:
            try:
                counter_el = WebDriverWait(driver, wait_time).until(
                    lambda d: product_container.find_element(By.CSS_SELECTOR, "#root > div > div > div > div.nwc-grid-container.nw-listingpage-container > div > div.nwc-grid-col.nwc-grid-col-xs.nw-listingpage-list > div > div.nw-listingpage-productcount")
                )
                logging.info("Counter found inside container by CSS_SELECTOR")
            except Exception:
                counter_el = WebDriverWait(driver, wait_time).until(
                    lambda d: product_container.find_element(By.XPATH, "/html/body/div[1]/div/div/div/div[3]/div/div[2]/div/div[4]")
                )
                logging.info("Counter found inside container by XPATH")
    except Exception as e:
        logging.warning(f"Counter not found inside container: {e}")
        counter_el = None

    last_visible = 0
    total = None
    max_no_change_loops = 15
    no_change_count = 0
    scroll_pause_time = 2
    scroll_attempts = 0
    max_scroll_attempts = 1000

    while scroll_attempts < max_scroll_attempts:
        scroll_attempts += 1
        
        # Count current loaded products
        try:
            product_cards = product_container.find_elements(By.CLASS_NAME, "nw-productlist-eachproduct")
            visible = len(product_cards)
        except Exception as e:
            logging.warning(f"Failed counting product cards: {e}")
            visible = last_visible

        # Also try to read counter if available
        if counter_el:
            try:
                counter_text = counter_el.text
                numbers = re.findall(r"\d+", counter_text)
                if len(numbers) >= 2:
                    counter_visible, total = int(numbers[0]), int(numbers[1])
                    if scroll_attempts % 10 == 0:
                        logging.info(f"Progress: {visible} products loaded | Counter: {counter_visible}/{total}")
            except Exception as e:
                if scroll_attempts % 20 == 0:
                    logging.warning(f"Failed to parse counter text: {e}")

        # Stop if reached total products (from counter) or max_items limit
        if (total is not None and visible >= total) or (max_items != -1 and visible >= max_items):
            logging.info(f"Reached desired products: {visible} (Target: {'All' if max_items==-1 else max_items})")
            break

        # Scroll strategy: scroll to a product 90% down the list
        try:
            if product_cards:
                scroll_to_index = max(0, int(len(product_cards) * 0.9))
                target_product = product_cards[scroll_to_index]
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target_product)
                if scroll_attempts % 10 == 0:
                    logging.info(f"Scrolled to product #{scroll_to_index + 1}/{len(product_cards)}")
        except Exception as e:
            logging.warning(f"Failed to scroll to target product: {e}")
            try:
                driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight;", product_container)
            except:
                pass

        # Dynamic wait based on progress
        if visible > last_visible:
            time.sleep(1)
            no_change_count = 0
            if scroll_attempts % 5 == 0:
                logging.info(f"Loaded {visible - last_visible} new products (total: {visible})")
            last_visible = visible
        else:
            no_change_count += 1
            time.sleep(scroll_pause_time)
            if no_change_count % 5 == 0:
                logging.info(f"No new products for {no_change_count} attempts (current: {visible})")

        # Aggressive scroll if stuck
        if no_change_count == 5:
            logging.info("Trying aggressive scroll to unstick...")
            try:
                driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight;", product_container)
                time.sleep(1)
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
            except Exception as e:
                logging.warning(f"Aggressive scroll failed: {e}")

        if no_change_count >= max_no_change_loops:
            logging.info(f"No new items loaded after {max_no_change_loops} attempts. Stopping scroll.")
            logging.info(f"Final count: {visible} products loaded out of {total if total else 'unknown'} total")
            break

    if scroll_attempts >= max_scroll_attempts:
        logging.warning(f"Reached maximum scroll attempts ({max_scroll_attempts}). Stopping.")

    logging.info(f"Scrolling complete. Total products loaded: {visible}")

# Extract product links block
def extract_all_product_links(driver, wait_time=20):
    all_links = []
    logging.info("Starting extraction of all product links.")

    try:
        # find main product container
        try:
            # FIXED: Using CSS_SELECTOR instead of CLASS_NAME for compound class
            product_container = WebDriverWait(driver, wait_time).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".nwc-grid-col.nwc-grid-col-xs.nw-listingpage-list"))
            )
            logging.info("Product container found by CSS_SELECTOR")
        except Exception:
            try:
                product_container = WebDriverWait(driver, wait_time).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#root > div > div > div > div.nwc-grid-container.nw-listingpage-container > div > div.nwc-grid-col.nwc-grid-col-xs.nw-listingpage-list"))
                )
                logging.info("Product container found by CSS_SELECTOR (full path)")
            except Exception:
                # attempt XPATH
                product_container = WebDriverWait(driver, wait_time).until(
                    EC.presence_of_element_located((By.XPATH, "/html/body/div[1]/div/div/div/div[3]/div/div[2]"))
                )
                logging.info("Product container found by XPATH")

        # find all product boxes
        try:
            product_cards = product_container.find_elements(By.CLASS_NAME, "nw-productlist-eachproduct")
            logging.info(f"Found {len(product_cards)} product cards by CLASS_NAME")
        except:
            try:
                product_cards = product_container.find_elements(By.CSS_SELECTOR, "div.nw-productlist-eachproduct")
                logging.info(f"Found {len(product_cards)} product cards by CSS_SELECTOR")
            except:
                product_cards = product_container.find_elements(By.XPATH, "//div[contains(@class, 'nw-productlist-eachproduct')]")
                logging.info(f"Found {len(product_cards)} product cards by XPATH")

        # extract href links from each card
        for card in product_cards:
            try:
                try:
                    product_link = card.find_element(By.CSS_SELECTOR, "a.nw-productview.nwc-anchortag").get_attribute("href")
                except:
                    product_link = card.find_element(By.TAG_NAME, "a").get_attribute("href")
            except Exception:
                product_link = None

            if product_link:
                all_links.append(product_link)

        # --- deduplicate and compare counts ---
        total_found = len(all_links)
        unique_links = list(dict.fromkeys(all_links))
        unique_count = len(unique_links)
        duplicate_count = total_found - unique_count

        print("\n--- Extraction Summary ---")
        print(f"Total product cards found: {len(product_cards)}")
        print(f"Total links extracted: {total_found}")
        print(f"Unique links: {unique_count}")
        print(f"Duplicate links: {duplicate_count}")
        print("--------------------------\n")

        logging.info(f"Total product cards found: {len(product_cards)}")
        logging.info(f"Total links extracted: {total_found}")
        logging.info(f"Unique links: {unique_count}")
        logging.info(f"Duplicate links: {duplicate_count}")

        return unique_links

    except Exception as e:
        logging.error(f"Error during product link extraction: {e}")
        return []


# Save links to file
def save_links_to_file(links, product_name, format='json'):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if format == 'json':
        filename = f"product_links_{product_name}_{timestamp}.json"
        data = {
            "product": product_name,
            "timestamp": timestamp,
            "total_links": len(links),
            "links": links
        }
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logging.info(f"Links saved to JSON: {filename}")
        
    elif format == 'txt':
        filename = f"product_links_{product_name}_{timestamp}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"Product: {product_name}\n")
            f.write(f"Total Links: {len(links)}\n")
            f.write(f"Timestamp: {timestamp}\n")
            f.write("="*80 + "\n\n")
            for i, link in enumerate(links, 1):
                f.write(f"{i}. {link}\n")
        logging.info(f"Links saved to TXT: {filename}")
    
    print(f"Saved {len(links)} links to: {filename}")
    return filename


# Load links from existing JSON file
def load_links_from_json():
    """Load product links from an existing JSON file"""
    json_files = [f for f in os.listdir('.') if f.startswith('product_links_') and f.endswith('.json')]
    
    if not json_files:
        print("No JSON files found in the current directory.")
        return None, None
    
    print("\n--- Available JSON Files ---")
    for i, file in enumerate(json_files, 1):
        print(f"{i}. {file}")
    print("----------------------------\n")
    
    while True:
        try:
            choice = int(input("Select a file number: "))
            if 1 <= choice <= len(json_files):
                selected_file = json_files[choice - 1]
                break
            else:
                print(f"Please enter a number between 1 and {len(json_files)}")
        except ValueError:
            print("Please enter a valid number.")
    
    try:
        with open(selected_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        links = data.get('links', [])
        product_name = data.get('product', 'unknown')
        
        print(f"\nLoaded {len(links)} links from {selected_file}")
        logging.info(f"Loaded {len(links)} links from {selected_file}")
        
        return links, product_name
    except Exception as e:
        logging.error(f"Error loading JSON file: {e}")
        print(f"Error loading file: {e}")
        return None, None

# It's good practice to have logging configured, even in a focused block.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


def extract_product_data(driver, url, wait_time=10):
    # Initialize Data Structure 
    product_id = hashlib.md5(url.encode()).hexdigest()
    product_data = {
        "id": product_id,
        "title": None,
        "description": None,
        "link": url,
        "product_category": None,
        "brand": None,
        "material": None,
        "age_group": "Adult", 
        "image_link": None,
        "additional_image_link": [],
        "price": None,
        "sale_price": None,
        "variant_options": [],
        "scraped_at": datetime.now().isoformat()
    }

    try:
        driver.get(url)
        try:
            # Define the correct locator
            title_locator = (By.CSS_SELECTOR, "span.nw-product-title.nw-product-titletxt")
            # Wait for the element to be visible
            title_element = WebDriverWait(driver, 10).until(
                EC.visibility_of_element_located(title_locator)
            )
            # Extract the text and store it
            product_name = title_element.text
            product_data["title"] = product_name
            logging.info(f"Successfully extracted title: {product_name}")
        except Exception as e:
            logging.warning(f"Could not extract title: {e}")
            product_data["title"] = "EXTRACTION FAILED"

        try:
            # Define the locator for the list of product details
            # This CSS selector finds all <li> elements inside the <ul> with the specific class.
            details_locator = (By.CSS_SELECTOR, "ul.nw-pdp-desktopaccordiondetailsul > li")
            # Wait for all the detail elements to be present on the page
            # We use presence_of_all_elements_located because we expect a list.
            detail_elements = WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located(details_locator)
            )
            # Extract the text from each element using a list comprehension
            details_list = [element.text for element in detail_elements]
            # Join the list into a single string with commas
            description_text = ", ".join(details_list)
            # Store the final string in the dictionary
            product_data["description"] = description_text
            logging.info(f"Successfully extracted details: {description_text}")

        except Exception as e:
            logging.error(f"Could not extract product details: {e}")
            product_data["description"] = "EXTRACTION FAILED"

        try:
            # Define the locator for the breadcrumb list items
            # This CSS selector finds all <span> elements with the specific class inside the <ol>.
            category_locator = (By.CSS_SELECTOR, "ol.nw-breadcrumblist-list span.nw-breadcrumb-listitem")
            # Wait for all the category elements to be present
            category_elements = WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located(category_locator)
            )
            # Extract the text from each element
            category_list = [element.text for element in category_elements]
            # Join the list into a single string with ">"
            category_text = " > ".join(category_list)
            # Store the final string in the dictionary
            product_data["product_category"] = category_text
            logging.info(f"Successfully extracted category: {category_text}")
        except Exception as e:
            logging.error(f"Could not extract product category: {e}")
            product_data["product_category"] = "EXTRACTION FAILED"

        try:
            # Define the locator for the brand element
            brand_locator = (By.CSS_SELECTOR, "span.nw-product-brandtxt")
            # Wait for the element to be visible
            brand_element = WebDriverWait(driver, 10).until(
                EC.visibility_of_element_located(brand_locator)
            )
            # Extract the text and store it
            brand_name = brand_element.text
            product_data["brand"] = brand_name
            logging.info(f"Successfully extracted brand: {brand_name}")
        except Exception as e:
            logging.error(f"Could not extract brand: {e}")
            product_data["brand"] = "EXTRACTION FAILED"

        try:
            # Define the locator for all list items in the details section
            details_locator = (By.CSS_SELECTOR, "ul.nw-pdp-desktopaccordiondetailsul > li")
            # Wait for the list items to be present on the page
            detail_elements = WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located(details_locator)
            )
            # Initialize a variable to hold the material text
            material_text = None
            # Loop through the found elements to find the one with '%'
            for element in detail_elements:
                if "%" in element.text:
                    material_text = element.text
                    break # Stop searching once the material is found
            
            # Store the found material information
            if material_text:
                product_data["material"] = material_text
                logging.info(f"Successfully extracted material: {material_text}")
            else:
                logging.warning("No list item with a '%' sign was found for material.")

        except Exception as e:
            logging.error(f"Could not extract material: {e}")
            product_data["material"] = "EXTRACTION FAILED"

        try:
            # Define the locator for all list items in the details section
            details_locator = (By.CSS_SELECTOR, "ul.nw-pdp-desktopaccordiondetailsul > li")
            # Wait for the list items to be present
            detail_elements = WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located(details_locator)
            )
            # Extract the text from all elements into a list
            details_list = [element.text for element in detail_elements]

            # Combine the details into a single lowercase string to check for keywords
            combined_details = " ".join(details_list).lower()

            # Check for keywords to determine the age group
            if "boys" in combined_details or "girls" in combined_details:
                product_data["age_group"] = "kids"
                logging.info("Found 'boys' or 'girls'; setting age_group to 'kids'.")
            elif "men" in combined_details or "women" in combined_details:
                product_data["age_group"] = "Adult"
                logging.info("Found 'mens' or 'womens'; setting age_group to 'Adult'.")
            
        except Exception as e:
            logging.error(f"Could not extract product details or determine age group: {e}")
            product_data["age_group"] = "EXTRACTION FAILED"

        try:
            # A more specific locator that finds the <img> tag inside its container div.
            # This is less likely to grab other unrelated images on the page.
            images_locator = (By.CSS_SELECTOR, "div.nw-thumbnail-imagelazy img.nwc-lazyimg")
            
            # **THE FIX**: Wait for the elements to be PRESENT in the HTML, not necessarily visible.
            image_elements = WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located(images_locator)
            )
            
            # Extract the 'src' URL from each element, filtering out any empty ones
            image_urls = [elem.get_attribute("src") for elem in image_elements if elem.get_attribute("src")]
            
            # Check if any image URLs were found
            if image_urls:
                # Assign the first image URL to the main link
                product_data["image_link"] = image_urls[0]
                logging.info(f"Set main image link to: {image_urls[0]}")
                
                # Assign the rest of the images (if any) to the additional links list
                if len(image_urls) > 1:
                    product_data["additional_image_link"] = image_urls[1:]
                    logging.info(f"Found {len(image_urls[1:])} additional images.")
            else:
                logging.warning(f"No product images were found with the specified locator for {url}")

        except Exception as e:
            logging.error(f"Could not extract image links for {url}: {e}")
            product_data["image_link"] = "EXTRACTION FAILED"
            product_data["additional_image_link"] = []

        try:
            # We will first try to find the separate MRP and selling price (Scenario 1).
            # This is the most specific case, so we check for it first.
            try:
                # Locate the original price (MRP) inside the <del> tag
                mrp_locator = (By.CSS_SELECTOR, "del.nw-priceblock-mrp")
                mrp_element = WebDriverWait(driver, 5).until(
                    EC.visibility_of_element_located(mrp_locator)
                )
                mrp_price = mrp_element.text.strip()
                
                # Locate the discounted selling price inside the <span> tag
                selling_price_locator = (By.CSS_SELECTOR, "span.nw-priceblock-sellingprice")
                selling_price_element = WebDriverWait(driver, 5).until(
                    EC.visibility_of_element_located(selling_price_locator)
                )
                sale_price = selling_price_element.text.strip()

                # Assign to the correct fields for a discounted item
                product_data["price"] = mrp_price
                product_data["sale_price"] = sale_price
                logging.info(f"Found discounted price: MRP='{mrp_price}', Sale Price='{sale_price}'")

            # If the above fails (e.g., no <del> tag is found), it's either a range or a single price.
            except Exception:
                logging.info("Discounted price structure not found. Checking for single price or range...")
                # Now we handle Scenarios 2 and 3, which both use the same primary element.
                selling_price_locator = (By.CSS_SELECTOR, "span.nw-priceblock-sellingprice")
                selling_price_element = WebDriverWait(driver, 10).until(
                    EC.visibility_of_element_located(selling_price_locator)
                )
                price_text = selling_price_element.text.strip()
                
                # Scenario 2: Check if the text contains a hyphen, indicating a price range.
                if "-" in price_text:
                    # Split the string by the hyphen to get the low and high prices
                    price_parts = price_text.split('-')
                    low_price = price_parts[0].strip()
                    high_price = price_parts[1].strip()
                    
                    # For a range, we can assign the high end to 'price' and low end to 'sale_price'
                    product_data["price"] = high_price
                    product_data["sale_price"] = low_price
                    logging.info(f"Found price range: High='{high_price}', Low='{low_price}'")
                    
                # Scenario 3: If no hyphen, it's a single, non-discounted price.
                else:
                    product_data["price"] = price_text
                    product_data["sale_price"] = None # There is no separate sale price
                    logging.info(f"Found single price: '{price_text}'")

        # This final except catches any failure from all the attempts above.
        except Exception as e:
            logging.error(f"Could not extract any price information: {e}")
            product_data["price"] = "EXTRACTION FAILED"
            product_data["sale_price"] = "EXTRACTION FAILED"
        
        try:
            # Initialize lists to hold the raw data
            available_sizes = []
            available_colors = []

            # --- Extract all available sizes ---
            size_locator = (By.CSS_SELECTOR, "div.nw-sizeblock-list button.nw-size-chip")
            size_elements = WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located(size_locator)
            )
            for button in size_elements:
                # The button text contains hidden info; we need to isolate the size number.
                # We split the button's full text and find the part that is a digit.
                parts = button.text.split('\n')
                for part in parts:
                    if part.isdigit():
                        available_sizes.append(part)
                        break # Move to the next button once size is found
            logging.info(f"Found sizes: {available_sizes}")

            # --- Extract all available colors ---
            color_locator = (By.CSS_SELECTOR, "div.nw-color-chips a.nw-color-item")
            color_elements = WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located(color_locator)
            )
            for element in color_elements:
                style = element.get_attribute("style")
                # Use regex to find the background-color value
                match = re.search(r"background-color:\s*(.*?);", style)
                if match:
                    available_colors.append(match.group(1))
            logging.info(f"Found colors: {available_colors}")

            # --- Determine gender from already scraped title ---
            gender = "unisex" # Default value
            title_text = (product_data.get("title") or "").lower()
            if "women" in title_text or "girl" in title_text:
                gender = "female"
            elif "men" in title_text or "boy" in title_text:
                gender = "male"
            logging.info(f"Inferred gender as: {gender}")

            # --- Combine sizes and colors into variant options ---
            # This creates a variant for each combination of size and color.
            variants = []
            # If no colors are found, create variants based on size only
            if not available_colors:
                available_colors.append(None) # Use None as a placeholder color
                
            for color in available_colors:
                for size in available_sizes:
                    variant = {
                        "color": color,
                        "size": size,
                        "size_system": "IN", # Assuming Indian size system
                        "gender": gender,
                        "price": product_data.get("price"), # Reuse previously scraped price
                        "sale_price": product_data.get("sale_price") # Reuse previously scraped sale price
                    }
                    variants.append(variant)
                    
            product_data["variant_options"] = variants
            logging.info(f"Successfully created {len(variants)} variant options.")

        except Exception as e:
            logging.error(f"Could not extract variant options (sizes/colors): {e}")
            product_data["variant_options"] = [] # Ensure it's an empty list on failure

    except Exception as e:
        logging.warning(f"Error extracting from {url}: {e}")
    
    return product_data

# --- Main Execution Block ---
if __name__ == "__main__":
    start_url = "https://www.nnnow.com/"
    
    # Get user input for the search
    product_to_search = input("Enter a product description to search for (e.g., shirts): ")
    try:
        num_to_scrape = int(input("Enter the number of products to scrape (-1 for all available): "))
    except ValueError:
        print("Invalid input. Please enter a number. Exiting.")
        exit()

    driver = get_driver(headless=False)
    
    try:
        # Step 1: Perform the search to get to the results page
        results_page_url = dynamic_input(driver, start_url, product_to_search)
        
        if results_page_url:
            # Step 2: Scroll to load all the necessary products
            scroll_until_all_loaded(driver, max_items=num_to_scrape)
            
            # Step 3: Extract all the product links from the page
            product_links = extract_all_product_links(driver)
            
            if product_links:
                # Step 4: Save the extracted links to a JSON file
                links_filename = save_links_to_file(product_links, product_to_search, format='json')
                print(f"All extracted links have been saved to '{links_filename}'")

                # Step 5: Determine which links to process based on user input
                if num_to_scrape != -1:
                    links_to_process = product_links[:num_to_scrape]
                else:
                    links_to_process = product_links
                
                # Step 6: Loop through the links and extract detailed data
                all_products_data = []
                total_to_process = len(links_to_process)
                print(f"\nStarting data extraction for {total_to_process} products...")

                for i, link in enumerate(links_to_process, 1):
                    print(f"Processing link {i}/{total_to_process}: {link}")
                    data = extract_product_data(driver, link)
                    all_products_data.append(data)
                    time.sleep(1) # Polite pause between requests
                
                # Step 7: Save the final, detailed product data to a new file
                # We need a function to save the final data, let's create it based on your save_links function
                def save_final_data(data_list, search_term):
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"products_data_{search_term.replace(' ', '_')}_{timestamp}.json"
                    output = {
                        "product_search": search_term,
                        "timestamp": timestamp,
                        "total_products": len(data_list),
                        "products": data_list
                    }
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(output, f, indent=4, ensure_ascii=False)
                    print(f"\n✅ Scraping complete! All data saved to '{filename}'")

                save_final_data(all_products_data, product_to_search)

            else:
                print("No product links could be extracted from the page.")
        else:
            print("Failed to get to the search results page. Please check the log file for errors.")

    except Exception as e:
        logging.critical(f"A critical error occurred in the main process: {e}")
    finally:
        print("Closing the browser.")
        driver.quit()