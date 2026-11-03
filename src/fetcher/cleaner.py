
from bs4 import BeautifulSoup


def clean_html(html: str) -> tuple[str | None, str]:
    """Extract page title and readable text from HTML."""

    soup = BeautifulSoup(html, "html.parser")

    # Extract title
    title = soup.title.get_text(strip=True) if soup.title else None

    # Remove unwanted elements
    for element in soup([
        "script",
        "style",
        "nav",
        "footer",
        "header",
        "noscript",
    ]):
        element.decompose()

    # Extract readable text
    text = soup.get_text(separator=" ", strip=True)

    return title, text
