import asyncio
import json
import os
import re
import sys

from playwright.async_api import async_playwright
from asgiref.sync import sync_to_async  # Додаємо імпорт

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, project_root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'braincom_project.settings')

import django

django.setup()

from parser_app.models import Product

SEARCH_QUERY = "Apple iPhone 15 128GB Black"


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


@sync_to_async
def save_to_database(product_data):
    try:
        # Use clean_price function inside sync context
        def clean_price_sync(price_str):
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
            product_code=product_data['product_code'],
            defaults={
                'full_name': product_data['full_name'],
                'color': product_data['color'],
                'memory': product_data['memory'],
                'manufacturer': product_data['manufacturer'],
                'regular_price': clean_price_sync(product_data['regular_price']),
                'sale_price': clean_price_sync(product_data['sale_price']),
                'images_urls': json.dumps(product_data['images'], ensure_ascii=False) if product_data[
                    'images'] else '[]',
                'reviews_count': product_data['reviews_count'],
                'screen_diagonal': product_data['screen_diagonal'],
                'screen_resolution': product_data['screen_resolution'],
                'characteristics': json.dumps(product_data['characteristics'], ensure_ascii=False),
                'source_url': product_data['source_url'],
            }
        )

        return prod, created
    except Exception as e:
        raise e


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=[
                "--start-maximized",
                "--disable-features=Translate",
                "--disable-infobars",
                "--lang=uk-UA"
            ]
        )

        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="uk-UA"
        )

        page = await context.new_page()
        page.set_default_timeout(30000)

        print("=" * 60)
        print("PLAYWRIGHT PARSER FOR BRAIN.COM.UA")
        print("=" * 60)

        print("\n🔍 Opening main page...")
        await page.goto("https://brain.com.ua/ukr/", wait_until="domcontentloaded")

        # accept cookies
        try:
            await page.click("//button[contains(text(),'Прийняти')]", timeout=3000)
            print("✅ Cookies accepted")
        except:
            print("ℹ️ No cookie banner found")

        # --- SEARCH ---
        print("\n🔍 Searching for product...")

        search_input = await page.wait_for_selector(
            "input.quick-search-input",
            state="attached"
        )

        submit_btn = await page.wait_for_selector(
            "input[type='submit']",
            state="attached"
        )

        await page.evaluate(
            """
            ({input, value}) => {
                input.value = value;
                input.dispatchEvent(new Event('input', {bubbles:true}));
            }
            """,
            {"input": search_input, "value": SEARCH_QUERY}
        )

        await page.wait_for_selector(
            "div.qsr-products-list a.qsr-item",
            state="attached"
        )
        print("✅ Search results loaded")

        await page.evaluate("""
        () => {
            const first = document.querySelector(
                '.qsr-products-list a.qsr-item'
            );
            if (first) {
                first.click();
            } else {
                throw 'First product not found';
            }
        }
        """)
        print("✅ Navigated to product page")

        # --- PRODUCT PAGE ---
        await page.wait_for_selector(
            "h1.main-title",
            state="attached",
            timeout=10000
        )

        product = {}

        async def safe_text(selector, is_xpath=False):
            try:
                if is_xpath:
                    element = await page.wait_for_selector(selector, timeout=3000, state="attached")
                else:
                    element = await page.wait_for_selector(selector, timeout=3000, state="attached")
                text = await element.text_content()
                return text.strip() if text else None
            except:
                return None

        print("\n📊 Parsing product data...")

        # 1. Full product name
        product["full_name"] = await safe_text("h1.main-title")
        print(f"   • Full name: {product['full_name']}")

        # 2. Product code
        product["product_code"] = await safe_text("span.br-pr-code-val")
        print(f"   • Product code: {product['product_code']}")

        # 3. Regular price
        product["regular_price"] = await safe_text("div.br-pr-op span")
        print(f"   • Regular price: {product['regular_price']}")

        # 4. Sale price
        product["sale_price"] = await safe_text(
            "//div[contains(@class,'br-pr-np')]//span[contains(@class,'red-price')]",
            is_xpath=True
        )
        print(f"   • Sale price: {product['sale_price']}")

        # 5. Color
        product["color"] = await safe_text("//span[text()='Колір']/following-sibling::span/a", is_xpath=True)
        print(f"   • Color: {product['color']}")

        # 6. Memory
        product["memory"] = await safe_text("//span[contains(text(),'Вбудована')]/following-sibling::span/a",
                                            is_xpath=True)
        print(f"   • Memory: {product['memory']}")

        # 7. Manufacturer
        product["manufacturer"] = await safe_text(
            "//span[contains(normalize-space(.),'Виробник')]/following-sibling::span",
            is_xpath=True
        )
        print(f"   • Manufacturer: {product['manufacturer']}")

        # 8. Screen diagonal
        product["screen_diagonal"] = await safe_text(
            "//span[contains(normalize-space(.),'Діагональ екрану')]/following-sibling::span/a",
            is_xpath=True
        )
        print(f"   • Screen diagonal: {product['screen_diagonal']}")

        # 9. Screen resolution
        product["screen_resolution"] = await safe_text(
            "//span[contains(normalize-space(.),'Роздільна здатність екрану')]/following-sibling::span/a",
            is_xpath=True
        )
        print(f"   • Screen resolution: {product['screen_resolution']}")

        # 10. Product page URL
        product["source_url"] = page.url
        print(f"   • Source URL: {product['source_url']}")

        # 11. Reviews count
        try:
            reviews_element = await page.wait_for_selector("a.brackets-reviews", timeout=3000, state="attached")
            reviews_text = await reviews_element.text_content()
            match = re.search(r"\((\d+)\)", reviews_text)
            product["reviews_count"] = int(match.group(1)) if match else 0
            print(f"   • Reviews count: {product['reviews_count']}")
        except:
            product["reviews_count"] = 0
            print(f"   • Reviews count: 0")

        # 12. Images
        print("   • Extracting images...")
        images = await page.evaluate("""
        () => {
            const imgs = Array.from(
                document.querySelectorAll("img[src*='/static/images/prod_img/']")
            )
            .map(img => img.src)
            .filter(src => src && !src.includes('no-photo'));

            return [...new Set(imgs)];
        }
        """)
        product["images"] = images
        print(f"   • Found {len(images)} images")

        # 13. Characteristics
        print("   • Extracting characteristics...")
        characteristics = {}
        try:
            try:
                show_all_button = await page.wait_for_selector(
                    "//button[contains(@class, 'br-prs-button') and contains(., 'Всі характеристики')]",
                    timeout=3000
                )
                await show_all_button.click()
                await page.wait_for_timeout(1000)
                print("   • Clicked 'All characteristics' button")
            except:
                print("   • Characteristics already visible or button not found")

            groups = page.locator("div.br-pr-chr-item")
            groups_count = await groups.count()

            if groups_count > 0:
                for i in range(groups_count):
                    group = groups.nth(i)
                    title_element = group.locator("h3").first

                    if await title_element.count() > 0:
                        title = await title_element.text_content()
                        if title:
                            title = title.strip()
                            characteristics[title] = {}

                            rows = group.locator("div > div")
                            rows_count = await rows.count()

                            for j in range(rows_count):
                                row = rows.nth(j)
                                spans = row.locator("span")

                                if await spans.count() >= 2:
                                    key = await spans.nth(0).text_content()
                                    val = await spans.nth(1).text_content()

                                    if key and val:
                                        characteristics[title][key.strip()] = val.strip()
        except Exception as e:
            print(f"   • Error extracting characteristics: {e}")

        product["characteristics"] = characteristics
        product["characteristics_count"] = sum(len(v) for v in characteristics.values())
        print(f"   • Extracted {product['characteristics_count']} characteristics in {len(characteristics)} groups")

        json_dir = os.path.join(project_root, 'json')
        os.makedirs(json_dir, exist_ok=True)
        json_file = os.path.join(json_dir, 'characteristics_playwright.json')

        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(characteristics, f, ensure_ascii=False, indent=2)
        print(f"✓ JSON saved: {json_file}")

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
                if characteristics:
                    for group_name, items in characteristics.items():
                        print(f"   • {group_name}: {len(items)} items")
            elif key == 'source_url':
                print(f"\n🔗 {key.replace('_', ' ').upper()}:")
                print(f"   {value}")
            else:
                print(f"\n{key.replace('_', ' ').upper()}: {value}")

        print("\n" + "=" * 60)

        # Save to PostgreSQL using sync_to_async
        if product['product_code']:
            try:
                print("\n💾 Saving to PostgreSQL...")
                prod, created = await save_to_database(product)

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

        await browser.close()
        print("\n" + "=" * 60)
        print("🎉 PARSING COMPLETED SUCCESSFULLY!")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())