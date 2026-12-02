# Troubleshooting Guide

This guide documents diagnostic steps and resolutions for deployment, GitHub Actions workflow visibility, and issue listing behavior in the Yukon-Kuskokwim Delta Regional Directory and Housing Resources Guide repository.

## 1. Contribution Buttons Not Visible on the Live Site

**Symptom:** None of the contribution controls (`Contribute / Feedback`, `Add Entry`, `Suggest Correction`, `Feedback`, or `Suggest Edit`) appear on `https://ykdguide.github.io/directory/`.

**Cause:** `scripts/build_site.py` reads `YKD_RELAY_URL` from the build environment and writes it into `<meta name="ykd-relay-url">` and `DEFAULT_RELAY_URL`. Whenever `YKD_RELAY_URL` is empty, `isRelayEnabled()` evaluates to `false`, hiding `#header-contrib-btn` (`display: none`) and omitting all inline action buttons.

### Resolution Checklist

1. **Verify `YKD_RELAY_URL` is a Repository Variable:**
   - Open `https://github.com/YKDguide/directory/settings/variables/actions` (**Settings > Secrets and variables > Actions > Variables**).
   - Confirm `YKD_RELAY_URL` is defined under **Repository variables** (for example, `https://ykd-directory-relay.ykguide.workers.dev/submit`).
   - Do not place `YKD_RELAY_URL` under **Secrets** (where `vars.YKD_RELAY_URL` evaluates to empty), and do not scope it solely as an **Environment variable** under `github-pages` (`.github/workflows/deploy.yml` uses `environment: github-pages`, whereas `.github/workflows/community-pr.yml` runs without an `environment:` block and also reads `${{ vars.YKD_RELAY_URL }}`).
   - An **Organization variable** is only needed if multiple repositories share the same relay endpoint.
2. **Verify GitHub Pages Deployment Source:**
   - Open **Settings > Pages > Build and deployment** and confirm **Source** is set to **GitHub Actions** (not **Deploy from a branch**).
   - The committed `docs/index.html` in `main` is generated without `YKD_RELAY_URL` (`<meta name="ykd-relay-url" content="">`). Deploying from a branch serves that static file and ignores the artifact produced by `.github/workflows/deploy.yml`.
3. **Re-run the Pages Deployment Workflow:**
   - If `YKD_RELAY_URL` was added or changed after the most recent push to `main`, trigger **Actions > Deploy to GitHub Pages > Run workflow** manually, then perform a hard refresh in the browser.
4. **UI Labels and Hover Behavior:**
   - The contribution UI does not use a button literally labeled `Fix`. The active labels are `Contribute / Feedback` (header), `Add Entry` (headings), `Suggest Correction` and `Feedback` (paragraphs), and `Suggest Edit` (table cells).
   - On desktop browsers with hover support, `.block-actions` (`Suggest Correction` and `Feedback`) starts at `opacity: 0` and becomes visible when hovering or focusing inside a `.paragraph-block`.

## 2. Locating Logs in GitHub Actions

To inspect what happened after a visitor submits feedback or a correction on the live site:

1. Open `https://github.com/YKDguide/directory/actions`.
2. In the left sidebar under **All workflows**, select **Process Community Contribution** (`.github/workflows/community-pr.yml`).
3. Click the workflow run entry (for example, `community_submission`) and open the **`handle-submission`** job.
4. Inspect the conditional output step matching the submission type:
   - **`Open Review Issue for Unstructured Feedback`** runs when `contribution_type` is `feedback` (`mode == 'issue'`) and prints the created issue URL (`https://github.com/YKDguide/directory/issues/<number>`).
   - **`Open Pull Request for Document Update`** runs when `contribution_type` is `correction` or `addition` (`mode == 'pr'`).
   - Seeing one of these two steps grayed out (skipped) while the other succeeds is expected behavior.

If **Process Community Contribution** shows zero runs, no `repository_dispatch` (`community_submission`) reached GitHub from the Cloudflare Worker (`ykd-directory-relay`). In that case:

- Verify Cloudflare Worker secrets (`YKD_BOT_APP_ID` and `YKD_BOT_PRIVATE_KEY`) are set per `worker/README.md`.
- Confirm the `ykd-directory-bot` GitHub App is installed on `YKDguide/directory` with read/write permissions for Contents, Issues, and Pull Requests.
- Inspect the browser DevTools Network tab for the HTTP status and response JSON returned by `POST /submit`.

## 3. Issue Created via Direct URL (`/issues/N`) but Hidden in `/issues` List

**Symptom:** The **Open Review Issue for Unstructured Feedback** step succeeds and prints a valid URL (such as `https://github.com/YKDguide/directory/issues/1`), the **Issues** tab badge shows an open count (`1`), and `/issues/1` loads normally (including in an incognito window), yet `https://github.com/YKDguide/directory/issues` or `https://github.com/YKDguide/directory/issues?q=is%3Aissue` shows an empty list even after commenting or closing and reopening the issue.

### Why This Happens

1. **Automated Bot-Author Search Exclusion:** GitHub serves direct issue URLs (`/issues/1`) and REST API queries from its primary database, whereas the `/issues?q=is:issue` listing relies on GitHub's search index. Newly registered GitHub Apps (such as `ykd-directory-bot[bot]`) posting automated issues can be excluded from search/list indexing by GitHub anti-abuse heuristics even when the direct issue URL remains publicly accessible. Commenting or closing and reopening as a maintainer does not change the issue's original author.
2. **GitHub Search-Indexing Lag or Platform Incident:** GitHub's asynchronous search indexer can lag behind database writes or experience partial degradation affecting repository issue lists.
3. **Browser Extension or Cached Filter Interference:** Privacy extensions, script blockers, or stale UI state can block the `/issues` React list view or retain hidden filter tokens even when `/issues/1` renders normally.

### Diagnostic Isolation Steps

Run these checks in order to pinpoint the exact cause:

1. **Test `/issues` itself in Incognito:** Open `https://github.com/YKDguide/directory/issues?q=is%3Aissue` (not only `/issues/1`) in an incognito window with extensions disabled, and verify no extra search qualifiers are active.
2. **Inspect the Database-Backed REST API:** Open `https://api.github.com/repos/YKDguide/directory/issues?state=all` in a browser. If issue `#1` is present in the JSON array, the record is intact in GitHub's database and the issue is isolated to search indexing or UI rendering.
3. **Check GitHub Platform Status:** Visit `https://www.githubstatus.com/` to rule out an active Issues or Search indexing incident.
4. **Compare Against a Manual Maintainer Issue:** Create a temporary test issue (`#2`) directly in GitHub using a personal maintainer account, then reload `https://github.com/YKDguide/directory/issues?q=is%3Aissue`:
   - If `#2` appears in the list immediately while `#1` (authored by `ykd-directory-bot[bot]`) remains absent, GitHub is excluding `ykd-directory-bot[bot]` from the issue search index.
   - If `#2` is also absent from the list, repository-wide search indexing is lagging or degraded on GitHub's side.
5. **Test Pull Request Visibility:** Submit a test correction via `Suggest Correction` or `Suggest Edit` and check whether the generated Pull Request appears normally under `https://github.com/YKDguide/directory/pulls`.

### Mitigations if `ykd-directory-bot[bot]` Is Excluded from Search Lists

- **Permanent fix (recommended):** Submit a ticket to GitHub Support (`https://support.github.com/`) referencing the `ykd-directory-bot` GitHub App and an affected issue URL (for example, `https://github.com/YKDguide/directory/issues/1`) so GitHub can clear the app's search/anti-spam standing.
- **Workflow fallback for feedback issues:** If immediate list visibility is needed while awaiting GitHub Support review, update `.github/workflows/community-pr.yml` so the `Open Review Issue for Unstructured Feedback` step uses `GH_TOKEN: ${{ github.token }}` (`github-actions[bot]`) with `issues: write` added to the workflow `permissions:` block, while retaining `steps.app-token.outputs.token` for `Open Pull Request for Document Update`.

## 4. Local Build and Fidelity Verification

Run the extraction, parity check, and static HTML build locally from the repository root:

```bash
python3 scripts/extract_docx.py
python3 scripts/verify_fidelity.py
python3 scripts/build_site.py
```

If `YKD_RELAY_URL` is not set in your shell environment, `scripts/build_site.py` hides all contribution buttons by design. Set `YKD_RELAY_URL` before running `build_site.py` only when previewing the contribution UI locally, and avoid committing local builds with an unintended relay URL unless desired.
