from bs4 import BeautifulSoup


def clean_html(html: str) -> tuple[str | None, str]:
    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.get_text(strip=True) if soup.title else None

    for tag in soup(
        ["script", "style", "nav", "footer", "header", "aside"]
    ):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)

    return title, " ".join(text.split())