"""
Product parser from Brain.com.ua using Requests and BeautifulSoup4.
Parses iPhone 16 Pro Max from the product page.
"""
import json

import requests
from bs4 import BeautifulSoup
import re

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept-Language': 'uk-UA,uk;q=0.9,en-US;q=0.8,en;q=0.7',
}

url = 'https://brain.com.ua/ukr/Mobilniy_telefon_Apple_iPhone_16_Pro_Max_256GB_Black_Titanium-p1145443.html'

product = {}

r = requests.get(url, headers=headers)
r.encoding = 'utf-8'
soup = BeautifulSoup(r.text, 'html.parser')

try:
    product['full_name'] = soup.find('h1').text.strip()
except:
    product['full_name'] = None

try:
    product['product_code'] = soup.find('span', class_="br-pr-code-val").text.strip()
except:
    product['product_code'] = None

try:
    product['regular_price'] = soup.select_one("div.price-wrapper > span").text.strip()
except:
    product['regular_price'] = None

try:
    product['sale_price'] = soup.select_one("div.price-wrapper > span.red-price").text.strip()
except:
    product['sale_price'] = None

try:
    full_name = product['full_name']
    match = re.search(r"\b\d+(GB|TB)\s+(.+?)\s*\(", full_name)
    product['color'] = match.group(2).strip() if match else None
except:
    product['color'] = None

try:
    product['memory'] = soup.select_one('a[title^="Вбудована пам\'ять"]').text.strip()
except:
    product['memory'] = None

try:
    label = soup.find("span", string="Виробник")
    product['manufacturer'] = label.find_next("span").text.strip()
except:
    product['manufacturer'] = None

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
except:
    product["images"] = None

try:
    reviews_tag = soup.find('a', class_="scroll-to-element brackets-reviews")

    if reviews_tag:
        match = re.search(r'\((\d+)\)', reviews_tag.text)
        product['reviews_count'] = int(match.group(1)) if match else 0
    else:
        product['reviews_count'] = 0
except:
    product['reviews_count'] = None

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
    json.dump(product["characteristics"], open(r"C:\Users\admin\Documents\Project\Braincom_Project\json\characteristics.json", "w", encoding="utf-8"), ensure_ascii=False,
              indent=2)
except:
    product["characteristics"] = {}
    product["characteristics_count"] = 0

try:
    product['screen_diagonal'] = soup.select_one('a[title^="Діагональ екрану"]').text.strip()
except:
    product['screen_diagonal'] = None

try:
    product['screen_resolution'] = soup.select_one('a[title^="Роздільна здатність екрану"]').text.strip()
except:
    product['screen_resolution'] = None
