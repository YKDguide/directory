# Yukon-Kuskokwim Delta Housing Resources & Regional Directory

Static web publication and synchronized Word (`.docx`) repository for the Yukon-Kuskokwim Delta Regional Directory and Housing Resources Guide, published at `https://ykdguide.github.io/directory/`.

## Repository Structure

- `_paper/`: Canonical Word (`.docx`) documents for the Regional Directory and Housing Resources Guide.
- `_site_data/`: Coordinate-indexed JSON intermediate representations extracted from `_paper/*.docx`.
- `scripts/extract_docx.py`: Extracts paragraphs, tables, footnotes, and embedded figures with OOXML node locators and SHA-256 content hashes. Figures are copied to `docs/media/<doc>/` for publication.
- `scripts/verify_fidelity.py`: Enforces character-level parity between `_paper/*.docx` XML and `_site_data/*.json`.
- `scripts/build_site.py`: Builds `index.html` and `docs/index.html` with search, table of contents navigation, `.docx` download links, and the community contribution interface.
- `scripts/apply_contribution.py`: Applies surgical in-place OOXML updates or section additions to `_paper/*.docx`, verifies fidelity, and rebuilds static site artifacts.
- `worker/`: Stateless Cloudflare Worker relay (`ykd-directory-relay`) for accountless community submissions via `ykd-directory-bot[bot]`. See `worker/README.md` for deployment instructions.
- `.github/workflows/community-pr.yml`: Automated workflow that opens Pull Requests (for corrections and new entries) or Issues (for unstructured feedback) owned by `ykd-directory-bot[bot]`.
- `.github/workflows/deploy.yml`: Builds and deploys `docs/` to GitHub Pages on pushes to `main`.

## Local Build & Verification

```bash
python3 scripts/extract_docx.py
python3 scripts/verify_fidelity.py
python3 scripts/build_site.py
```
