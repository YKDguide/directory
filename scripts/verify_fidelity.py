import json
import sys
import zipfile
import xml.etree.ElementTree as ET

NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W_ID = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}id'


def verify_file(doc_path, json_path):
    raw_texts = []
    with zipfile.ZipFile(doc_path) as z:
        doc_tree = ET.fromstring(z.read('word/document.xml'))
        raw_texts.extend(t.text for t in doc_tree.findall('.//w:t', NS) if t.text)

        if 'word/footnotes.xml' in z.namelist():
            fn_tree = ET.fromstring(z.read('word/footnotes.xml'))
            for fn in fn_tree.findall('.//w:footnote', NS):
                if fn.attrib.get(W_ID) not in ('-1', '0'):
                    raw_texts.extend(t.text for t in fn.findall('.//w:t', NS) if t.text)

    raw_total_chars = sum(len(t) for t in raw_texts)

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    extracted_chars = 0
    for item in data:
        if item.get('synthetic'):
            continue
        if item['type'] == 'paragraph':
            extracted_chars += len(item['text'])
        elif item['type'] == 'table':
            for row in item['rows']:
                for cell in row:
                    extracted_chars += len(cell)

    ratio = extracted_chars / raw_total_chars if raw_total_chars else 1.0
    print(f'File: {doc_path}')
    print(f'  Raw XML total characters: {raw_total_chars}')
    print(f'  Extracted JSON total characters: {extracted_chars}')
    print(f'  Character Match Ratio: {ratio:.4%}')

    if not (0.985 <= ratio <= 1.005):
        print(f'ERROR: Fidelity ratio {ratio:.4%} outside acceptable bounds for {doc_path}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    verify_file('_paper/2026 YK_Regional_Directory Draft.docx', '_site_data/regional_directory.json')
    verify_file(
        '_paper/Yukon-Kuskokwim Delta Housing Resources Guide & Directory (YK Directory) Jan. 27 2026.docx',
        '_site_data/housing_guide.json',
    )
