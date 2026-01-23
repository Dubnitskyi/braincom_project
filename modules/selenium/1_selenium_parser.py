"""
Selenium parser for Brain.com.ua with PostgreSQL integration
"""
import re
import sys
import os
import time
import json

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service


current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'braincom_project.settings')

import django
django.setup()

from parser_app.models import Product

# Chrome settings
chrome_options = Options()
chrome_options.add_argument("--start-maximized")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# Path to chromedriver
service = Service(r"C:\Users\admin\Documents\chromedriver-win64\chromedriver.exe")
driver = webdriver.Chrome(service=service, options=chrome_options)

# Dictionary for storing product data
product = {}

try:
    # Load main page
    driver.get("https://brain.com.ua/ukr/")
    time.sleep(5)
    wait = WebDriverWait(driver, 10)

    # Search for product
    search = wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//input[contains(@class,'quick-search-input')][last()]")
        )
    )

    driver.execute_script("""
        const input = arguments[0];
        input.value = 'Apple iPhone 15 128GB Black';
        input.dispatchEvent(new Event('input', { bubbles: true }));
        input.dispatchEvent(new Event('change', { bubbles: true }));
        input.dispatchEvent(new KeyboardEvent('keydown', { bubbles: true, key: 'Enter', code: 'Enter' }));
        input.dispatchEvent(new KeyboardEvent('keyup', { bubbles: true, key: 'Enter', code: 'Enter' }));
    """, search)

    # Go to product page
    first_item = wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//div[contains(@class, 'qsr-products-list')]/a[1]")
        )
    )
    first_item.click()

    # Wait for product page to load
    time.sleep(3)

    # Parse data
    # 1. Full product name
    try:
        product['full_name'] = driver.find_element(By.XPATH, "//h1[contains(@class, 'desktop-only-title')]").text
    except:
        product['full_name'] = None

    # 2. Product code
    try:
        product['product_code'] = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[@class='br-pr-code-val']")
            )
        ).get_attribute("textContent").strip()
    except:
        product['product_code'] = None

    # 3. Regular price
    try:
        product['regular_price'] = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[contains(@class,'br-pr-op')]//div[contains(@class,'price-wrapper')]/span[1]")
            )
        ).get_attribute("textContent").strip()
    except:
        product['regular_price'] = None

    # 4. Sale price
    try:
        product['sale_price'] = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[contains(@class,'br-pr-np')]//span[contains(@class,'red-price')]")
            )
        ).get_attribute("textContent").strip()
    except:
        product['sale_price'] = None

    # 5. Color
    try:
        product['color'] = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[normalize-space(.)='Колір']/following-sibling::span/a[normalize-space()]")
            )
        ).get_attribute("textContent").strip()
    except:
        product['color'] = None

    # 6. Memory
    try:
        product['memory'] = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[contains(normalize-space(.),'Вбудована пам')]/following-sibling::span/a")
            )
        ).get_attribute("textContent").strip()
    except:
        product['memory'] = None

    # 7. Manufacturer
    try:
        product['manufacturer'] = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[contains(normalize-space(.),'Виробник')]/following-sibling::span")
            )
        ).get_attribute("textContent").strip()
    except:
        product['manufacturer'] = None

    # 8. Images
    try:
        images = []
        imgs = driver.find_elements(By.XPATH, "//img[contains(@src,'/static/images/prod_img/')]")

        for img in imgs:
            src = img.get_attribute("src")
            if src and "no-photo" not in src:
                images.append(src)

        product['images'] = list(dict.fromkeys(images))
    except:
        product['images'] = []

    # 9. Reviews count
    try:
        reviews_tag = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//a[contains(@class, 'scroll-to-element') and contains(@class, 'brackets-reviews')]")
            )
        )
        reviews_text = reviews_tag.get_attribute("textContent").strip()
        match = re.search(r'\((\d+)\)', reviews_text)
        product['reviews_count'] = int(match.group(1)) if match else 0
    except:
        product['reviews_count'] = 0

    # 10. Screen diagonal
    try:
        product['screen_diagonal'] = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[contains(normalize-space(.),'Діагональ екрану')]/following-sibling::span/a")
            )
        ).get_attribute("textContent").strip()
    except:
        product['screen_diagonal'] = None

    # 11. Screen resolution
    try:
        product['screen_resolution'] = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[contains(normalize-space(.),'Роздільна здатність екрану')]/following-sibling::span/a")
            )
        ).get_attribute("textContent").strip()
    except:
        product['screen_resolution'] = None

    # 12. Characteristics
    try:
        # Click "All characteristics" button
        show_all_button = driver.find_element(
            By.XPATH,
            "//button[contains(@class, 'br-prs-button') and contains(., 'Всі характеристики')]"
        )
        driver.execute_script("arguments[0].scrollIntoView(true);", show_all_button)
        time.sleep(1)
        driver.execute_script("arguments[0].click();", show_all_button)
        time.sleep(2)  # Wait for all characteristics to load

        characteristics = {}
        chr_wrap = driver.find_element(By.CSS_SELECTOR, "div.br-pr-chr")

        if chr_wrap:
            groups = chr_wrap.find_elements(By.CSS_SELECTOR, "div.br-pr-chr-item")

            for group in groups:
                group_name_tags = group.find_elements(By.TAG_NAME, "h3")
                if not group_name_tags:
                    continue

                group_name = group_name_tags[0].text.strip()
                characteristics[group_name] = {}

                rows = group.find_elements(By.CSS_SELECTOR, "div > div")

                for row in rows:
                    spans = row.find_elements(By.TAG_NAME, "span")
                    if len(spans) < 2:
                        continue

                    key = spans[0].text.strip()
                    value = spans[1].text.strip()

                    if key and value:
                        characteristics[group_name][key] = value

        product['characteristics'] = characteristics
        product['characteristics_count'] = sum(len(v) for v in characteristics.values())

        # Save characteristics to JSON
        json_dir = os.path.join(project_root, 'json')
        os.makedirs(json_dir, exist_ok=True)
        json_file = os.path.join(json_dir, 'characteristics_selenium.json')

        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(characteristics, f, ensure_ascii=False, indent=2)

        print(f"✓ JSON saved: {json_file}")

    except Exception as e:
        print(f"Error processing characteristics: {e}")
        product['characteristics'] = {}
        product['characteristics_count'] = 0

    # Product page URL
    product['source_url'] = driver.current_url

    # Display results
    print("\n" + "="*60)
    print("PARSING RESULTS")
    print("="*60)

    for key, value in product.items():
        if key == 'images':
            print(f"{key}  {len(value)}:")
            for i, img in enumerate(value[:3], 1):
                print(f"  {i}. {img}")
            if len(value) > 3:
                print(f"  ... and {len(value)-3} more photos")
        elif key == 'characteristics':
            print(f"{key}: Saved in JSON file ({product['characteristics_count']} characteristics)")
        else:
            print(f"{key}: {value}")

    print("="*60)

    # Save to PostgreSQL
    if product['product_code']:
        try:
            def clean_price(price_str):
                if not price_str or price_str == 'None':
                    return None
                try:
                    price_str = str(price_str)
                    for symbol in ['₴', 'грн', 'UAH', '$', '€', ' ', ',', '\xa0']:
                        price_str = price_str.replace(symbol, '')
                    price_str = price_str.replace(',', '.')
                    cleaned = re.sub(r'[^\d\.]', '', price_str)
                    return float(cleaned) if cleaned else None
                except Exception as e:
                    print(f"⚠️ Price cleaning error '{price_str}': {e}")
                    return None

            prod, created = Product.objects.update_or_create(
                product_code=product['product_code'],
                defaults={
                    'full_name': product['full_name'],
                    'color': product['color'],
                    'memory': product['memory'],
                    'manufacturer': product['manufacturer'],
                    'regular_price': clean_price(product['regular_price']),
                    'sale_price': clean_price(product['sale_price']),
                    'images_urls': json.dumps(product['images'], ensure_ascii=False) if product['images'] else '[]',
                    'reviews_count': product['reviews_count'],
                    'screen_diagonal': product['screen_diagonal'],
                    'screen_resolution': product['screen_resolution'],
                    'characteristics': json.dumps(product['characteristics'], ensure_ascii=False),
                    'source_url': product['source_url'],
                }
            )

            if created:
                print(f"✅ Product '{product['product_code']}' added to PostgreSQL")
            else:
                print(f"✅ Product '{product['product_code']}' updated in PostgreSQL")

        except Exception as e:
            print(f"Error saving to PostgreSQL: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("Failed to get product code for saving to database")

except Exception as e:
    print(f"General parsing error: {e}")
    import traceback
    traceback.print_exc()

finally:
    # Close browser
    time.sleep(2)
    driver.quit()
    print("\nBrowser closed")