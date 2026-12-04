import csv
from seleniumbase import SB
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

URL = "https://www.amazon.com/s?k=laptops"
OUTPUT_FILE = "amazon_laptops.csv"
SELECTOR = 'div[data-component-type="s-search-result"][data-asin]'


def get_text(element, selector):
    """Use textContent so visually hidden elements (price, rating) work."""
    try:
        node = element.find_element(By.CSS_SELECTOR, selector)
        text = node.get_attribute("textContent")
        return text.strip() if text else None
    except Exception:
        return None


def get_attribute(element, selector, attribute):
    try:
        return element.find_element(
            By.CSS_SELECTOR, selector
        ).get_attribute(attribute)
    except Exception:
        return None


def is_blocked(driver):
    title = driver.title.lower()
    try:
        body = driver.find_element(By.TAG_NAME, "body").text.lower()
    except Exception:
        body = ""
    return (
        "robot check" in title
        or "captcha" in title
        or "enter the characters you see" in body
        or "not a robot" in body
    )


with SB(headless=False) as sb:
    sb.open(URL)
    driver = sb.driver

    try:
        WebDriverWait(driver, 20).until(
            lambda d: d.find_elements(By.CSS_SELECTOR, SELECTOR)
        )
    except Exception:
        if is_blocked(driver):
            print("Amazon presented an access verification page. Stopping.")
        else:
            print("Product listings were not found.")
        print("Page title:", driver.title)
        raise SystemExit

    if is_blocked(driver):
        print("Amazon presented an access verification page. Stopping.")
        raise SystemExit

    products = []
    seen = set()

    cards = driver.find_elements(By.CSS_SELECTOR, SELECTOR)
    print("Total product containers:", len(cards))

    for card in cards:
        asin = card.get_attribute("data-asin")
        if not asin or asin in seen:
            continue
        seen.add(asin)

        title = get_text(card, "h2 span")
        price = get_text(card, ".a-price .a-offscreen")
        rating = get_text(card, ".a-icon-alt")
        reviews = get_text(card, ".s-underline-text")
        image_url = get_attribute(card, "img.s-image", "src")

        sponsored = "Sponsored" in (card.get_attribute("textContent") or "")

        products.append({
            "ASIN": asin,
            "Title": title,
            "Price": price,
            "Rating": rating,
            "Reviews": reviews,
            "Image URL": image_url,
            "Product URL": f"https://www.amazon.com/dp/{asin}",
            "Sponsored": sponsored,
        })

    if products:
        with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=products[0].keys())
            writer.writeheader()
            writer.writerows(products)
        print("\nScraping completed!")
        print("Products extracted:", len(products))
        print("Saved to:", OUTPUT_FILE)
    else:
        print("No product data was extracted.")