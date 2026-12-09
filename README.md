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
- `TROUBLESHOOTING.md`: Diagnostic checklist for contribution button visibility, GitHub Actions workflow logs, and GitHub issue list indexing discrepancies.

## GitHub Actions & Pages Configuration

To activate the inline contribution controls (`Contribute / Feedback`, `Add Entry`, `Suggest Correction`, `Feedback`, and `Suggest Edit`) on the live site:

1. **GitHub Pages source:** In **Settings > Pages > Build and deployment**, set **Source** to **GitHub Actions** (not **Deploy from a branch**). Otherwise GitHub Pages serves the committed `docs/index.html`, which is built without `YKD_RELAY_URL` and keeps contribution buttons hidden.
2. **Repository secrets:** In **Settings > Secrets and variables > Actions > Secrets**, add `YKD_BOT_APP_ID` and `YKD_BOT_PRIVATE_KEY` as **Repository secrets** (see `worker/README.md`).
3. **Repository variable (`YKD_RELAY_URL`):** In **Settings > Secrets and variables > Actions > Variables**, add `YKD_RELAY_URL` under **Repository variables** (for example, `https://ykd-directory-relay.ykguide.workers.dev/submit`).
   - Use a **Repository variable**, not an **Environment variable** (such as under `github-pages`), an **Organization variable**, or a **Repository secret**.
   - Both `.github/workflows/deploy.yml` (which uses `environment: github-pages`) and `.github/workflows/community-pr.yml` (which runs without an `environment:` block) read `${{ vars.YKD_RELAY_URL }}` and inject it into the `scripts/build_site.py` step as a runtime environment variable (`YKD_RELAY_URL`). Setting it only as a `github-pages` environment variable excludes `community-pr.yml`, and placing it in Secrets leaves `vars.YKD_RELAY_URL` empty.
   - An organization variable is only needed if multiple repositories in `YKDguide` share the same relay endpoint.
4. **Rebuild the live site:** After adding or updating `YKD_RELAY_URL`, trigger **Actions > Deploy to GitHub Pages > Run workflow** so `docs/index.html` is rebuilt with the relay endpoint.

## Local Build & Verification

```bash
python3 scripts/extract_docx.py
python3 scripts/verify_fidelity.py
python3 scripts/build_site.py
```

When `YKD_RELAY_URL` is unset in your local shell environment, `scripts/build_site.py` builds the static site with all contribution buttons hidden by design. To preview the contribution UI locally, export `YKD_RELAY_URL` before running `python3 scripts/build_site.py`.
