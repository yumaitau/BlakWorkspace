# Drive renewal and Hermes document extraction

## Silent renewal

OpenCloud uses `/oidc-silent-redirect.html` in addition to its interactive
`/oidc-callback.html` callback. Both must be registered as strict redirect URIs
on the OpenCloud OAuth provider. `scripts/deploy/ak-oc.py` adds the silent URI
for each existing HTTPS Drive origin without replacing real origins or changing
subjects. An authorization 400 can surface as an iframe timeout and expired
access token. Keep Authentik frame protections enabled.

Operator regression: run `e2e/tests/drive-renewal.spec.js` with the existing
Playwright configuration and tailnet access. It expires only the test browser's
stored session metadata, verifies prompt=none authorization and token exchange,
and checks the file view stays accessible. Authentication traces are disabled.

## Native ODT extraction

Open WebUI 0.14.3 extracts ODT with its own XML loader
(`open_webui/retrieval/loaders/local.py`, `OdtLoader`). The older
Unstructured-to-DOCX path, its Pandoc sandbox failure and the checksum-pinned
Pandoc 3.11 install are gone. lxml parses `content.xml` with entity resolution
and network access disabled.

`test_document_native.py` runs during the image build. It checks that the loader
dispatch still routes ODT to `OdtLoader`, extracts a Drive-style fixture, and
fails if an external entity in the document is resolved.

Build and import the Hermes image on the homelab, then update only the `webui`
container image in `deploy/hermes`. Keep public origins and secrets intact.
Run a sync job and verify both successful completion and owner-scoped extracted
content in the Drive knowledge collection. A source HTTP 200 alone is not proof
of indexing.
