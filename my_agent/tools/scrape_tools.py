from typing import Dict, Optional

from ..scrapy2 import BookingReviewScraper
from ..settings import DEFAULT_SCRAPE_OUTPUT, TARGET_URL


def run_booking_scraper(
    limite: int = 100,
    headless: bool = True,
    output_file: Optional[str] = None,
) -> Dict[str, str]:
    """Ejecuta el scraper de Booking y guarda los resultados en un archivo Excel."""
    destino = DEFAULT_SCRAPE_OUTPUT if output_file is None else DEFAULT_SCRAPE_OUTPUT.parent / output_file
    if destino.suffix.lower() not in {".xlsx", ".xls"}:
        # Fuerza una extension compatible con pandas al escribir Excel.
        destino = destino.with_suffix(".xlsx")
    destino.parent.mkdir(parents=True, exist_ok=True)

    scraper = BookingReviewScraper(TARGET_URL, headless=headless)
    reviews = scraper.scrape(limit=limite)
    scraper.save_to_excel(str(destino))

    return {
        "mensaje": f"Capturadas {len(reviews)} resenas.",
        "archivo": str(destino),
    }
