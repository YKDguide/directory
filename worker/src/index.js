const EMAIL_RE = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g;

const RATE_WINDOW_MS = 10 * 60 * 1000;
const MAX_REQUESTS_PER_WINDOW = 6;
const ipBuckets = new Map();

function redactEmails(value) {
  if (!value || typeof value !== 'string') return '';
  return value.replace(EMAIL_RE, '[redacted-email]').trim();
}

function checkRateLimit(ip) {
  const now = Date.now();
  const key = ip || 'unknown';
  const timestamps = (ipBuckets.get(key) || []).filter((t) => now - t < RATE_WINDOW_MS);
  if (timestamps.length >= MAX_REQUESTS_PER_WINDOW) {
    ipBuckets.set(key, timestamps);
    return false;
  }
  timestamps.push(now);
  ipBuckets.set(key, timestamps);
  return true;
}

function base64UrlEncodeBytes(bytes) {
  let binary = '';
  for (let i = 0; i < bytes.length; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function base64UrlEncodeString(str) {
  return base64UrlEncodeBytes(new TextEncoder().encode(str));
}

function encodeAsn1Length(len) {
  if (len < 128) return new Uint8Array([len]);
  const bytes = [];
  let temp = len;
  while (temp > 0) {
    bytes.unshift(temp & 0xff);
    temp >>= 8;
  }
  return new Uint8Array([0x80 | bytes.length, ...bytes]);
}

function wrapPkcs1ToPkcs8(pkcs1Bytes) {
  // PKCS#8 PrivateKeyInfo wrapper around RSA PKCS#1 RSAPrivateKey DER
  const version = new Uint8Array([0x02, 0x01, 0x00]);
  const rsaAlgorithmId = new Uint8Array([
    0x30, 0x0d,
    0x06, 0x09, 0x2a, 0x86, 0x48, 0x86, 0xf7, 0x0d, 0x01, 0x01, 0x01,
    0x05, 0x00,
  ]);
  const octetLen = encodeAsn1Length(pkcs1Bytes.length);
  const octetString = new Uint8Array(1 + octetLen.length + pkcs1Bytes.length);
  octetString[0] = 0x04;
  octetString.set(octetLen, 1);
  octetString.set(pkcs1Bytes, 1 + octetLen.length);

  const innerLen = version.length + rsaAlgorithmId.length + octetString.length;
  const seqLen = encodeAsn1Length(innerLen);
  const pkcs8 = new Uint8Array(1 + seqLen.length + innerLen);
  let offset = 0;
  pkcs8[offset++] = 0x30;
  pkcs8.set(seqLen, offset);
  offset += seqLen.length;
  pkcs8.set(version, offset);
  offset += version.length;
  pkcs8.set(rsaAlgorithmId, offset);
  offset += rsaAlgorithmId.length;
  pkcs8.set(octetString, offset);
  return pkcs8;
}

async function importGitHubAppPrivateKey(pemString) {
  const normalized = pemString.replace(/\\n/g, '\n').trim();
  const isPkcs1 = normalized.includes('BEGIN RSA PRIVATE KEY');
  const base64Body = normalized
    .replace(/-----BEGIN [A-Z0-9 ]+-----/g, '')
    .replace(/-----END [A-Z0-9 ]+-----/g, '')
    .replace(/\s+/g, '');

  const rawBinary = atob(base64Body);
  const derBytes = new Uint8Array(rawBinary.length);
  for (let i = 0; i < rawBinary.length; i++) {
    derBytes[i] = rawBinary.charCodeAt(i);
  }

  const pkcs8Bytes = isPkcs1 ? wrapPkcs1ToPkcs8(derBytes) : derBytes;
  return crypto.subtle.importKey(
    'pkcs8',
    pkcs8Bytes.buffer,
    { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' },
    false,
    ['sign']
  );
}

async function createAppJwt(appId, privateKeyPem) {
  const now = Math.floor(Date.now() / 1000);
  const header = base64UrlEncodeString(JSON.stringify({ alg: 'RS256', typ: 'JWT' }));
  const payload = base64UrlEncodeString(
    JSON.stringify({
      iat: now - 60,
      exp: now + 540,
      iss: String(appId).trim(),
    })
  );
  const signingInput = `${header}.${payload}`;
  const key = await importGitHubAppPrivateKey(privateKeyPem);
  const sigBuffer = await crypto.subtle.sign(
    'RSASSA-PKCS1-v1_5',
    key,
    new TextEncoder().encode(signingInput)
  );
  const signature = base64UrlEncodeBytes(new Uint8Array(sigBuffer));
  return `${signingInput}.${signature}`;
}

async function getInstallationToken(appJwt, repo) {
  const commonHeaders = {
    Accept: 'application/vnd.github+json',
    Authorization: `Bearer ${appJwt}`,
    'User-Agent': 'ykd-directory-relay',
    'X-GitHub-Api-Version': '2022-11-28',
  };

  const instResp = await fetch(`https://api.github.com/repos/${repo}/installation`, {
    method: 'GET',
    headers: commonHeaders,
  });
  if (!instResp.ok) {
    const detail = await instResp.text();
    throw new Error(`Failed to resolve GitHub App installation (${instResp.status}): ${detail}`);
  }
  const instData = await instResp.json();

  const tokenResp = await fetch(
    `https://api.github.com/app/installations/${instData.id}/access_tokens`,
    {
      method: 'POST',
      headers: commonHeaders,
    }
  );
  if (!tokenResp.ok) {
    const detail = await tokenResp.text();
    throw new Error(`Failed to mint installation token (${tokenResp.status}): ${detail}`);
  }
  const tokenData = await tokenResp.json();
  return tokenData.token;
}

function corsHeaders(origin, allowedOrigin) {
  const allow = origin === allowedOrigin ? origin : allowedOrigin;
  return {
    'Access-Control-Allow-Origin': allow,
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
    Vary: 'Origin',
  };
}

function jsonResponse(body, status, headers) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      ...headers,
    },
  });
}

function sanitizeAndValidate(body) {
  if (!body || typeof body !== 'object') {
    throw new Error('Request body must be a JSON object.');
  }
  const docKey = body.doc_key;
  if (docKey !== 'dir' && docKey !== 'guide') {
    throw new Error('Invalid doc_key.');
  }
  const ctype = body.contribution_type;
  if (ctype !== 'correction' && ctype !== 'addition' && ctype !== 'feedback') {
    throw new Error('Invalid contribution_type.');
  }
  const rawProposed = typeof body.proposed_text === 'string' ? body.proposed_text.trim() : '';
  if (!rawProposed) {
    throw new Error('proposed_text is required.');
  }
  if (rawProposed.length > 10000) {
    throw new Error('proposed_text exceeds maximum length.');
  }

  return {
    doc_key: docKey,
    contribution_type: ctype,
    block_id: typeof body.block_id === 'string' ? body.block_id.slice(0, 40) : null,
    section: redactEmails(String(body.section || 'General')).slice(0, 120) || 'General',
    locator: body.locator && typeof body.locator === 'object' ? body.locator : null,
    original_text: typeof body.original_text === 'string' ? body.original_text.slice(0, 10000) : '',
    proposed_text: ctype === 'feedback' ? redactEmails(rawProposed) : rawProposed,
    source_note: redactEmails(String(body.source_note || '')).slice(0, 500),
    contributor_org: redactEmails(String(body.contributor_org || '')).slice(0, 120),
  };
}

export default {
  async fetch(request, env) {
    const allowedOrigin = env.ALLOWED_ORIGIN || 'https://ykdguide.github.io';
    const origin = request.headers.get('Origin') || '';
    const headers = corsHeaders(origin, allowedOrigin);

    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers });
    }

    const url = new URL(request.url);
    if (request.method !== 'POST' || url.pathname !== '/submit') {
      return jsonResponse({ error: 'Not found' }, 404, headers);
    }

    if (origin && origin !== allowedOrigin) {
      return jsonResponse({ error: 'Origin not permitted' }, 403, headers);
    }

    const clientIp = request.headers.get('CF-Connecting-IP') || 'unknown';
    if (!checkRateLimit(clientIp)) {
      return jsonResponse({ error: 'Rate limit exceeded. Please wait a few minutes before submitting again.' }, 429, headers);
    }

    let rawBody;
    try {
      rawBody = await request.json();
    } catch (_) {
      return jsonResponse({ error: 'Malformed JSON body' }, 400, headers);
    }

    let submission;
    try {
      submission = sanitizeAndValidate(rawBody);
    } catch (validationErr) {
      return jsonResponse({ error: validationErr.message }, 400, headers);
    }

    if (!env.YKD_BOT_APP_ID || !env.YKD_BOT_PRIVATE_KEY) {
      return jsonResponse({ error: 'Relay server credentials are not configured.' }, 500, headers);
    }

    const repo = env.GITHUB_REPO || 'YKDguide/directory';
    try {
      const appJwt = await createAppJwt(env.YKD_BOT_APP_ID, env.YKD_BOT_PRIVATE_KEY);
      const installToken = await getInstallationToken(appJwt, repo);

      const dispatchResp = await fetch(`https://api.github.com/repos/${repo}/dispatches`, {
        method: 'POST',
        headers: {
          Accept: 'application/vnd.github+json',
          Authorization: `Bearer ${installToken}`,
          'Content-Type': 'application/json',
          'User-Agent': 'ykd-directory-relay',
          'X-GitHub-Api-Version': '2022-11-28',
        },
        body: JSON.stringify({
          event_type: 'community_submission',
          client_payload: { submission },
        }),
      });

      if (!dispatchResp.ok) {
        const detail = await dispatchResp.text();
        throw new Error(`GitHub dispatch failed (${dispatchResp.status}): ${detail}`);
      }

      return jsonResponse({ ok: true, mode: submission.contribution_type }, 202, headers);
    } catch (err) {
      return jsonResponse({ error: 'Failed to dispatch submission to GitHub.' }, 502, headers);
    }
  },
};
