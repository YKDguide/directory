import hashlib
import json
import os
import zipfile
import xml.etree.ElementTree as ET

NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W_VAL = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val'
W_ID = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}id'


def short_hash(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()[:16]


def parse_paragraph_node(p_elem):
    raw_parts = []
    editable_parts = []
    for elem in p_elem.iter():
        tag = elem.tag.split('}')[-1]
        if tag == 't' and elem.text:
            raw_parts.append(elem.text)
            editable_parts.append(elem.text)
        elif tag == 'tab':
            raw_parts.append('\t')
            editable_parts.append('\t')
        elif tag == 'br':
            editable_parts.append('\n')

    full_text = ''.join(raw_parts)
    editable_text = ''.join(editable_parts)

    # Strip trailing page numbers on TOC entries formatted as "Title\tPageNum"
    if '\t' in full_text:
        title, _, pagenum = full_text.rpartition('\t')
        if pagenum.strip().isdigit():
            full_text = title.strip()
            editable_text = title.strip()

    return full_text.strip(), editable_text.strip()


def walk_container(elem, elements_list, part_name, counters, footnote_id=None, current_section_ref=None):
    if current_section_ref is None:
        current_section_ref = ['General']

    tag = elem.tag.split('}')[-1]
    if tag == 'p':
        p_idx = counters['p']
        counters['p'] += 1
        full_text, editable_text = parse_paragraph_node(elem)
        if full_text:
            pPr = elem.find('w:pPr', NS)
            pStyle = pPr.find('w:pStyle', NS) if pPr is not None else None
            style_val = pStyle.attrib.get(W_VAL) if pStyle is not None else None

            if style_val in ('Heading1', 'Heading2', 'Title'):
                current_section_ref[0] = full_text

            locator = {
                'part': part_name,
                'kind': 'p',
                'index': p_idx,
                'sha256': short_hash(editable_text),
            }
            if footnote_id is not None:
                locator['footnote_id'] = footnote_id

            elements_list.append({
                'type': 'paragraph',
                'style': style_val,
                'text': full_text,
                'editable_text': editable_text,
                'section': current_section_ref[0],
                'locator': locator,
            })
    elif tag == 'tbl':
        tbl_idx = counters['tbl']
        counters['tbl'] += 1
        rows = []
        cell_hashes = []
        for r in elem.findall('.//w:tr', NS):
            row = []
            row_hashes = []
            for c in r.findall('.//w:tc', NS):
                c_texts = [t.text for t in c.findall('.//w:t', NS) if t.text]
                cell_val = ''.join(c_texts)
                row.append(cell_val)
                row_hashes.append(short_hash(cell_val))
            rows.append(row)
            cell_hashes.append(row_hashes)

        locator = {
            'part': part_name,
            'kind': 'tbl',
            'index': tbl_idx,
            'cell_hashes': cell_hashes,
        }
        if footnote_id is not None:
            locator['footnote_id'] = footnote_id

        elements_list.append({
            'type': 'table',
            'rows': rows,
            'section': current_section_ref[0],
            'locator': locator,
        })
    elif tag in ('sdt', 'sdtContent', 'body', 'footnote'):
        for child in elem:
            ctag = child.tag.split('}')[-1]
            if ctag in ('p', 'tbl', 'sdt', 'sdtContent'):
                walk_container(
                    child,
                    elements_list,
                    part_name,
                    counters,
                    footnote_id=footnote_id,
                    current_section_ref=current_section_ref,
                )


def process_docx(file_path, doc_prefix):
    elements = []
    section_ref = ['Introduction']

    with zipfile.ZipFile(file_path) as z:
        xml_content = z.read('word/document.xml')
        tree = ET.fromstring(xml_content)
        body = tree.find('w:body', NS)
        doc_counters = {'p': 0, 'tbl': 0}
        walk_container(
            body,
            elements,
            'word/document.xml',
            doc_counters,
            footnote_id=None,
            current_section_ref=section_ref,
        )

        if 'word/footnotes.xml' in z.namelist():
            fn_tree = ET.fromstring(z.read('word/footnotes.xml'))
            fn_elements = []
            fn_section_ref = ['Footnotes and References']
            for fn in fn_tree.findall('.//w:footnote', NS):
                fn_id = fn.attrib.get(W_ID)
                if fn_id not in ('-1', '0'):
                    fn_counters = {'p': 0, 'tbl': 0}
                    walk_container(
                        fn,
                        fn_elements,
                        'word/footnotes.xml',
                        fn_counters,
                        footnote_id=fn_id,
                        current_section_ref=fn_section_ref,
                    )
            if fn_elements:
                elements.append({
                    'type': 'paragraph',
                    'style': 'Heading1',
                    'text': 'Footnotes and References',
                    'editable_text': 'Footnotes and References',
                    'section': 'Footnotes and References',
                    'synthetic': True,
                    'locator': None,
                })
                elements.extend(fn_elements)

    for idx, item in enumerate(elements):
        item['block_id'] = f'{doc_prefix}-{idx:04d}'

    return elements


if __name__ == '__main__':
    os.makedirs('_site_data', exist_ok=True)

    doc1_path = '_paper/2026 YK_Regional_Directory Draft.docx'
    doc2_path = '_paper/Yukon-Kuskokwim Delta Housing Resources Guide & Directory (YK Directory) Jan. 27 2026.docx'

    data1 = process_docx(doc1_path, 'dir')
    data2 = process_docx(doc2_path, 'guide')

    with open('_site_data/regional_directory.json', 'w', encoding='utf-8') as f:
        json.dump(data1, f, indent=2, ensure_ascii=False)

    with open('_site_data/housing_guide.json', 'w', encoding='utf-8') as f:
        json.dump(data2, f, indent=2, ensure_ascii=False)

    print(f'Extracted {len(data1)} blocks from Regional Directory.')
    print(f'Extracted {len(data2)} blocks from Housing Resources Guide.')
