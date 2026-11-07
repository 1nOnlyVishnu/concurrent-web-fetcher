
from fetcher.cleaner import clean_html

html = """
<html>
<head><title>My Website</title></head>
<body>
    <nav>Navigation menu</nav>
    <h1>Welcome</h1>
    <p>This is useful website content.</p>
    <script>alert('Hello')</script>
</body>
</html>
"""

title, text = clean_html(html)

print("Title:", title)
print("Content:", text)
