import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Set

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


DEFAULT_WAIT_SECONDS = 20
REVIEW_SELECTORS = (
    "[data-testid='review-card']",
    "[data-testid='review']",
    "[aria-label='Tarjeta del comentario']",
    "div.review_list_new_item_block",
)


@dataclass
class Review:
    name: str
    country: str
    stay_room: str
    stay_nights: str
    stay_date: str
    stay_type: str
    review_date: str
    title: str
    score: str
    positive: str
    negative: str


class BookingReviewScraper:
    def __init__(self, url: str, headless: bool = True, wait_seconds: int = DEFAULT_WAIT_SECONDS) -> None:
        self.url = url
        self.headless = headless
        self.wait_seconds = wait_seconds
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
        self.reviews: List[Review] = []

    # --------------------------------------------------------------------- #
    # Life cycle helpers
    # --------------------------------------------------------------------- #
    def start(self) -> None:
        options = Options()
        if self.headless:
            options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")

        self.driver = webdriver.Chrome(options=options)
        self.driver.get(self.url)
        self.wait = WebDriverWait(self.driver, self.wait_seconds)

    def stop(self) -> None:
        if self.driver:
            self.driver.quit()
            self.driver = None
            self.wait = None

    # --------------------------------------------------------------------- #
    # Public API
    # --------------------------------------------------------------------- #
    def scrape(self, limit: int = 100) -> List[Review]:
        if limit <= 0:
            return []

        try:
            self.start()
            assert self.driver and self.wait

            self._accept_cookies()
            self._open_reviews_modal()

            seen: Set[str] = set()
            while len(self.reviews) < limit:
                cards = self._current_review_cards()
                if not cards:
                    break

                for card in cards:
                    review = self._parse_review_card(card)
                    fingerprint = self._fingerprint(review)
                    if fingerprint in seen:
                        continue
                    seen.add(fingerprint)
                    self.reviews.append(review)
                    if len(self.reviews) >= limit:
                        break

                if len(self.reviews) >= limit:
                    break

                if not self._go_to_next_page():
                    break

            return self.reviews

        finally:
            self.stop()

    def save_to_excel(self, path: str) -> None:
        if not self.reviews:
            print("Sin datos para guardar.")
            return

        df = pd.DataFrame([asdict(r) for r in self.reviews])
        df.to_excel(path, index=False)
        print(f"{len(df)} registros guardados en {path}")

    # --------------------------------------------------------------------- #
    # Internal helpers
    # --------------------------------------------------------------------- #
    def _accept_cookies(self) -> None:
        if not self.driver:
            return

        selectors = [
            "button[data-testid='accept-cookies-button']",
            "button[data-testid='uc-all-accept-button']",
            "button[aria-label='Aceptar cookies']",
            "#onetrust-accept-btn-handler",
        ]
        for selector in selectors:
            try:
                button = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                button.click()
                break
            except TimeoutException:
                continue
            except WebDriverException:
                break

    def _open_reviews_modal(self) -> None:
        if not (self.driver and self.wait):
            return

        css_triggers = [
            "[data-testid='fr-read-all-reviews']",
            "[data-testid='Property-Header-Nav-Tab-Trigger-reviews']",
            "a[data-target*='reviews']",
        ]

        for selector in css_triggers:
            try:
                button = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                time.sleep(0.3)
                button.click()
                break
            except TimeoutException:
                continue
            except WebDriverException:
                continue

        if self.driver and self.wait:
            xpath_triggers = [
                "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'comentarios')]",
                "//a[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'comentarios')]",
            ]
            for xpath in xpath_triggers:
                try:
                    button = self.wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                    time.sleep(0.3)
                    button.click()
                    break
                except TimeoutException:
                    continue
                except WebDriverException:
                    continue

        self._wait_for_reviews_container()

    def _wait_for_reviews_container(self) -> Optional[WebElement]:
        if not self.wait:
            return None

        selectors = [
            "[data-testid='review-cards']",
            "[data-testid='review-list-container']",
            "#review_list_page_container",
            "div.bui-modal__body",
        ]
        for selector in selectors:
            try:
                container = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                return container
            except TimeoutException:
                continue
        return None

    def _current_review_cards(self) -> List[WebElement]:
        if not self.driver:
            return []

        container = self._wait_for_reviews_container() or self.driver
        cards: List[WebElement] = []
        for selector in REVIEW_SELECTORS:
            try:
                cards.extend(container.find_elements(By.CSS_SELECTOR, selector))
            except WebDriverException:
                continue

        unique: List[WebElement] = []
        seen_ids: Set[int] = set()
        for card in cards:
            key = id(card)
            if key in seen_ids:
                continue
            try:
                texto = card.text.strip()
            except StaleElementReferenceException:
                continue
            if not texto:
                continue
            seen_ids.add(key)
            unique.append(card)
        return unique

    def _parse_review_card(self, card: WebElement) -> Review:
        def text(selector: str, default: str = "") -> str:
            try:
                return card.find_element(By.CSS_SELECTOR, selector).text.strip()
            except NoSuchElementException:
                return default

        positive = text("[data-testid='review-positive-text']")
        negative = text("[data-testid='review-negative-text']")
        return Review(
            name=text("[data-testid='review-avatar'] .b08850ce41"),
            country=text("[data-testid='review-avatar'] .d838fb5f41"),
            stay_room=text("[data-testid='review-room-name']"),
            stay_nights=text("[data-testid='review-num-nights']"),
            stay_date=text("[data-testid='review-stay-date']"),
            stay_type=text("[data-testid='review-traveler-type']"),
            review_date=text("[data-testid='review-date']").replace("Fecha del comentario:", "").strip(),
            title=text("[data-testid='review-title']"),
            score=text("[data-testid='review-score'] [aria-hidden='true']") or text("[data-testid='review-score']"),
            positive=positive,
            negative=negative,
        )

    def _fingerprint(self, review: Review) -> str:
        parts = [
            review.name.strip().lower(),
            review.review_date.strip().lower(),
            review.title.strip().lower(),
            review.positive.strip().lower(),
            review.negative.strip().lower(),
        ]
        return "||".join(parts)

    def _go_to_next_page(self) -> bool:
        if not (self.driver and self.wait):
            return False

        script = """
        const roots = [
            document.querySelector('[data-testid=\"review-cards\"]'),
            document.querySelector('[data-testid=\"review-list-container\"]'),
            document.querySelector('#review_list_page_container'),
            document.querySelector('div.bui-modal__body'),
            document.body
        ].filter(Boolean);

        const normalize = value => (value || '').toLowerCase().trim();
        const isActive = btn => btn && !btn.disabled && !btn.hasAttribute('disabled') && normalize(btn.getAttribute('aria-disabled')) !== 'true';

        for (const root of roots) {
            const buttons = Array.from(root.querySelectorAll('button')).filter(isActive);
            if (!buttons.length) continue;

            const currentIndex = buttons.findIndex(btn => normalize(btn.getAttribute('aria-current')) === 'page');
            if (currentIndex >= 0) {
                for (let i = currentIndex + 1; i < buttons.length; i += 1) {
                    const candidate = buttons[i];
                    const label = normalize(candidate.getAttribute('aria-label'));
                    const text = normalize(candidate.textContent);
                    if (/\\d+/.test(label) || /\\d+/.test(text)) {
                        return candidate;
                    }
                }
            }

            const nextButton = buttons.find(btn => {
                const label = normalize(btn.getAttribute('aria-label'));
                const text = normalize(btn.textContent);
                return label.includes('siguiente') || text.includes('siguiente');
            });
            if (nextButton) {
                return nextButton;
            }
        }
        return null;
        """

        try:
            target: Optional[WebElement] = self.driver.execute_script(script)
        except WebDriverException:
            target = None
        if target is None:
            return False

        marker = self._first_card_marker()
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target)
        except WebDriverException:
            pass
        time.sleep(0.2)

        try:
            target.click()
        except WebDriverException:
            try:
                self.driver.execute_script("arguments[0].click();", target)
            except WebDriverException:
                return False

        try:
            self.wait.until(lambda _driver: self._has_new_first_card(marker))
        except TimeoutException:
            return False
        self.review_container = None
        return True

    def _first_card_marker(self) -> str:
        cards = self._current_review_cards()
        for card in cards:
            try:
                texto = card.text.strip()
            except StaleElementReferenceException:
                continue
            if texto:
                return texto[:200]
        return ""

    def _has_new_first_card(self, previous_marker: str) -> bool:
        try:
            return self._first_card_marker() != previous_marker
        except StaleElementReferenceException:
            return False


if __name__ == "__main__":
    URL = (
        "https://www.booking.com/hotel/co/street-50.es.html?"
        "aid=356980&label=gog235jc-10CAsoMkIcYWJzb2x1dGUtYW1wLWhvc3RlbC1ib3V0aXF1ZUhSWA"
        "NoMogBAZgBM7gBF8gBDNgBA-gBAfgBAYgCAagCAbgC9pa1xwbAAgHSAiRjYjBiYjc3Zi03NGIyL"
        "TQyODMtYWEyMi05NTI3N2Q0ZTdjNmXYAgHgAgE&sid=11db566a47de6a309fd938f5592bad3c"
        "&dest_id=-592318&dest_type=city&dist=0&group_adults=2&group_children=0&hapos=1"
        "&hpos=1&no_rooms=1&req_adults=2&req_children=0&room1=A%2CA&sb_price_type=total"
        "&sr_order=popularity&srepoch=1760381828&srpvid=de0b853c0a100365&type=total&ucfs=1"
        "#tab-reviews"
    )

    scraper = BookingReviewScraper(URL, headless=False)
    data = scraper.scrape(limit=100)
    output_path = Path("comentarios_street50_v2.xlsx")
    scraper.save_to_excel(str(output_path))
