"""Image build gate: extract a Drive ODT with the loader Open WebUI dispatches to."""
import sys
import tempfile
import zipfile
from pathlib import Path

BACKEND = Path('/app/backend')
sys.path.insert(0, str(BACKEND))
# Importing the full dispatcher initialises app configuration, so confirm by source
# that ODT still routes to the native XML loader and exercise that loader directly.
dispatch = (BACKEND / 'open_webui/retrieval/loaders/main.py').read_text()
route = ("elif file_ext == 'odt' or file_content_type == 'application/vnd.oasis.opendocument.text':\n"
         "                loader = OdtLoader(file_path)")
assert dispatch.count(route) == 1, 'Native ODT loader dispatch changed; review Drive extraction'
from open_webui.retrieval.loaders.local import OdtLoader  # noqa: E402

OFFICE = 'urn:oasis:names:tc:opendocument:xmlns:office:1.0'
TEXT = 'urn:oasis:names:tc:opendocument:xmlns:text:1.0'


def odt(path, body, doctype=''):
    content = (f'<?xml version="1.0" encoding="UTF-8"?>{doctype}'
               f'<office:document-content xmlns:office="{OFFICE}" xmlns:text="{TEXT}" office:version="1.3">'
               f'<office:body><office:text>{body}</office:text></office:body></office:document-content>')
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr('mimetype', 'application/vnd.oasis.opendocument.text')
        archive.writestr('content.xml', content)
    return str(path)


def extract(path):
    return '\n'.join(doc.page_content for doc in OdtLoader(path).load())


marker = 'Blak Drive native document extraction'
with tempfile.TemporaryDirectory() as directory:
    text = extract(odt(Path(directory) / 'drive.odt', f'<text:h>Title</text:h><text:p>{marker}</text:p>'))
    assert marker in text, 'ODT content missing from native extraction'

    # Drive documents are untrusted: external entities must never be resolved.
    secret = Path(directory) / 'secret.txt'
    secret.write_text('host file must not leak')
    doctype = f'<!DOCTYPE office:document-content [<!ENTITY leak SYSTEM "file://{secret}">]>'
    try:
        text = extract(odt(Path(directory) / 'entity.odt', '<text:p>before &leak; after</text:p>', doctype))
    except Exception:
        text = ''
    assert 'host file must not leak' not in text, 'ODT extraction resolved an external entity'
print('Native ODT extraction passed')
