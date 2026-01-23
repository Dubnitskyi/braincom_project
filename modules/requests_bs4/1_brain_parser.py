"""
Product parser from Brain.com.ua using Requests and BeautifulSoup4.
Parses iPhone 16 Pro Max from the product page.
"""
import json
import sys
import os
import requests
from bs4 import BeautifulSoup
import re

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'braincom_project.settings')

import django
django.setup()

from parser_app.models import Product

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept-Language': 'uk-UA,uk;q=0.9,en-US;q=0.8,en;q=0.7',
}

url = 'https://brain.com.ua/ukr/Mobilniy_telefon_Apple_iPhone_16_Pro_Max_256GB_Black_Titanium-p1145443.html'

print("=" * 60)
print("REQUESTS + BEAUTIFULSOUP PARSER FOR BRAIN.COM.UA")
print("=" * 60)

print("\n🌐 Fetching product page...")
product = {}

r = requests.get(url, headers=headers)
r.encoding = 'utf-8'
soup = BeautifulSoup(r.text, 'html.parser')
print("✅ Page loaded successfully")

print("\n📊 Parsing product data...")

try:
    product['full_name'] = soup.find('h1').text.strip()
    print(f"   • Full name: {product['full_name']}")
except:
    product['full_name'] = None
    print("   • Full name: Not found")

try:
    product['product_code'] = soup.find('span', class_="br-pr-code-val").text.strip()
    print(f"   • Product code: {product['product_code']}")
except:
    product['product_code'] = None
    print("   • Product code: Not found")

try:
    product['regular_price'] = soup.select_one("div.price-wrapper > span").text.strip()
    print(f"   • Regular price: {product['regular_price']}")
except:
    product['regular_price'] = None
    print("   • Regular price: Not found")

try:
    product['sale_price'] = soup.select_one("div.price-wrapper > span.red-price").text.strip()
    print(f"   • Sale price: {product['sale_price']}")
except:
    product['sale_price'] = None
    print("   • Sale price: Not found")

try:
    full_name = product['full_name']
    match = re.search(r"\b\d+(GB|TB)\s+(.+?)\s*\(", full_name)
    product['color'] = match.group(2).strip() if match else None
    print(f"   • Color: {product['color']}")
except:
    product['color'] = None
    print("   • Color: Not found")

try:
    product['memory'] = soup.select_one('a[title^="Вбудована пам\'ять"]').text.strip()
    print(f"   • Memory: {product['memory']}")
except:
    product['memory'] = None
    print("   • Memory: Not found")

try:
    label = soup.find("span", string="Виробник")
    product['manufacturer'] = label.find_next("span").text.strip()
    print(f"   • Manufacturer: {product['manufacturer']}")
except:
    product['manufacturer'] = None
    print("   • Manufacturer: Not found")

print("   • Extracting images...")
try:
    images = []

    for img in soup.find_all("img"):
        src = img.get("src")
        if not src:
            continue
        if "/static/images/prod_img/" not in src:
            continue
        if "no-photo" in src:
            continue
        images.append(src)

    images = list(dict.fromkeys(images))
    product["images"] = images
    print(f"   • Found {len(images)} images")
except:
    product["images"] = []
    print("   • Images: Not found")

try:
    reviews_tag = soup.find('a', class_="scroll-to-element brackets-reviews")

    if reviews_tag:
        match = re.search(r'\((\d+)\)', reviews_tag.text)
        product['reviews_count'] = int(match.group(1)) if match else 0
        print(f"   • Reviews count: {product['reviews_count']}")
    else:
        product['reviews_count'] = 0
        print("   • Reviews count: 0")
except:
    product['reviews_count'] = 0
    print("   • Reviews count: 0")

print("   • Extracting characteristics...")
try:
    characteristics = {}

    chr_wrap = soup.select_one("div.br-pr-chr")

    if chr_wrap:
        groups = chr_wrap.select("div.br-pr-chr-item")

        for group in groups:
            group_name_tag = group.find("h3")
            if not group_name_tag:
                continue

            group_name = group_name_tag.get_text(strip=True)
            characteristics[group_name] = {}

            rows = group.select("div > div")

            for row in rows:
                spans = row.find_all("span", recursive=False)
                if len(spans) != 2:
                    continue

                key = spans[0].get_text(" ", strip=True)
                value = spans[1].get_text(" ", strip=True)

                if key and value:
                    characteristics[group_name][key] = value

    product["characteristics"] = characteristics
    product["characteristics_count"] = sum(len(v) for v in characteristics.values())
    print(f"   • Extracted {product['characteristics_count']} characteristics in {len(characteristics)} groups")

    json_dir = os.path.join(project_root, 'json')
    os.makedirs(json_dir, exist_ok=True)
    json_file = os.path.join(json_dir, 'characteristics_bs4_rqs.json')
    json.dump(product["characteristics"], open(json_file, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(f"✓ JSON saved: {json_file}")

except Exception as e:
    print(f"   • Error extracting characteristics: {e}")
    product["characteristics"] = {}
    product["characteristics_count"] = 0

try:
    product['screen_diagonal'] = soup.select_one('a[title^="Діагональ екрану"]').text.strip()
    print(f"   • Screen diagonal: {product['screen_diagonal']}")
except:
    product['screen_diagonal'] = None
    print("   • Screen diagonal: Not found")

try:
    product['screen_resolution'] = soup.select_one('a[title^="Роздільна здатність екрану"]').text.strip()
    print(f"   • Screen resolution: {product['screen_resolution']}")
except:
    product['screen_resolution'] = None
    print("   • Screen resolution: Not found")

product['source_url'] = url

# Display results in nice format
print("\n" + "=" * 60)
print("PARSING RESULTS")
print("=" * 60)

for key, value in product.items():
    if key == 'images':
        print(f"\n📸 {key.upper()} ({len(value)}):")
        if value:
            for i, img in enumerate(value[:3], 1):
                print(f"   {i}. {img}")
            if len(value) > 3:
                print(f"   ... and {len(value) - 3} more photos")
        else:
            print("   No images found")
    elif key == 'characteristics':
        print(f"\n📋 {key.upper()}: Saved in JSON file ({product['characteristics_count']} characteristics)")
        if product["characteristics"]:
            for group_name, items in product["characteristics"].items():
                print(f"   • {group_name}: {len(items)} items")
    elif key == 'source_url':
        print(f"\n🔗 {key.replace('_', ' ').upper()}:")
        print(f"   {value}")
    else:
        print(f"\n{key.replace('_', ' ').upper()}: {value}")

print("\n" + "=" * 60)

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

        print("\n💾 Saving to PostgreSQL...")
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
                'source_url': url,
            }
        )

        if created:
            print(f"\n✅ Product '{product['product_code']}' ADDED to PostgreSQL")
        else:
            print(f"\n✅ Product '{product['product_code']}' UPDATED in PostgreSQL")

        print(f"📊 Database ID: {prod.id}")

    except Exception as e:
        print(f"\n❌ Error saving to PostgreSQL: {e}")
        import traceback
        traceback.print_exc()
else:
    print("\n❌ Failed to get product code for saving to database")

print("\n" + "=" * 60)
print("🎉 PARSING COMPLETED SUCCESSFULLY!")
print("=" * 60)