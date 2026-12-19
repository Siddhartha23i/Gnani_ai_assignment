from pathlib import Path
from server import HTML
site=Path('public')
site.mkdir(exist_ok=True)
assert b'/*DATA*/' not in HTML and b'973' in HTML
(site/'index.html').write_bytes(HTML)
