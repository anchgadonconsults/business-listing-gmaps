from playwright.sync_api import sync_playwright
from dataclasses import dataclass, asdict, field
import pandas as pd
import argparse
import os


@dataclass
class Business:
    name: str = None
    address: str = None
    website: str = None
    phone_number: str = None
    average_rating: str = None
    review_count: str = None
    average_price: str = None
    hours_1: str = None
    hours_2: str = None
    monday: str = None
    tuesday: str = None
    wednesday: str = None
    thursday: str = None
    friday: str = None
    saturday: str = None
    sunday: str = None


@dataclass
class BusinessList:
    business_list: list[Business] = field(default_factory=list)

    def dataframe(self):
        return pd.DataFrame([asdict(business) for business in self.business_list])

    def save_to_excel(self, filename):
        self.dataframe().to_excel(f'{filename}.xlsx', index=False)

    def save_to_csv(self, filename):
        self.dataframe().to_csv(f'{filename}.csv', index=False)


def get_text(page, selector, timeout=5000):
    try:
        return page.locator(selector).first.inner_text(timeout=timeout)
    except:
        return None


def get_attr(page, selector, attr, timeout=5000):
    try:
        return page.locator(selector).first.get_attribute(attr, timeout=timeout)
    except:
        return None


def get_weekly_hours(page):
    days = {}
    try:
        page.locator('.OMl5r.hH0dDd.jBYmhd').first.click(timeout=5000)
        page.wait_for_timeout(1000)
        for i, day in enumerate(['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'], start=1):
            days[day] = get_text(page, f'.t39EBf.GUrTXd table tbody tr:nth-child({i}) td.mxowUb ul li')
    except:
        for day in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']:
            days[day] = None
    return days


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        page.goto('https://www.google.com/maps', timeout=60000, wait_until='domcontentloaded')

        for label in ['Accept all', 'Agree to all', 'I agree', 'Accept', 'Confirm', 'Allow all']:
            try:
                btn = page.locator(f'button:has-text("{label}")')
                btn.wait_for(timeout=3000)
                btn.click()
                print(f'Dismissed consent popup with: "{label}"')
                break
            except:
                continue

        page.wait_for_timeout(2000)

        search_box = page.locator('form input')
        search_box.wait_for(timeout=30000)
        search_box.click()
        page.wait_for_timeout(500)
        search_box.type(search_for, delay=50)

        page.keyboard.press('Enter')
        page.wait_for_selector('//div[@role="article"]', timeout=30000)

        # Scroll the feed to load all listings
        feed = page.locator('div[role="feed"]')
        prev_count = 0
        while True:
            feed.evaluate('el => el.scrollBy(0, 3000)')
            page.wait_for_timeout(2000)
            current_count = page.locator('//div[@role="article"]').count()
            if current_count == prev_count:
                break
            prev_count = current_count

        # Collect unique listing URLs during scroll phase
        urls = []
        seen_urls = set()
        for article in page.locator('//div[@role="article"]').all():
            try:
                href = article.locator('a').first.get_attribute('href', timeout=2000)
                if href and href not in seen_urls:
                    seen_urls.add(href)
                    urls.append(href)
            except:
                pass

        total = len(urls)
        print(f'Found {total} unique listings — starting scrape...')

        business_list = BusinessList()
        seen_names = set()

        for i, url in enumerate(urls):
            page.goto(url, wait_until='domcontentloaded', timeout=30000)
            page.wait_for_timeout(2000)

            name = get_text(page, 'h1.DUwDvf') or get_text(page, 'h1[class*="fontHeadlineLarge"]', timeout=3000)

            if name in seen_names:
                print(f'[{i + 1}/{total}] Duplicate skipped: {name}')
                continue
            if name:
                seen_names.add(name)

            weekly = get_weekly_hours(page)

            business = Business(
                name=name,
                address=get_text(page, 'button[data-item-id="address"] .fontBodyMedium'),
                phone_number=get_text(page, 'button[data-item-id*="phone"] .fontBodyMedium'),
                website=get_attr(page, 'a[data-item-id="authority"]', 'href'),
                average_rating=get_text(page, '.F7nice span:nth-child(1) span:nth-child(1)'),
                review_count=(lambda r: r.strip('()') if r else None)(get_text(page, '.F7nice span:nth-child(2) span span')),
                average_price=get_text(page, '.MNVeJb.eXOdV.eF9eN.PnPrlf'),
                hours_1=get_text(page, '.MkV9 span.ZDu9vd span span:nth-child(1)'),
                hours_2=get_text(page, '.MkV9 span.ZDu9vd span span:nth-child(2)'),
                **weekly,
            )

            print(f'[{i + 1}/{total}] Scraped: {business.name} | {business.address} | {business.website} | {business.phone_number} | {business.average_rating} | {business.review_count} | {business.average_price} | {business.hours_1} | {business.hours_2}')
            business_list.business_list.append(business)

        os.makedirs('data', exist_ok=True)
        filename = os.path.join('data', search_for.strip().lower().replace(' ', '_'))
        business_list.save_to_excel(filename)
        business_list.save_to_csv(filename)

        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-s", "--search", type=str)
    parser.add_argument("-l", "--location", type=str)
    args = parser.parse_args()

    search_for = f'{args.search} in {args.location}' if args.location and args.search else 'Coffee shop in Davao City'

    main()
