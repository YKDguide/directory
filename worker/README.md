# Community Contribution Relay Setup

This folder contains the stateless Cloudflare Worker (`ykd-directory-relay`) that accepts accountless directory updates and feedback from `https://ykdguide.github.io/directory/` and dispatches them to GitHub Actions using a dedicated GitHub App (`ykd-directory-bot`).

## Architecture Summary

1. Visitors on `https://ykdguide.github.io/directory/` submit a correction, a new community entry, or general feedback through the light-theme contribution modal. No GitHub account is required, and personal email addresses are blocked on the client and redacted on the server.
2. The Cloudflare Worker (`worker/src/index.js`) verifies the request origin (`https://ykdguide.github.io`), enforces per-IP rate limits, validates payload bounds, signs a short-lived GitHub App JWT (supporting both PKCS#1 and PKCS#8 PEM keys), mints a repository installation token, and triggers `repository_dispatch` (`event_type: community_submission`) on `YKDguide/directory`.
3. `.github/workflows/community-pr.yml` authenticates as `ykd-directory-bot[bot]`, runs `scripts/apply_contribution.py`:
   - For **Corrections** and **New Entries**, it patches the target `.docx` file inside `_paper/` in place (preserving styles, line breaks, and footnotes), re-extracts `_site_data/*.json`, verifies character parity via `scripts/verify_fidelity.py`, rebuilds `index.html` and `docs/index.html`, and opens a Pull Request owned by `ykd-directory-bot[bot]`.
   - For **General Feedback**, it opens a review Issue owned by `ykd-directory-bot[bot]` without altering the `.docx` files.
4. Once a maintainer merges the Pull Request into `main`, both the `.docx` file in `_paper/` and the live site at `https://ykdguide.github.io/directory/` reflect the change.

## Step 1: Create and Install the GitHub App

1. Open GitHub Settings for the `YKDguide` organization: **Settings > Developer settings > GitHub Apps > New GitHub App**.
2. Set the following fields:
   - **GitHub App name:** `ykd-directory-bot`
   - **Homepage URL:** `https://ykdguide.github.io/directory/`
   - **Webhook:** Uncheck **Active** (no inbound webhook listener is needed).
3. Under **Repository permissions**, grant:
   - **Contents:** Read and write
   - **Pull requests:** Read and write
   - **Issues:** Read and write
   - **Metadata:** Read-only (selected automatically)
4. Under **Where can this GitHub App be installed?**, choose **Only on this account**, then click **Create GitHub App** at the bottom of the page.
5. On the App's **General** settings page, record the numeric **App ID** shown near the top under **About**.
6. In the left sidebar of the GitHub App settings page, click **Credentials**, select the **Key pairs** tab, and click **New key** (or **Generate a private key**). Your browser will automatically download a `.pem` file; save it securely.
7. Click **Install App** in the left sidebar and install `ykd-directory-bot` **only** on the `YKDguide/directory` repository.

## Step 2: Configure GitHub Repository Secrets and Variables

In `https://github.com/YKDguide/directory/settings/secrets/actions`:

1. Under **Secrets**, add two **Repository secrets**:
   - `YKD_BOT_APP_ID`: The numeric App ID from Step 1.
   - `YKD_BOT_PRIVATE_KEY`: The full contents of the downloaded `.pem` file (including the `-----BEGIN ... PRIVATE KEY-----` and `-----END ... PRIVATE KEY-----` header and footer lines).
2. Under the **Variables** tab, add one **Repository variable** (after completing Step 3 if your Worker URL differs from the default):
   - `YKD_RELAY_URL`: Your deployed Cloudflare Worker endpoint, for example `https://ykd-directory-relay.<your-subdomain>.workers.dev/submit`.

## Step 3: Deploy the Cloudflare Worker

From the `worker/` directory (requires Node.js and a free Cloudflare account):

```bash
cd worker
npx wrangler login
npx wrangler secret put YKD_BOT_APP_ID
npx wrangler secret put YKD_BOT_PRIVATE_KEY
npx wrangler deploy
```

When `npx wrangler deploy` finishes, copy the printed `https://ykd-directory-relay.<subdomain>.workers.dev` URL, append `/submit`, set it as `YKD_RELAY_URL` in GitHub Repository Variables (Step 2), and re-run the **Deploy to GitHub Pages** workflow once so the live site points to your Worker endpoint.
