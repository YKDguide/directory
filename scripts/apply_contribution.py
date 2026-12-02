import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
import xml.dom.minidom as minidom

DOC_MAP = {
    'dir': {
        'docx': '_paper/2026 YK_Regional_Directory Draft.docx',
        'json': '_site_data/regional_directory.json',
        'label': 'Regional Directory',
    },
    'guide': {
        'docx': '_paper/Yukon-Kuskokwim Delta Housing Resources Guide & Directory (YK Directory) Jan. 27 2026.docx',
        'json': '_site_data/housing_guide.json',
        'label': 'Housing Resources Guide',
    },
}

EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')


def short_hash(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()[:16]


def redact_emails(text):
    if not text:
        return ''
    return EMAIL_RE.sub('[redacted-email]', text.strip())


def slugify(value):
    slug = re.sub(r'[^a-z0-9]+', '-', (value or 'general').lower()).strip('-')
    return slug[:32] or 'general'


def local_name(node):
    if node.nodeType != node.ELEMENT_NODE:
        return ''
    return node.tagName.split(':')[-1]


def iter_descendant_elements(node):
    for child in node.childNodes:
        if child.nodeType == child.ELEMENT_NODE:
            yield child
            yield from iter_descendant_elements(child)


def extract_p_editable_text(p_node):
    editable_parts = []
    raw_parts = []
    for elem in iter_descendant_elements(p_node):
        lname = local_name(elem)
        if lname == 't':
            txt = ''.join(
                c.data for c in elem.childNodes if c.nodeType in (c.TEXT_NODE, c.CDATA_SECTION_NODE)
            )
            if txt:
                raw_parts.append(txt)
                editable_parts.append(txt)
        elif lname == 'tab':
            raw_parts.append('\t')
            editable_parts.append('\t')
        elif lname == 'br':
            editable_parts.append('\n')

    full_text = ''.join(raw_parts)
    editable_text = ''.join(editable_parts)
    if '\t' in full_text:
        title, _, pagenum = full_text.rpartition('\t')
        if pagenum.strip().isdigit():
            editable_text = title.strip()

    return editable_text.strip()


def get_p_style(p_node):
    for child in p_node.childNodes:
        if local_name(child) == 'pPr':
            for sub in child.childNodes:
                if local_name(sub) == 'pStyle':
                    for i in range(sub.attributes.length):
                        attr = sub.attributes.item(i)
                        if attr.name.split(':')[-1] == 'val':
                            return attr.value
    return None


def collect_nodes(container, p_list, tbl_list):
    lname = local_name(container)
    if lname == 'p':
        p_list.append(container)
    elif lname == 'tbl':
        tbl_list.append(container)
    elif lname in ('sdt', 'sdtContent', 'body', 'footnote'):
        for child in container.childNodes:
            if local_name(child) in ('p', 'tbl', 'sdt', 'sdtContent'):
                collect_nodes(child, p_list, tbl_list)


def find_first_element(root, target_local):
    for elem in iter_descendant_elements(root):
        if local_name(elem) == target_local:
            return elem
    return None


def find_footnote_element(root, fn_id):
    for elem in iter_descendant_elements(root):
        if local_name(elem) == 'footnote':
            for i in range(elem.attributes.length):
                attr = elem.attributes.item(i)
                if attr.name.split(':')[-1] == 'id' and attr.value == str(fn_id):
                    return elem
    return None


def run_contains_special_reference(r_node):
    for elem in iter_descendant_elements(r_node):
        if local_name(elem) in ('footnoteReference', 'footnoteRef', 'endnoteReference', 'drawing'):
            return True
    return False


def build_text_run(dom, template_rPr, text_value):
    r_node = dom.createElement('w:r')
    if template_rPr is not None:
        r_node.appendChild(template_rPr.cloneNode(deep=True))

    lines = text_value.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    for idx, line in enumerate(lines):
        if idx > 0:
            br_node = dom.createElement('w:br')
            br_node.setAttribute('w:type', 'textWrapping')
            r_node.appendChild(br_node)
        t_node = dom.createElement('w:t')
        t_node.setAttribute('xml:space', 'preserve')
        t_node.appendChild(dom.createTextNode(line))
        r_node.appendChild(t_node)

    return r_node


def replace_paragraph_text(dom, p_node, new_text):
    template_rPr = None
    preserved_tail_runs = []
    to_remove = []

    for child in list(p_node.childNodes):
        lname = local_name(child)
        if lname in ('pPr', 'bookmarkStart', 'bookmarkEnd'):
            continue
        if lname == 'r':
            if run_contains_special_reference(child):
                preserved_tail_runs.append(child)
                to_remove.append(child)
                continue
            if template_rPr is None:
                for sub in child.childNodes:
                    if local_name(sub) == 'rPr':
                        template_rPr = sub
                        break
            to_remove.append(child)
        elif child.nodeType == child.ELEMENT_NODE:
            # Remove hyperlink or smartTag wrappers whose text is superseded
            if template_rPr is None:
                for sub in iter_descendant_elements(child):
                    if local_name(sub) == 'rPr':
                        template_rPr = sub
                        break
            to_remove.append(child)

    for node in to_remove:
        p_node.removeChild(node)

    new_run = build_text_run(dom, template_rPr, new_text)
    p_node.appendChild(new_run)

    for special_run in preserved_tail_runs:
        p_node.appendChild(special_run.cloneNode(deep=True))


def resolve_paragraph_target(p_list, locator, original_text):
    expected_hash = (locator or {}).get('sha256') or short_hash((original_text or '').strip())
    idx = (locator or {}).get('index')

    if isinstance(idx, int) and 0 <= idx < len(p_list):
        candidate = p_list[idx]
        cand_text = extract_p_editable_text(candidate)
        if short_hash(cand_text) == expected_hash or cand_text == (original_text or '').strip():
            return candidate

    matches = [p for p in p_list if short_hash(extract_p_editable_text(p)) == expected_hash]
    if len(matches) == 1:
        return matches[0]

    if original_text:
        norm_orig = original_text.strip()
        text_matches = [p for p in p_list if extract_p_editable_text(p) == norm_orig]
        if len(text_matches) == 1:
            return text_matches[0]

    raise ValueError('Could not uniquely locate target paragraph in .docx (content may have changed).')


def apply_correction_to_docx(docx_path, locator, original_text, proposed_text):
    part_name = (locator or {}).get('part') or 'word/document.xml'
    kind = (locator or {}).get('kind') or 'p'
    fn_id = (locator or {}).get('footnote_id')

    with zipfile.ZipFile(docx_path, 'r') as zin:
        if part_name not in zin.namelist():
            raise ValueError(f'XML part {part_name} not found in {docx_path}')
        raw_xml = zin.read(part_name)

    dom = minidom.parseString(raw_xml)
    if part_name == 'word/footnotes.xml':
        if not fn_id:
            raise ValueError('Missing footnote_id for footnote correction.')
        container = find_footnote_element(dom.documentElement, fn_id)
        if container is None:
            raise ValueError(f'Footnote id={fn_id} not found.')
    else:
        container = find_first_element(dom.documentElement, 'body')
        if container is None:
            raise ValueError('Document w:body not found.')

    p_list, tbl_list = [], []
    collect_nodes(container, p_list, tbl_list)

    if kind == 'p':
        target_p = resolve_paragraph_target(p_list, locator, original_text)
        before_text = extract_p_editable_text(target_p)
        replace_paragraph_text(dom, target_p, proposed_text.strip())
    elif kind == 'tbl':
        tbl_idx = locator.get('index', 0)
        row_idx = locator.get('row_index')
        col_idx = locator.get('col_index')
        if not (isinstance(tbl_idx, int) and 0 <= tbl_idx < len(tbl_list)):
            raise ValueError('Invalid table index in locator.')
        if row_idx is None or col_idx is None:
            raise ValueError('Missing row_index or col_index for table cell correction.')
        tbl_node = tbl_list[tbl_idx]
        rows = [el for el in iter_descendant_elements(tbl_node) if local_name(el) == 'tr']
        if not (0 <= row_idx < len(rows)):
            raise ValueError('Table row_index out of range.')
        cells = [el for el in rows[row_idx].childNodes if local_name(el) == 'tc']
        if not (0 <= col_idx < len(cells)):
            raise ValueError('Table col_index out of range.')
        cell_ps = [el for el in iter_descendant_elements(cells[col_idx]) if local_name(el) == 'p']
        if not cell_ps:
            raise ValueError('Target table cell contains no paragraph node.')
        before_text = '\n'.join(extract_p_editable_text(p) for p in cell_ps).strip()
        replace_paragraph_text(dom, cell_ps[0], proposed_text.strip())
        for extra_p in cell_ps[1:]:
            extra_p.parentNode.removeChild(extra_p)
    else:
        raise ValueError(f'Unsupported locator kind: {kind}')

    updated_xml = dom.toxml(encoding='utf-8')
    rewrite_zip_part(docx_path, part_name, updated_xml)
    return before_text


def apply_addition_to_docx(docx_path, section_name, locator, proposed_text):
    part_name = 'word/document.xml'
    with zipfile.ZipFile(docx_path, 'r') as zin:
        raw_xml = zin.read(part_name)

    dom = minidom.parseString(raw_xml)
    body = find_first_element(dom.documentElement, 'body')
    if body is None:
        raise ValueError('Document w:body not found.')

    p_list, tbl_list = [], []
    collect_nodes(body, p_list, tbl_list)

    # Locate section end in p_list
    anchor_p = None
    template_p = None
    idx_hint = (locator or {}).get('index')

    start_idx = None
    if isinstance(idx_hint, int) and 0 <= idx_hint < len(p_list):
        start_idx = idx_hint
    elif section_name:
        target_sec = section_name.strip().lower()
        for i, p in enumerate(p_list):
            style = get_p_style(p)
            if style in ('Heading1', 'Heading2', 'Title') and extract_p_editable_text(p).lower() == target_sec:
                start_idx = i
                break

    if start_idx is not None:
        anchor_p = p_list[start_idx]
        for j in range(start_idx + 1, len(p_list)):
            st = get_p_style(p_list[j])
            txt = extract_p_editable_text(p_list[j])
            if st in ('Heading1', 'Heading2', 'Title') and txt:
                break
            if txt:
                anchor_p = p_list[j]
                if st not in ('Heading1', 'Heading2', 'Title'):
                    template_p = p_list[j]

    if template_p is None:
        for p in reversed(p_list):
            if get_p_style(p) not in ('Heading1', 'Heading2', 'Title') and extract_p_editable_text(p):
                template_p = p
                break

    new_p = dom.createElement('w:p')
    template_rPr = None
    if template_p is not None:
        for child in template_p.childNodes:
            if local_name(child) == 'pPr':
                new_p.appendChild(child.cloneNode(deep=True))
                break
        for sub in iter_descendant_elements(template_p):
            if local_name(sub) == 'rPr':
                template_rPr = sub
                break

    new_p.appendChild(build_text_run(dom, template_rPr, proposed_text.strip()))

    if anchor_p is not None and anchor_p.parentNode is not None:
        parent = anchor_p.parentNode
        if anchor_p.nextSibling is not None:
            parent.insertBefore(new_p, anchor_p.nextSibling)
        else:
            parent.appendChild(new_p)
    else:
        sect_pr = None
        for child in body.childNodes:
            if local_name(child) == 'sectPr':
                sect_pr = child
                break
        if sect_pr is not None:
            body.insertBefore(new_p, sect_pr)
        else:
            body.appendChild(new_p)

    updated_xml = dom.toxml(encoding='utf-8')
    rewrite_zip_part(docx_path, part_name, updated_xml)


def rewrite_zip_part(docx_path, part_name, updated_bytes):
    fd, tmp_path = tempfile.mkstemp(suffix='.docx', dir=os.path.dirname(os.path.abspath(docx_path)))
    os.close(fd)
    try:
        with zipfile.ZipFile(docx_path, 'r') as zin, zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == part_name:
                    zout.writestr(item, updated_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))
        os.replace(tmp_path, docx_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def validate_payload(payload):
    doc_key = payload.get('doc_key')
    if doc_key not in DOC_MAP:
        raise ValueError(f'Invalid doc_key: {doc_key}')

    ctype = payload.get('contribution_type')
    if ctype not in ('correction', 'addition', 'feedback'):
        raise ValueError(f'Invalid contribution_type: {ctype}')

    proposed = (payload.get('proposed_text') or '').strip()
    if not proposed:
        raise ValueError('proposed_text cannot be empty.')
    if len(proposed) > 10000:
        raise ValueError('proposed_text exceeds maximum length (10000 chars).')

    return doc_key, ctype, proposed


def main():
    parser = argparse.ArgumentParser(description='Apply community contribution to .docx and site artifacts.')
    parser.add_argument('--payload-file', help='Path to JSON payload file')
    parser.add_argument('--payload-json', help='Inline JSON payload string')
    parser.add_argument('--docx-override', help='Optional override path for target .docx (used for testing)')
    parser.add_argument('--skip-rebuild', action='store_true', help='Skip running extract/verify/build scripts')
    parser.add_argument('--meta-out', help='Path to write PR/Issue metadata JSON')
    args = parser.parse_args()

    if args.payload_file:
        with open(args.payload_file, 'r', encoding='utf-8') as f:
            payload = json.load(f)
    elif args.payload_json:
        payload = json.loads(args.payload_json)
    else:
        raise SystemExit('Must provide --payload-file or --payload-json')

    doc_key, ctype, proposed_text = validate_payload(payload)
    doc_info = DOC_MAP[doc_key]
    target_docx = args.docx_override or doc_info['docx']

    section = redact_emails(payload.get('section') or 'General')[:120]
    contributor_org = redact_emails(payload.get('contributor_org') or 'Community Contributor')[:120]
    source_note = redact_emails(payload.get('source_note') or 'Not specified')[:1000]
    block_id = (payload.get('block_id') or 'unspecified')[:40]
    locator = payload.get('locator') or {}
    original_text = payload.get('original_text') or ''

    short_id = short_hash(f'{doc_key}:{ctype}:{section}:{proposed_text}')[:8]
    sec_slug = slugify(section)

    if ctype == 'feedback':
        clean_feedback = redact_emails(proposed_text)
        meta = {
            'mode': 'issue',
            'branch_name': '',
            'title': f'[Community Feedback] {doc_info["label"]}: {section}',
            'body': (
                f'### Community Feedback Submission\n\n'
                f'- **Document:** {doc_info["label"]}\n'
                f'- **Section:** {section}\n'
                f'- **Block Reference:** `{block_id}`\n'
                f'- **Submitted Affiliation:** {contributor_org}\n'
                f'- **Verification / Context Note:** {source_note}\n\n'
                f'#### Feedback Details\n\n'
                f'{clean_feedback}\n'
            ),
        }
        if args.meta_out:
            with open(args.meta_out, 'w', encoding='utf-8') as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)
        print('Prepared structured feedback issue metadata (no .docx mutation needed).')
        return

    if ctype == 'correction':
        before_text = apply_correction_to_docx(target_docx, locator, original_text, proposed_text)
        action_label = 'Correction'
        diff_section = (
            f'#### Original Entry\n\n```text\n{before_text}\n```\n\n'
            f'#### Proposed Update\n\n```text\n{proposed_text.strip()}\n```\n'
        )
    else:
        apply_addition_to_docx(target_docx, section, locator, proposed_text)
        action_label = 'New Entry'
        diff_section = f'#### Proposed New Entry\n\n```text\n{proposed_text.strip()}\n```\n'

    fidelity_output = 'Skipped (--skip-rebuild)'
    if not args.skip_rebuild:
        subprocess.run([sys.executable, 'scripts/extract_docx.py'], check=True)
        res = subprocess.run(
            [sys.executable, 'scripts/verify_fidelity.py'],
            check=True,
            capture_output=True,
            text=True,
        )
        fidelity_output = res.stdout.strip()
        subprocess.run([sys.executable, 'scripts/build_site.py'], check=True)

    meta = {
        'mode': 'pr',
        'branch_name': f'community/{doc_key}-{sec_slug}-{short_id}',
        'commit_message': (
            f'Update {doc_info["label"]} ({section})\n\n'
            f'Action: {action_label}\n'
            f'Block: {block_id}\n'
            f'Submitted-by: {contributor_org}'
        ),
        'title': f'[Community {action_label}] {doc_info["label"]}: {section}',
        'body': (
            f'### Community Directory {action_label}\n\n'
            f'- **Document:** `{doc_info["docx"]}` ({doc_info["label"]})\n'
            f'- **Section:** {section}\n'
            f'- **Block Reference:** `{block_id}`\n'
            f'- **Submitted Affiliation:** {contributor_org}\n'
            f'- **Verification Source / Notes:** {source_note}\n\n'
            f'{diff_section}\n'
            f'#### Automated Pipeline Verification\n\n'
            f'```text\n{fidelity_output}\n```\n\n'
            f'Merging this Pull Request updates both the `.docx` file in `_paper/` and the published site at `https://ykdguide.github.io/directory/`.\n'
        ),
    }

    if args.meta_out:
        with open(args.meta_out, 'w', encoding='utf-8') as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)

    print(f'Applied {ctype} to {target_docx} successfully.')


if __name__ == '__main__':
    main()
