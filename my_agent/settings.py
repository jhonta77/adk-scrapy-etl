from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SCRAPE_DIR = BASE_DIR
DEFAULT_SCRAPE_OUTPUT = DEFAULT_SCRAPE_DIR / "booking_reviews.xlsx"
DEFAULT_CLASSIFIED_OUTPUT = DEFAULT_SCRAPE_DIR / "output_resenas.xlsx"
TARGET_URL = (
    "https://www.booking.com/hotel/co/street-50.es.html?"
    "aid=356980&label=gog235jc-10CAsoMkIcYWJzb2x1dGUtYW1wLWhvc3RlbC1ib3V0aXF1ZUhSWA"
    "NoMogBAZgBM7gBF8gBDNgBA-gBAfgBAYgCAagCAbgC9pa1xwbAAgHSAiRjYjBiYjc3Zi03NGIyL"
    "TQyODMtYWEyMi05NTI3N2Q0ZTdjNmXYAgHgAgE&sid=11db566a47de6a309fd938f5592bad3c"
    "&dest_id=-592318&dest_type=city&dist=0&group_adults=2&group_children=0&hapos=1"
    "&hpos=1&no_rooms=1&req_adults=2&req_children=0&room1=A%2CA&sb_price_type=total"
    "&sr_order=popularity&srepoch=1760381828&srpvid=de0b853c0a100365&type=total&ucfs=1"
    "#tab-reviews"
)
