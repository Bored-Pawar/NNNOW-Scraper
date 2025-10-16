
# Product Scraper System

## **Overview**

This project is an advanced Selenium-based web scraper designed to extract structured product data efficiently and reliably.
Unlike the traditional approach where each product is scraped immediately after discovery, this scraper uses a **two-phase system**:

1. **Link Collection Phase** – Collects all product URLs and saves them in a JSON file.
2. **Data Extraction Phase** – Visits each stored link individually to extract detailed product information.

This approach minimizes duplication issues, improves recovery from network interruptions, and allows controlled testing or incremental scraping runs.

---

## **Libraries Used**

### **1. Selenium**

Used for browser automation — it handles actions like page scrolling, clicking, and dynamically loading elements. It forms the foundation of this scraper.

### **2. Time**

Used to pause between scrolls or retries. Prevents race conditions when pages take longer to load.

### **3. Logging**

Replaces print statements with a structured logging system (`scraper.log`). Every significant event, error, or warning is logged with a timestamp — making debugging and runtime analysis much easier.

### **4. re (Regular Expressions)**

Used for extracting structured information (like numbers, prices, and color codes) from unstructured text.

### **5. JSON**

Handles saving and loading of data.

* During link collection, it stores all discovered URLs.
* During extraction, it loads those URLs and stores the final structured product data.

### **6. OS**

Used for interacting with the file system — mainly for listing JSON files, checking if previously saved link data exists, or managing output paths.

### **7. hashlib**

Generates a **unique ID** for each product using the MD5 hash of its URL. This prevents duplication and ensures consistent identification between sessions.

### **8. datetime**

Used to record timestamps for product entries (`scraped_at`) and for generating unique file names.

---

## **Project Structure**

```
scraper/
│
├── scraper.py                # Main scraper script
├── links.json                # Stored product links (Phase 1 output)
├── products_data_*.json      # Scraped product data (Phase 2 output)
├── scraper.log               # Log file with runtime and debug info
└── README.md                 # Documentation
```

---

## **Data Schema**

Each product is stored as a dictionary:

```python
{
    "id": "HASH OF PRODUCT URL",
    "title": None,
    "description": None,
    "link": "PRODUCT PAGE URL",
    "product_category": None,
    "brand": None,
    "material": None,
    "age_group": "Adult",
    "image_link": None,
    "additional_image_link": [],
    "price": None,
    "sale_price": None,
    "variant_options": [],
    "scraped_at": "2025-10-16T00:00:00"
}
```

---

## **Workflow**

### **1. Link Collection Phase**

The script opens the website, continuously scrolls until all product tiles are loaded, and extracts their URLs.
Collected URLs are saved in a JSON file to avoid repetition in future runs.

### **2. Data Extraction Phase**

You can choose to:

* Extract from **existing JSON** of product links, or
* Perform a **fresh scrape** of new links.

Each product page is visited, and the required details are parsed into a structured dictionary.

---

## **Robustness and Reliability**

This scraper includes several mechanisms to ensure stable performance:

### **1. Smart Scrolling Logic**

Instead of relying on arbitrary scroll counts, the script monitors visible product tiles to determine when all items have been loaded.

### **2. Fallback Systems**

If the normal product container count fails, it uses a fallback CSS selector to estimate visible product tiles.

### **3. Retry and Delay Mechanisms**

In case of temporary loading or connection issues, the scraper waits and retries gracefully instead of crashing.

### **4. JSON-Based Intermediate Storage**

By saving URLs first, even if the data extraction process stops midway, you can resume without reloading the entire site.

### **5. Logging for Debugging**

Every major event is logged — including scroll progress, warnings, skipped URLs, and extraction results.
This replaces `print()` statements and makes it easy to track exactly where issues occur during execution.

---

## **Problems Encountered & Solutions**

**1. Duplicate Entries**
When the scraper navigated back and forth between pages, it caused duplicate products to be stored.
**Solution:** Implemented a two-phase scraping approach where product links are first collected and saved in a JSON file, and then detailed scraping is done using that file. This completely eliminated duplication.

**2. Network/Timeout Issues**
At times, pages failed to load all products or certain dynamic elements due to network delays or slow rendering.
**Solution:** Added `WebDriverWait` conditions and retry delays to ensure that each section of the page loads properly before continuing.

**3. Dynamic Product Counts**
Some websites didn’t provide an accurate total product count, leading to incomplete scrolling and missed items.
**Solution:** Introduced a fallback mechanism that uses actual product element counts on the page to detect when scrolling is complete.

**4. Debugging Complexity**
Using print statements for debugging became messy and hard to track during long scraping sessions.
**Solution:** Replaced prints with a structured logging system that includes timestamps, log levels, and file output, making it much easier to trace execution flow and identify issues.

---

## **Key Design Decisions**

* **Two-Phase Architecture:**
  Makes testing and debugging modular, improves data reliability, and minimizes duplication.

* **Hash-Based IDs:**
  Ensures consistent product identification and helps track previously scraped items.

* **Structured Logging:**
  Provides complete traceability and reduces noise during large-scale runs.

* **Dynamic Control:**
  User can choose between fresh scraping or extracting from existing JSON files.

---

## **Output**

The final result is a JSON file containing a list of product dictionaries — ready for further analysis, database import, or machine learning pipelines.
