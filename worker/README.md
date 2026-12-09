# Community Contribution Relay Setup

This folder contains the stateless Cloudflare Worker (`ykd-directory-relay`) that accepts accountless directory updates and feedback from `https://ykdguide.github.io/directory/` and dispatches them to GitHub Actions using a dedicated GitHub App (`ykd-directory-bot`).

## Deployment Details

| Item | Value |
| --- | --- |
| Worker name | `ykd-directory-relay` |
| Cloudflare `workers.dev` subdomain | `ykguide` |
| Worker base URL | `https://ykd-directory-relay.ykguide.workers.dev` |
| Submission endpoint (`YKD_RELAY_URL`) | `https://ykd-directory-relay.ykguide.workers.dev/submit` |
| Allowed browser origin | `https://ykdguide.github.io` |
| Target repository | `YKDguide/directory` |

## Architecture Summary

1. Visitors on `https://ykdguide.github.io/directory/` submit a correction, a new community entry, or general feedback through the light-theme contribution modal. No GitHub account is required, and personal email addresses are blocked on the client and redacted on the server.
2. The Cloudflare Worker (`worker/src/index.js`) verifies the request origin (`https://ykdguide.github.io`), enforces per-IP rate limits, validates payload bounds, signs a short-lived GitHub App JWT (supporting both PKCS#1 and PKCS#8 PEM keys), mints a repository installation token, and triggers `repository_dispatch` (`event_type: community_submission`) on `YKDguide/directory`.
3. `.github/workflows/community-pr.yml` authenticates as `ykd-directory-bot[bot]` and runs `scripts/apply_contribution.py`:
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

## Step 2: Deploy the Cloudflare Worker

Run these commands in your own interactive terminal (requires Node.js and a free Cloudflare account). Wrangler needs a browser for login and prompts interactively for the subdomain and secret values, so it cannot run unattended from a background process.

1. Log in to Cloudflare:

   ```powershell
   cd C:\Users\kkpra\directory\worker
   npx wrangler login
   ```

   Approve the Cloudflare authorization page that opens in your browser. Confirm with `npx wrangler whoami`.

2. Deploy the Worker:

   ```powershell
   npx wrangler deploy
   ```

   On first deployment, an account without a `workers.dev` subdomain is prompted to register one. This account uses `ykguide`. The subdomain applies to every Worker in the Cloudflare account. When run non-interactively, Wrangler instead tries to register a subdomain named after the folder (`worker`), which fails because that name is taken. Deploying before setting secrets creates the Worker, so the secret commands below do not prompt to create it.

   Note: Immediately after a new subdomain is registered, HTTPS requests can fail with a TLS handshake error for a few minutes while Cloudflare provisions the certificate. Wait and retry before troubleshooting.

3. Set the Worker secrets from the `worker/` directory.

   Set the App ID (enter the numeric App ID from Step 1 when prompted):

   ```powershell
   cd C:\Users\kkpra\directory\worker
   npx wrangler secret put YKD_BOT_APP_ID
   ```

   Set the private key. The following locates the most recently downloaded `ykd-directory-bot*.private-key.pem` in your `Downloads` folder, prints its path for confirmation, and uploads it:

   ```powershell
   $pem = Get-ChildItem "$env:USERPROFILE\Downloads\ykd-directory-bot*.private-key.pem" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
   $pem.FullName
   Get-Content $pem.FullName -Raw | npx wrangler secret put YKD_BOT_PRIVATE_KEY
   ```

   Confirm the printed path is the key you just generated. If nothing is printed, the file is not in `Downloads` under that name; pass the full path explicitly instead:

   ```powershell
   Get-Content "C:\Users\kkpra\Downloads\<exact-file-name>.pem" -Raw | npx wrangler secret put YKD_BOT_PRIVATE_KEY
   ```

   Each command should finish with `Success! Uploaded secret <NAME>`.

   Piping the `.pem` file with `Get-Content -Raw` preserves its line breaks, which interactive pasting of a multi-line key can corrupt. Never paste the private key into chat tools or issues, and never place it inside the repository folder.

   After uploading the key to both Cloudflare (this step) and GitHub (Step 3), move the `.pem` file out of `Downloads` into secure storage such as a password manager. If the key is lost or exposed, generate a new one under the App's **Credentials > Key pairs**, update both secrets, and delete the old key.

4. Verify the deployment. Until the secrets are set, a valid submission returns HTTP 500 (`Relay server credentials are not configured.`). Requests from origins other than `https://ykdguide.github.io` return HTTP 403, unknown paths return HTTP 404, malformed payloads return HTTP 400, and a CORS preflight (`OPTIONS /submit`) from the site origin returns HTTP 204. These responses were confirmed on the live endpoint after deployment.

## Step 3: Configure GitHub Repository Secrets and Variables

In `https://github.com/YKDguide/directory/settings/secrets/actions`:

1. Under **Secrets**, add two **Repository secrets**:
   - `YKD_BOT_APP_ID`: The numeric App ID from Step 1.
   - `YKD_BOT_PRIVATE_KEY`: The full contents of the downloaded `.pem` file (including the `-----BEGIN ... PRIVATE KEY-----` and `-----END ... PRIVATE KEY-----` header and footer lines).
2. Under the **Variables** tab, add one **Repository variable** in the **Repository variables** section (not **Environment variables**, **Organization variables**, or **Secrets**):
   - `YKD_RELAY_URL`: `https://ykd-directory-relay.ykguide.workers.dev/submit`
   - Why **Repository variable**: Both `.github/workflows/deploy.yml` (which declares `environment: github-pages`) and `.github/workflows/community-pr.yml` (which runs without an `environment:` block) read `${{ vars.YKD_RELAY_URL }}` and map it into the build step's runtime `env:` as `YKD_RELAY_URL`. An environment variable scoped only to `github-pages` is unavailable to `community-pr.yml`, a secret leaves `vars.YKD_RELAY_URL` empty, and an organization variable is only needed if sharing across multiple repositories.
3. In **Settings > Pages > Build and deployment**, confirm **Source** is set to **GitHub Actions** (not **Deploy from a branch**, which would serve the committed `docs/index.html` with `YKD_RELAY_URL` unset).
4. Run the **Deploy to GitHub Pages** workflow (**Actions > Deploy to GitHub Pages > Run workflow**) so the live site is rebuilt with the relay endpoint.

While `YKD_RELAY_URL` is unset, all contribution buttons on the website remain hidden automatically so visitors never encounter an unconfigured form. Setting the variable and re-running the deployment activates them on the live site.

For additional diagnostics (missing buttons, GitHub Actions step logs, or created issues missing from `/issues` search lists), see `../TROUBLESHOOTING.md`.
