import json
import os


def build_site():
    with open('_site_data/regional_directory.json', 'r', encoding='utf-8') as f:
        dir_data = json.load(f)

    with open('_site_data/housing_guide.json', 'r', encoding='utf-8') as f:
        guide_data = json.load(f)

    dir_json_str = json.dumps(dir_data, ensure_ascii=False)
    guide_json_str = json.dumps(guide_data, ensure_ascii=False)
    relay_url = os.environ.get('YKD_RELAY_URL', '').strip()
    relay_url_json = json.dumps(relay_url)
    contrib_btn_display = 'inline-flex' if relay_url else 'none'

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="ykd-relay-url" content={relay_url_json}>
    <title>Yukon-Kuskokwim Delta Housing Resources & Regional Directory</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-main: #f8fafc;
            --bg-card: #ffffff;
            --text-main: #0f172a;
            --text-muted: #475569;
            --border-color: #e2e8f0;
            --primary: #1e3a8a;
            --primary-hover: #1e40af;
            --accent: #0284c7;
            --accent-light: #e0f2fe;
            --heading-color: #0f172a;
            --danger-bg: #fef2f2;
            --danger-border: #fecaca;
            --danger-text: #991b1b;
            --success-bg: #f0fdf4;
            --success-border: #bbf7d0;
            --success-text: #166534;
            --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
            --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
            --shadow-lg: 0 12px 32px -4px rgb(15 23 42 / 0.18);
            --radius: 8px;
        }}

        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}

        html {{
            scroll-behavior: smooth;
        }}

        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background-color: var(--bg-main);
            color: var(--text-main);
            line-height: 1.6;
            -webkit-font-smoothing: antialiased;
        }}

        /* Header Navigation */
        .site-header {{
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
            color: #ffffff;
            padding: 1.25rem 2rem;
            position: sticky;
            top: 0;
            z-index: 100;
            box-shadow: 0 4px 20px rgba(0,0,0,0.15);
        }}

        .header-container {{
            max-width: 1400px;
            margin: 0 auto;
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }}

        @media (min-width: 900px) {{
            .header-container {{
                flex-direction: row;
                align-items: center;
                justify-content: space-between;
            }}
        }}

        .brand-title {{
            font-size: 1.25rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: #ffffff;
        }}

        .header-controls {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 0.75rem;
        }}

        .nav-tabs {{
            display: flex;
            gap: 0.5rem;
            background: rgba(255, 255, 255, 0.1);
            padding: 0.25rem;
            border-radius: var(--radius);
        }}

        .tab-btn {{
            background: transparent;
            border: none;
            color: #cbd5e1;
            padding: 0.5rem 1rem;
            font-size: 0.875rem;
            font-weight: 600;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.2s ease;
        }}

        .tab-btn:hover {{
            color: #ffffff;
            background: rgba(255, 255, 255, 0.15);
        }}

        .tab-btn.active {{
            background: #ffffff;
            color: var(--primary);
            box-shadow: var(--shadow-sm);
        }}

        .header-link-btn {{
            display: inline-flex;
            align-items: center;
            padding: 0.5rem 0.9rem;
            font-size: 0.825rem;
            font-weight: 600;
            color: #ffffff;
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.28);
            border-radius: 6px;
            text-decoration: none;
            cursor: pointer;
            transition: background 0.2s ease, border-color 0.2s ease;
        }}

        .header-link-btn:hover {{
            background: rgba(255, 255, 255, 0.24);
            border-color: rgba(255, 255, 255, 0.45);
        }}

        .header-primary-btn {{
            background: #ffffff;
            color: var(--primary);
            border-color: #ffffff;
        }}

        .header-primary-btn:hover {{
            background: #f1f5f9;
            color: var(--primary-hover);
        }}

        /* Search Controls */
        .search-bar-wrapper {{
            background: #ffffff;
            border-bottom: 1px solid var(--border-color);
            padding: 0.9rem 2rem;
            position: sticky;
            top: 72px;
            z-index: 90;
            box-shadow: var(--shadow-sm);
        }}

        .search-container {{
            max-width: 1400px;
            margin: 0 auto;
            display: flex;
            flex-wrap: wrap;
            gap: 1rem;
            align-items: center;
        }}

        .search-input {{
            flex: 1;
            min-width: 240px;
            padding: 0.7rem 1.15rem;
            font-size: 0.95rem;
            border: 2px solid var(--border-color);
            border-radius: var(--radius);
            outline: none;
            transition: border-color 0.2s ease;
        }}

        .search-input:focus {{
            border-color: var(--accent);
        }}

        .search-stats {{
            font-size: 0.875rem;
            color: var(--text-muted);
            white-space: nowrap;
        }}

        /* Main Layout */
        .main-container {{
            max-width: 1400px;
            margin: 2rem auto;
            padding: 0 1.5rem;
            display: grid;
            grid-template-columns: 280px 1fr;
            gap: 2rem;
        }}

        @media (max-width: 1024px) {{
            .main-container {{
                grid-template-columns: 1fr;
            }}
        }}

        /* Sidebar Toc */
        .sidebar {{
            position: sticky;
            top: 155px;
            max-height: calc(100vh - 175px);
            overflow-y: auto;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius);
            padding: 1rem;
        }}

        .sidebar-title {{
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--text-muted);
            margin-bottom: 0.75rem;
            font-weight: 700;
        }}

        .toc-list {{
            list-style: none;
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
        }}

        .toc-item a {{
            display: block;
            padding: 0.4rem 0.6rem;
            color: var(--text-muted);
            text-decoration: none;
            font-size: 0.875rem;
            border-radius: 4px;
            transition: background 0.15s ease, color 0.15s ease;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        .toc-item a:hover {{
            background: var(--accent-light);
            color: var(--primary);
        }}

        /* Content Area */
        .content-area {{
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: var(--radius);
            padding: 2.5rem;
            box-shadow: var(--shadow-sm);
            min-height: 800px;
        }}

        /* Inline Table of Contents Grid */
        .toc-inline-container {{
            margin: 1.5rem 0 2rem 0;
            padding: 1.25rem;
            background-color: #f1f5f9;
            border: 1px solid #cbd5e1;
            border-radius: var(--radius);
        }}

        .toc-inline-header {{
            font-size: 1.1rem;
            font-weight: 700;
            color: var(--primary);
            margin-bottom: 1rem;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 0.5rem;
        }}

        .toc-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
            gap: 0.6rem;
        }}

        .toc-link-btn {{
            display: block;
            padding: 0.5rem 0.75rem;
            background: #ffffff;
            color: #0284c7;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            text-decoration: none;
            font-weight: 500;
            font-size: 0.875rem;
            transition: all 0.15s ease-in-out;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}

        .toc-link-btn:hover {{
            background: #0284c7;
            color: #ffffff;
            border-color: #0284c7;
            transform: translateY(-1px);
            box-shadow: var(--shadow-sm);
        }}

        /* Section & Paragraph Styling + Contextual Edit Controls */
        .heading-row {{
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 1rem;
            flex-wrap: wrap;
        }}

        .doc-heading1 {{
            font-size: 1.75rem;
            font-weight: 700;
            color: var(--primary);
            border-bottom: 2px solid var(--border-color);
            padding-bottom: 0.5rem;
            margin-top: 2.5rem;
            margin-bottom: 1rem;
            scroll-margin-top: 170px;
            width: 100%;
        }}

        .doc-heading2 {{
            font-size: 1.35rem;
            font-weight: 600;
            color: var(--heading-color);
            margin-top: 2rem;
            margin-bottom: 0.75rem;
            padding-top: 0.5rem;
            border-top: 1px dashed var(--border-color);
            scroll-margin-top: 170px;
            width: 100%;
        }}

        .paragraph-block {{
            position: relative;
            padding: 0.45rem 0.6rem;
            margin: 0 -0.6rem 0.65rem -0.6rem;
            border-radius: 6px;
            border: 1px solid transparent;
            transition: background-color 0.15s ease, border-color 0.15s ease;
        }}

        .paragraph-block.editable:hover {{
            background-color: #f8fafc;
            border-color: var(--border-color);
        }}

        .doc-paragraph {{
            color: var(--text-main);
            font-size: 0.95rem;
            white-space: pre-wrap;
        }}

        .block-actions {{
            display: flex;
            gap: 0.4rem;
            margin-top: 0.4rem;
            opacity: 0;
            transition: opacity 0.15s ease;
        }}

        .paragraph-block:hover .block-actions,
        .paragraph-block:focus-within .block-actions,
        .heading-actions {{
            opacity: 1;
        }}

        @media (hover: none) {{
            .block-actions {{
                opacity: 1;
            }}
        }}

        .inline-action-btn {{
            background: #ffffff;
            color: var(--accent);
            border: 1px solid #cbd5e1;
            border-radius: 4px;
            padding: 0.2rem 0.55rem;
            font-size: 0.75rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.15s ease;
        }}

        .inline-action-btn:hover {{
            background: var(--accent);
            color: #ffffff;
            border-color: var(--accent);
        }}

        /* Table Styling */
        .doc-figure-group {{
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 1rem;
            margin: 1.25rem 0 1.5rem 0;
        }}

        .doc-figure {{
            max-width: 100%;
            text-align: center;
        }}

        .doc-figure img {{
            display: block;
            max-width: 100%;
            height: auto;
            margin: 0 auto;
            border: 1px solid var(--border-color);
            border-radius: 6px;
            background: #ffffff;
        }}

        .doc-figure figcaption {{
            margin-top: 0.4rem;
            font-size: 0.82rem;
            color: var(--text-muted);
        }}

        .doc-table-wrapper {{
            overflow-x: auto;
            margin: 1.5rem 0;
            border: 1px solid var(--border-color);
            border-radius: var(--radius);
        }}

        .doc-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.9rem;
            text-align: left;
        }}

        .doc-table th, .doc-table td {{
            padding: 0.75rem 1rem;
            border-bottom: 1px solid var(--border-color);
            border-right: 1px solid var(--border-color);
            vertical-align: top;
        }}

        .doc-table tr:nth-child(even) {{
            background-color: #f8fafc;
        }}

        .doc-table th {{
            background-color: #f1f5f9;
            font-weight: 600;
            color: var(--heading-color);
        }}

        .cell-edit-btn {{
            display: inline-block;
            margin-top: 0.35rem;
            font-size: 0.72rem;
            color: var(--accent);
            background: transparent;
            border: none;
            text-decoration: underline;
            cursor: pointer;
        }}

        /* Highlight match */
        mark.highlight {{
            background-color: #fef08a;
            color: #854d0e;
            padding: 0.1em 0.2em;
            border-radius: 2px;
        }}

        /* Contribution Modal (Light Theme) */
        .modal-backdrop {{
            display: none;
            position: fixed;
            inset: 0;
            background: rgba(15, 23, 42, 0.45);
            z-index: 200;
            align-items: center;
            justify-content: center;
            padding: 1rem;
            overflow-y: auto;
        }}

        .modal-backdrop.open {{
            display: flex;
        }}

        .modal-card {{
            background: #ffffff;
            color: var(--text-main);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            width: 100%;
            max-width: 680px;
            max-height: 92vh;
            overflow-y: auto;
            box-shadow: var(--shadow-lg);
            padding: 1.75rem;
        }}

        .modal-header {{
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 1rem;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 0.9rem;
            margin-bottom: 1.1rem;
        }}

        .modal-title {{
            font-size: 1.2rem;
            font-weight: 700;
            color: var(--primary);
        }}

        .modal-subtitle {{
            font-size: 0.85rem;
            color: var(--text-muted);
            margin-top: 0.2rem;
        }}

        .modal-close-btn {{
            background: #f1f5f9;
            border: 1px solid var(--border-color);
            color: var(--text-main);
            border-radius: 6px;
            padding: 0.35rem 0.65rem;
            font-size: 0.85rem;
            font-weight: 600;
            cursor: pointer;
        }}

        .modal-close-btn:hover {{
            background: #e2e8f0;
        }}

        .privacy-notice {{
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            border-left: 4px solid var(--primary);
            border-radius: 6px;
            padding: 0.75rem 0.9rem;
            font-size: 0.825rem;
            color: var(--text-muted);
            margin-bottom: 1.1rem;
        }}

        .form-group {{
            margin-bottom: 1rem;
        }}

        .form-label {{
            display: block;
            font-size: 0.85rem;
            font-weight: 600;
            color: var(--text-main);
            margin-bottom: 0.35rem;
        }}

        .form-hint {{
            display: block;
            font-size: 0.78rem;
            color: var(--text-muted);
            margin-bottom: 0.35rem;
        }}

        .form-control {{
            width: 100%;
            padding: 0.65rem 0.8rem;
            font-family: inherit;
            font-size: 0.9rem;
            color: var(--text-main);
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            outline: none;
        }}

        .form-control:focus {{
            border-color: var(--accent);
            box-shadow: 0 0 0 3px rgba(2, 132, 199, 0.12);
        }}

        .form-readonly {{
            background: #f8fafc;
            color: var(--text-muted);
            white-space: pre-wrap;
            font-size: 0.85rem;
            max-height: 130px;
            overflow-y: auto;
            padding: 0.65rem 0.8rem;
            border: 1px solid var(--border-color);
            border-radius: 6px;
        }}

        .hp-field {{
            display: none !important;
        }}

        .status-banner {{
            display: none;
            padding: 0.75rem 0.9rem;
            border-radius: 6px;
            font-size: 0.85rem;
            margin-bottom: 1rem;
        }}

        .status-banner.error {{
            display: block;
            background: var(--danger-bg);
            border: 1px solid var(--danger-border);
            color: var(--danger-text);
        }}

        .status-banner.success {{
            display: block;
            background: var(--success-bg);
            border: 1px solid var(--success-border);
            color: var(--success-text);
        }}

        .status-banner a {{
            color: inherit;
            font-weight: 600;
            text-decoration: underline;
        }}

        .modal-footer {{
            display: flex;
            justify-content: flex-end;
            gap: 0.75rem;
            margin-top: 1.25rem;
            padding-top: 1rem;
            border-top: 1px solid var(--border-color);
        }}

        .btn-secondary {{
            background: #ffffff;
            color: var(--text-main);
            border: 1px solid #cbd5e1;
            padding: 0.6rem 1.1rem;
            border-radius: 6px;
            font-size: 0.875rem;
            font-weight: 600;
            cursor: pointer;
        }}

        .btn-secondary:hover {{
            background: #f1f5f9;
        }}

        .btn-primary {{
            background: var(--primary);
            color: #ffffff;
            border: 1px solid var(--primary);
            padding: 0.6rem 1.25rem;
            border-radius: 6px;
            font-size: 0.875rem;
            font-weight: 600;
            cursor: pointer;
        }}

        .btn-primary:hover {{
            background: var(--primary-hover);
        }}

        .btn-primary:disabled {{
            opacity: 0.6;
            cursor: not-allowed;
        }}

        /* Footer */
        .site-footer {{
            max-width: 1400px;
            margin: 3rem auto 2rem auto;
            padding: 1.5rem;
            text-align: center;
            font-size: 0.85rem;
            color: var(--text-muted);
            border-top: 1px solid var(--border-color);
        }}

        .footer-links {{
            margin-top: 0.5rem;
            display: flex;
            justify-content: center;
            flex-wrap: wrap;
            gap: 1.25rem;
        }}

        .footer-links a {{
            color: var(--primary);
            text-decoration: none;
            font-weight: 500;
        }}

        .footer-links a:hover {{
            text-decoration: underline;
        }}
    </style>
</head>
<body>

    <header class="site-header">
        <div class="header-container">
            <div>
                <h1 class="brand-title">Yukon-Kuskokwim Delta Housing Resources & Regional Directory</h1>
            </div>
            <div class="header-controls">
                <nav class="nav-tabs">
                    <button class="tab-btn active" id="tab-guide" onclick="switchTab('guide')">Housing Resources Guide</button>
                    <button class="tab-btn" id="tab-dir" onclick="switchTab('dir')">Regional Directory</button>
                </nav>
                <a id="docx-download-link" class="header-link-btn" href="https://github.com/YKDguide/directory/raw/main/_paper/Yukon-Kuskokwim%20Delta%20Housing%20Resources%20Guide%20%26%20Directory%20(YK%20Directory)%20Jan.%2027%202026.docx" target="_blank" rel="noopener">Download .docx</a>
                <button type="button" id="header-contrib-btn" style="display: {contrib_btn_display};" class="header-link-btn header-primary-btn" onclick="openGeneralContributionModal()">Contribute / Feedback</button>
            </div>
        </div>
    </header>

    <div class="search-bar-wrapper">
        <div class="search-container">
            <input type="text" id="search-input" class="search-input" placeholder="Search communities, phone numbers, housing authorities, organizations, footnotes..." oninput="handleSearch()">
            <div id="search-stats" class="search-stats">Showing all entries</div>
        </div>
    </div>

    <main class="main-container">
        <aside class="sidebar">
            <div class="sidebar-title" id="toc-title">Table of Contents</div>
            <ul class="toc-list" id="toc-list">
                <!-- TOC links populated via JS -->
            </ul>
        </aside>

        <section class="content-area" id="content-root">
            <!-- Rendered content -->
        </section>
    </main>

    <!-- Community Contribution Modal -->
    <div class="modal-backdrop" id="contrib-modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
        <div class="modal-card">
            <div class="modal-header">
                <div>
                    <h2 class="modal-title" id="modal-title">Submit Directory Update or Feedback</h2>
                    <div class="modal-subtitle" id="modal-doc-context">Housing Resources Guide</div>
                </div>
                <button type="button" class="modal-close-btn" onclick="closeContributionModal()">Close</button>
            </div>

            <div class="privacy-notice">
                <strong>Public Review &amp; Privacy Notice:</strong> Submissions do not require an account and are published publicly on GitHub via <code>ykd-directory-bot[bot]</code> for review. Do not enter personal email addresses or private contact details. Once merged, updates appear on this site and in the downloadable Word (<code>.docx</code>) files.
            </div>

            <div id="contrib-status" class="status-banner"></div>

            <form id="contrib-form" onsubmit="submitContribution(event)">
                <input type="text" id="contrib-hp" name="website_url" class="hp-field" tabindex="-1" autocomplete="off">

                <div class="form-group">
                    <label class="form-label" for="contrib-type">Submission Type</label>
                    <select id="contrib-type" class="form-control" onchange="handleTypeChange()">
                        <option value="correction">Update Existing Entry (Creates Document Pull Request)</option>
                        <option value="addition">Add New Community Entry or Resource (Creates Document Pull Request)</option>
                        <option value="feedback">General Feedback or Verification Note (Creates Review Issue)</option>
                    </select>
                </div>

                <div class="form-group">
                    <label class="form-label" for="contrib-section">Community or Section</label>
                    <input type="text" id="contrib-section" class="form-control" maxlength="120" required>
                </div>

                <div class="form-group" id="original-text-group">
                    <span class="form-label">Current Directory Entry</span>
                    <div id="contrib-original-preview" class="form-readonly"></div>
                </div>

                <div class="form-group">
                    <label class="form-label" for="contrib-proposed" id="contrib-proposed-label">Proposed Updated Text</label>
                    <span class="form-hint" id="contrib-proposed-hint">Edit the entry directly so reviewers can merge the exact wording into the directory and Word document.</span>
                    <textarea id="contrib-proposed" class="form-control" rows="6" maxlength="10000" required></textarea>
                </div>

                <div class="form-group">
                    <label class="form-label" for="contrib-source">Verification Source or Context (Public)</label>
                    <span class="form-hint">Example: Updated tribal council main office telephone number as of 2026. Do not include personal email addresses.</span>
                    <input type="text" id="contrib-source" class="form-control" maxlength="500" placeholder="Source of update or reason for change">
                </div>

                <div class="form-group">
                    <label class="form-label" for="contrib-org">Organization or Affiliation (Optional, Public)</label>
                    <span class="form-hint">Optional public attribution (for example: Tribal Office Staff, Housing Coordinator, or leave blank).</span>
                    <input type="text" id="contrib-org" class="form-control" maxlength="120" placeholder="Optional organization or role (no personal email)">
                </div>

                <div class="modal-footer">
                    <button type="button" class="btn-secondary" onclick="closeContributionModal()">Cancel</button>
                    <button type="submit" id="contrib-submit-btn" class="btn-primary">Submit for Review</button>
                </div>
            </form>
        </div>
    </div>

    <footer class="site-footer">
        <div>Yukon-Kuskokwim Delta Regional Directory &amp; Housing Resources Guide</div>
        <div class="footer-links">
            <a href="https://github.com/YKDguide/directory/tree/main/_paper" target="_blank" rel="noopener">Source Word Documents</a>
            <a href="https://github.com/YKDguide/directory/pulls" target="_blank" rel="noopener">Open Community Pull Requests</a>
            <a href="https://github.com/YKDguide/directory" target="_blank" rel="noopener">GitHub Repository</a>
        </div>
    </footer>

    <script>
        const dirData = {dir_json_str};
        const guideData = {guide_json_str};
        const DEFAULT_RELAY_URL = {relay_url_json};
        const MEDIA_BASE = '__MEDIA_BASE__';

        const DOC_META = {{
            dir: {{
                label: 'Regional Directory',
                docxUrl: 'https://github.com/YKDguide/directory/raw/main/_paper/2026%20YK_Regional_Directory%20Draft.docx'
            }},
            guide: {{
                label: 'Housing Resources Guide',
                docxUrl: 'https://github.com/YKDguide/directory/raw/main/_paper/Yukon-Kuskokwim%20Delta%20Housing%20Resources%20Guide%20%26%20Directory%20(YK%20Directory)%20Jan.%2027%202026.docx'
            }}
        }};

        let currentTab = 'guide';
        let activeSubmissionState = {{
            block_id: null,
            locator: null,
            original_text: '',
            section: 'General',
            allowCorrection: false
        }};

        function getRelayUrl() {{
            if (window.YKD_RELAY_URL) return window.YKD_RELAY_URL.trim();
            const meta = document.querySelector('meta[name="ykd-relay-url"]');
            return ((meta && meta.content) ? meta.content : DEFAULT_RELAY_URL).trim();
        }}

        function isRelayEnabled() {{
            return Boolean(getRelayUrl());
        }}

        function switchTab(tab) {{
            currentTab = tab;
            document.getElementById('tab-dir').classList.toggle('active', tab === 'dir');
            document.getElementById('tab-guide').classList.toggle('active', tab === 'guide');
            document.getElementById('docx-download-link').href = DOC_META[tab].docxUrl;

            document.getElementById('search-input').value = '';
            renderContent();
        }}

        function slugify(text) {{
            return text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');
        }}

        function buildFigureGroup(images) {{
            const group = document.createElement('div');
            group.className = 'doc-figure-group';
            (images || []).forEach(img => {{
                const figure = document.createElement('figure');
                figure.className = 'doc-figure';

                const imgEl = document.createElement('img');
                imgEl.src = MEDIA_BASE + img.src;
                imgEl.alt = img.alt || 'Figure from the source document';
                imgEl.loading = 'lazy';
                imgEl.decoding = 'async';
                if (img.width_in && img.height_in) {{
                    // Reserve layout space using the size defined in the Word document (96 px per inch)
                    imgEl.width = Math.round(img.width_in * 96);
                    imgEl.height = Math.round(img.height_in * 96);
                }}
                figure.appendChild(imgEl);

                if (img.alt) {{
                    const caption = document.createElement('figcaption');
                    caption.textContent = img.alt;
                    figure.appendChild(caption);
                }}
                group.appendChild(figure);
            }});
            return group;
        }}

        function renderContent() {{
            const relayEnabled = isRelayEnabled();
            const headerBtn = document.getElementById('header-contrib-btn');
            if (headerBtn) headerBtn.style.display = relayEnabled ? 'inline-flex' : 'none';
            const data = currentTab === 'dir' ? dirData : guideData;
            const searchVal = document.getElementById('search-input').value.trim().toLowerCase();
            const root = document.getElementById('content-root');
            const tocList = document.getElementById('toc-list');

            root.innerHTML = '';
            tocList.innerHTML = '';

            const headingSlugs = new Set();
            data.forEach(item => {{
                if (item.type === 'paragraph' && (item.style === 'Heading1' || item.style === 'Heading2' || item.style === 'Title')) {{
                    const s = slugify(item.text);
                    if (s) headingSlugs.add(s);
                }}
            }});

            let matchCount = 0;
            let totalBlocks = 0;
            let currentTocContainer = null;
            let currentTocGrid = null;

            data.forEach((item, index) => {{
                totalBlocks++;
                let matchesSearch = true;
                const displayParagraphText = item.editable_text || item.text || '';
                let textContent = '';

                if (item.type === 'paragraph') {{
                    textContent = displayParagraphText;
                }} else if (item.type === 'table') {{
                    textContent = item.rows.map(r => r.join(' ')).join(' ');
                }} else if (item.type === 'image') {{
                    textContent = (item.images || []).map(img => img.alt || '').join(' ');
                }}

                if (searchVal !== '') {{
                    matchesSearch = textContent.toLowerCase().includes(searchVal);
                }}

                if (matchesSearch) {{
                    matchCount++;

                    if (item.type === 'image') {{
                        currentTocContainer = null;
                        currentTocGrid = null;
                        root.appendChild(buildFigureGroup(item.images));
                        return;
                    }}

                    if (item.type === 'paragraph') {{
                        const isHeading2 = item.style === 'Heading2';
                        const isHeading1 = item.style === 'Heading1' || item.style === 'Title';
                        const itemSlug = slugify(item.text);
                        const isTocItem = !isHeading1 && !isHeading2 && itemSlug && headingSlugs.has(itemSlug) && item.text.length < 80;

                        if (isTocItem) {{
                            if (!currentTocContainer) {{
                                currentTocContainer = document.createElement('div');
                                currentTocContainer.className = 'toc-inline-container';

                                const tocHeader = document.createElement('div');
                                tocHeader.className = 'toc-inline-header';
                                tocHeader.textContent = 'Table of Contents';
                                currentTocContainer.appendChild(tocHeader);

                                currentTocGrid = document.createElement('div');
                                currentTocGrid.className = 'toc-grid';
                                currentTocContainer.appendChild(currentTocGrid);

                                root.appendChild(currentTocContainer);
                            }}

                            const a = document.createElement('a');
                            a.href = '#' + itemSlug;
                            a.className = 'toc-link-btn';
                            if (searchVal !== '') {{
                                a.innerHTML = highlightText(item.text, searchVal);
                            }} else {{
                                a.textContent = item.text;
                            }}
                            currentTocGrid.appendChild(a);
                            return;
                        }} else {{
                            currentTocContainer = null;
                            currentTocGrid = null;
                        }}

                        if (isHeading1 || isHeading2) {{
                            const headingEl = document.createElement(isHeading1 ? 'h1' : 'h2');
                            headingEl.className = (isHeading1 ? 'doc-heading1' : 'doc-heading2') + ' heading-row';
                            const elementId = itemSlug || ('block-' + index);
                            headingEl.id = elementId;

                            const titleSpan = document.createElement('span');
                            titleSpan.textContent = item.text;
                            headingEl.appendChild(titleSpan);

                            if (relayEnabled && !item.synthetic && item.text !== 'Table of Contents') {{
                                const actionWrap = document.createElement('span');
                                actionWrap.className = 'heading-actions';

                                const addBtn = document.createElement('button');
                                addBtn.type = 'button';
                                addBtn.className = 'inline-action-btn';
                                addBtn.textContent = 'Add Entry';
                                addBtn.addEventListener('click', () => openBlockModal(item, 'addition'));
                                actionWrap.appendChild(addBtn);

                                headingEl.appendChild(actionWrap);
                            }}

                            const li = document.createElement('li');
                            li.className = 'toc-item';
                            li.innerHTML = `<a href="#${{elementId}}">${{escapeHtml(item.text)}}</a>`;
                            tocList.appendChild(li);

                            root.appendChild(headingEl);
                            if (item.images && item.images.length) {{
                                root.appendChild(buildFigureGroup(item.images));
                            }}
                        }} else {{
                            const wrapper = document.createElement('div');
                            wrapper.className = 'paragraph-block';

                            const pEl = document.createElement('p');
                            pEl.className = 'doc-paragraph';
                            if (searchVal !== '') {{
                                pEl.innerHTML = highlightText(displayParagraphText, searchVal);
                            }} else {{
                                pEl.textContent = displayParagraphText;
                            }}
                            wrapper.appendChild(pEl);

                            if (item.images && item.images.length) {{
                                wrapper.appendChild(buildFigureGroup(item.images));
                            }}

                            if (relayEnabled && item.locator && !item.synthetic) {{
                                wrapper.className = 'paragraph-block editable';
                                const actions = document.createElement('div');
                                actions.className = 'block-actions';

                                const editBtn = document.createElement('button');
                                editBtn.type = 'button';
                                editBtn.className = 'inline-action-btn';
                                editBtn.textContent = 'Suggest Correction';
                                editBtn.addEventListener('click', () => openBlockModal(item, 'correction'));
                                actions.appendChild(editBtn);

                                const fbBtn = document.createElement('button');
                                fbBtn.type = 'button';
                                fbBtn.className = 'inline-action-btn';
                                fbBtn.textContent = 'Feedback';
                                fbBtn.addEventListener('click', () => openBlockModal(item, 'feedback'));
                                actions.appendChild(fbBtn);

                                wrapper.appendChild(actions);
                            }}

                            root.appendChild(wrapper);
                        }}
                    }} else if (item.type === 'table') {{
                        currentTocContainer = null;
                        currentTocGrid = null;

                        const wrap = document.createElement('div');
                        wrap.className = 'doc-table-wrapper';

                        const tbl = document.createElement('table');
                        tbl.className = 'doc-table';

                        item.rows.forEach((row, rIdx) => {{
                            const tr = document.createElement('tr');
                            row.forEach((cell, cIdx) => {{
                                const td = document.createElement(rIdx === 0 ? 'th' : 'td');
                                const textSpan = document.createElement('div');
                                if (searchVal !== '') {{
                                    textSpan.innerHTML = highlightText(cell, searchVal);
                                }} else {{
                                    textSpan.textContent = cell;
                                }}
                                td.appendChild(textSpan);

                                if (relayEnabled && rIdx > 0 && item.locator) {{
                                    const editCellBtn = document.createElement('button');
                                    editCellBtn.type = 'button';
                                    editCellBtn.className = 'cell-edit-btn';
                                    editCellBtn.textContent = 'Suggest Edit';
                                    editCellBtn.addEventListener('click', () => openTableCellModal(item, rIdx, cIdx, cell));
                                    td.appendChild(editCellBtn);
                                }}
                                tr.appendChild(td);
                            }});
                            tbl.appendChild(tr);
                        }});

                        wrap.appendChild(tbl);
                        root.appendChild(wrap);
                    }}
                }}
            }});

            const statsEl = document.getElementById('search-stats');
            if (searchVal === '') {{
                statsEl.textContent = `Showing all ${{totalBlocks}} entries`;
            }} else {{
                statsEl.textContent = `Found ${{matchCount}} matching entries`;
            }}
        }}

        function openGeneralContributionModal() {{
            activeSubmissionState = {{
                block_id: null,
                locator: null,
                original_text: '',
                section: 'General',
                allowCorrection: false
            }};
            populateAndShowModal('addition');
        }}

        function openBlockModal(item, initialMode) {{
            const editable = item.editable_text || item.text || '';
            activeSubmissionState = {{
                block_id: item.block_id || null,
                locator: item.locator || null,
                original_text: editable,
                section: item.section || item.text || 'General',
                allowCorrection: Boolean(item.locator && item.style !== 'Heading1' && item.style !== 'Heading2' && item.style !== 'Title')
            }};
            populateAndShowModal(initialMode);
        }}

        function openTableCellModal(item, rowIdx, colIdx, cellText) {{
            const cellLocator = Object.assign({{}}, item.locator, {{
                row_index: rowIdx,
                col_index: colIdx,
                sha256: (item.locator.cell_hashes && item.locator.cell_hashes[rowIdx]) ? item.locator.cell_hashes[rowIdx][colIdx] : null
            }});
            activeSubmissionState = {{
                block_id: `${{item.block_id}}-r${{rowIdx}}c${{colIdx}}`,
                locator: cellLocator,
                original_text: cellText || '',
                section: item.section || 'Table Entry',
                allowCorrection: true
            }};
            populateAndShowModal('correction');
        }}

        function populateAndShowModal(mode) {{
            const typeSelect = document.getElementById('contrib-type');
            const corrOption = typeSelect.querySelector('option[value="correction"]');
            corrOption.disabled = !activeSubmissionState.allowCorrection;

            if (mode === 'correction' && !activeSubmissionState.allowCorrection) {{
                mode = 'addition';
            }}
            typeSelect.value = mode;

            document.getElementById('modal-doc-context').textContent = DOC_META[currentTab].label + (activeSubmissionState.block_id ? ` (Ref: ${{activeSubmissionState.block_id}})` : '');
            document.getElementById('contrib-section').value = activeSubmissionState.section;
            document.getElementById('contrib-original-preview').textContent = activeSubmissionState.original_text;
            document.getElementById('contrib-source').value = '';
            document.getElementById('contrib-org').value = '';
            document.getElementById('contrib-hp').value = '';

            const statusEl = document.getElementById('contrib-status');
            statusEl.className = 'status-banner';
            statusEl.textContent = '';

            const submitBtn = document.getElementById('contrib-submit-btn');
            submitBtn.disabled = false;
            submitBtn.textContent = 'Submit for Review';

            handleTypeChange();
            document.getElementById('contrib-modal').classList.add('open');
        }}

        function handleTypeChange() {{
            const mode = document.getElementById('contrib-type').value;
            const origGroup = document.getElementById('original-text-group');
            const propLabel = document.getElementById('contrib-proposed-label');
            const propHint = document.getElementById('contrib-proposed-hint');
            const propInput = document.getElementById('contrib-proposed');

            if (mode === 'correction') {{
                origGroup.style.display = 'block';
                propLabel.textContent = 'Proposed Updated Text';
                propHint.textContent = 'Edit the text directly so maintainers can review and merge the exact update into the directory and Word document.';
                propInput.value = activeSubmissionState.original_text;
            }} else if (mode === 'addition') {{
                origGroup.style.display = 'none';
                propLabel.textContent = 'New Directory Entry Details';
                propHint.textContent = 'Enter the organization name, mailing address, telephone number, and program details to append under this section.';
                propInput.value = '';
            }} else {{
                origGroup.style.display = activeSubmissionState.original_text ? 'block' : 'none';
                propLabel.textContent = 'Feedback or Verification Request';
                propHint.textContent = 'Describe what needs to be checked or updated. Do not include personal email addresses.';
                propInput.value = '';
            }}
        }}

        function closeContributionModal() {{
            document.getElementById('contrib-modal').classList.remove('open');
        }}

        function containsEmailAddress(text) {{
            return /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{{2,}}/.test(text || '');
        }}

        async function submitContribution(event) {{
            event.preventDefault();
            const statusEl = document.getElementById('contrib-status');
            const submitBtn = document.getElementById('contrib-submit-btn');

            if (document.getElementById('contrib-hp').value) {{
                return;
            }}

            const mode = document.getElementById('contrib-type').value;
            const section = document.getElementById('contrib-section').value.trim();
            const proposed = document.getElementById('contrib-proposed').value.trim();
            const sourceNote = document.getElementById('contrib-source').value.trim();
            const contributorOrg = document.getElementById('contrib-org').value.trim();

            if (!proposed) {{
                statusEl.className = 'status-banner error';
                statusEl.textContent = 'Please enter the proposed text or feedback before submitting.';
                return;
            }}

            if (mode === 'correction' && proposed === activeSubmissionState.original_text.trim()) {{
                statusEl.className = 'status-banner error';
                statusEl.textContent = 'No changes were detected compared to the current directory entry.';
                return;
            }}

            if (containsEmailAddress(sourceNote) || containsEmailAddress(contributorOrg) || (mode === 'feedback' && containsEmailAddress(proposed))) {{
                statusEl.className = 'status-banner error';
                statusEl.textContent = 'Privacy protection: Please remove email addresses from notes, affiliation, or feedback fields before submitting.';
                return;
            }}

            const payload = {{
                doc_key: currentTab,
                contribution_type: mode,
                block_id: activeSubmissionState.block_id,
                section: section || 'General',
                locator: activeSubmissionState.locator,
                original_text: activeSubmissionState.original_text,
                proposed_text: proposed,
                source_note: sourceNote,
                contributor_org: contributorOrg
            }};

            submitBtn.disabled = true;
            submitBtn.textContent = 'Submitting...';
            statusEl.className = 'status-banner';
            statusEl.textContent = '';

            try {{
                const response = await fetch(getRelayUrl(), {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify(payload)
                }});

                let result = {{}};
                try {{
                    result = await response.json();
                }} catch (_) {{}}

                if (!response.ok) {{
                    throw new Error(result.error || `Submission relay returned HTTP ${{response.status}}`);
                }}

                statusEl.className = 'status-banner success';
                const targetUrl = mode === 'feedback'
                    ? 'https://github.com/YKDguide/directory/issues'
                    : 'https://github.com/YKDguide/directory/pulls';
                const targetLabel = mode === 'feedback' ? 'GitHub Issues' : 'GitHub Pull Requests';
                statusEl.innerHTML = `Thank you. Your submission has been queued for automated branch and review creation by <code>ykd-directory-bot[bot]</code>. It will appear shortly under <a href="${{targetUrl}}" target="_blank" rel="noopener">${{targetLabel}}</a>.`;
                submitBtn.textContent = 'Submitted';
            }} catch (err) {{
                statusEl.className = 'status-banner error';
                statusEl.textContent = `Unable to reach the submission relay (${{err.message}}). Please verify that the Cloudflare Worker relay is deployed and configured.`;
                submitBtn.disabled = false;
                submitBtn.textContent = 'Submit for Review';
            }}
        }}

        document.addEventListener('keydown', (e) => {{
            if (e.key === 'Escape') closeContributionModal();
        }});

        function handleSearch() {{
            renderContent();
        }}

        function highlightText(text, search) {{
            if (!search) return escapeHtml(text);
            const re = new RegExp('(' + escapeRegExp(search) + ')', 'gi');
            return escapeHtml(text).replace(re, '<mark class="highlight">$1</mark>');
        }}

        function escapeHtml(str) {{
            return str
                .replace(/&/g, "&amp;")
                .replace(/</g, "&lt;")
                .replace(/>/g, "&gt;")
                .replace(/"/g, "&quot;")
                .replace(/'/g, "&#039;");
        }}

        function escapeRegExp(string) {{
            return string.replace(/[.*+?^${{}}()|[\\]\\\\]/g, '\\\\$&');
        }}

        renderContent();
    </script>
</body>
</html>
"""

    # The repository-root copy references media inside docs/, while the published
    # docs/index.html (served by GitHub Pages) references media relative to itself.
    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(html_content.replace('__MEDIA_BASE__', 'docs/'))

    os.makedirs('docs', exist_ok=True)
    with open('docs/index.html', 'w', encoding='utf-8') as f:
        f.write(html_content.replace('__MEDIA_BASE__', ''))

    print('Site HTML files successfully built with interactive TOC anchors and contribution UI: index.html & docs/index.html')


if __name__ == '__main__':
    build_site()
