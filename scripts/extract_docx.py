import hashlib
import json
import os
import posixpath
import shutil
import zipfile
import xml.etree.ElementTree as ET

NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W_VAL = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val'
W_ID = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}id'
A_NS = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
R_EMBED = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed'
REL_NS = '{http://schemas.openxmlformats.org/package/2006/relationships}'
EMU_PER_INCH = 914400

# Browser-renderable raster and vector formats copied into the published site
WEB_IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.bmp'}

# Published site root (served by GitHub Pages) and media location inside it
SITE_ROOT = 'docs'
MEDIA_SUBDIR = 'media'


def load_image_relationships(z, part_name):
    """Map relationship IDs to image paths inside the .docx archive for one XML part."""
    part_dir, part_file = posixpath.split(part_name)
    rels_path = posixpath.join(part_dir, '_rels', part_file + '.rels')
    if rels_path not in z.namelist():
        return {}
    rels = ET.fromstring(z.read(rels_path))
    mapping = {}
    for rel in rels.iter(REL_NS + 'Relationship'):
        if not rel.attrib.get('Type', '').endswith('/image'):
            continue
        if rel.attrib.get('TargetMode') == 'External':
            continue
        target = posixpath.normpath(posixpath.join(part_dir, rel.attrib['Target']))
        mapping[rel.attrib['Id']] = target
    return mapping


def collect_drawings(elem, found):
    """Collect wp:inline / wp:anchor drawings in document order, skipping mc:Fallback copies."""
    for child in elem:
        lname = child.tag.split('}')[-1]
        if lname == 'Fallback':
            # Legacy fallback renderings duplicate the primary mc:Choice content
            continue
        if lname in ('inline', 'anchor'):
            found.append(child)
            continue
        collect_drawings(child, found)


def extract_paragraph_images(p_elem, image_ctx):
    if image_ctx is None:
        return []
    drawings = []
    collect_drawings(p_elem, drawings)
    images = []
    for drawing in drawings:
        blip = next(drawing.iter(A_NS + 'blip'), None)
        if blip is None:
            continue
        rid = blip.attrib.get(R_EMBED)
        archive_path = image_ctx['rels'].get(rid)
        if not archive_path:
            continue
        ext = posixpath.splitext(archive_path)[1].lower()
        if ext not in WEB_IMAGE_EXTS:
            print(f'WARNING: Skipping non-web image format {archive_path}')
            continue

        extent = drawing.find('{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent')
        width_in = height_in = None
        if extent is not None:
            try:
                width_in = round(int(extent.attrib['cx']) / EMU_PER_INCH, 2)
                height_in = round(int(extent.attrib['cy']) / EMU_PER_INCH, 2)
            except (KeyError, ValueError):
                pass

        doc_pr = drawing.find('{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr')
        alt = ''
        if doc_pr is not None:
            alt = (doc_pr.attrib.get('descr') or doc_pr.attrib.get('title') or '').strip()

        file_name = posixpath.basename(archive_path)
        image_ctx['used'][archive_path] = file_name
        images.append({
            'src': f"{MEDIA_SUBDIR}/{image_ctx['prefix']}/{file_name}",
            'alt': alt,
            'width_in': width_in,
            'height_in': height_in,
        })
    return images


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


def walk_container(elem, elements_list, part_name, counters, footnote_id=None, current_section_ref=None, image_ctx=None):
    if current_section_ref is None:
        current_section_ref = ['General']

    tag = elem.tag.split('}')[-1]
    if tag == 'p':
        p_idx = counters['p']
        counters['p'] += 1
        full_text, editable_text = parse_paragraph_node(elem)
        images = extract_paragraph_images(elem, image_ctx)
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

            block = {
                'type': 'paragraph',
                'style': style_val,
                'text': full_text,
                'editable_text': editable_text,
                'section': current_section_ref[0],
                'locator': locator,
            }
            if images:
                block['images'] = images
            elements_list.append(block)
        elif images:
            # Figure-only paragraph: published as a read-only image block
            elements_list.append({
                'type': 'image',
                'images': images,
                'section': current_section_ref[0],
                'locator': None,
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
                    image_ctx=image_ctx,
                )


def export_media(z, doc_prefix, used_images, site_root=SITE_ROOT):
    """Copy referenced images into <site_root>/media/<doc_prefix>/, replacing stale files."""
    out_dir = os.path.join(site_root, MEDIA_SUBDIR, doc_prefix)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    if not used_images:
        return 0
    os.makedirs(out_dir, exist_ok=True)
    for archive_path, file_name in used_images.items():
        with open(os.path.join(out_dir, file_name), 'wb') as f:
            f.write(z.read(archive_path))
    return len(used_images)


def process_docx(file_path, doc_prefix, media_site_root=None):
    """Extract blocks from a .docx. When media_site_root is set, referenced images are
    copied to <media_site_root>/media/<doc_prefix>/ for publication."""
    elements = []
    section_ref = ['Introduction']

    with zipfile.ZipFile(file_path) as z:
        xml_content = z.read('word/document.xml')
        tree = ET.fromstring(xml_content)
        body = tree.find('w:body', NS)
        doc_counters = {'p': 0, 'tbl': 0}
        used_images = {}
        doc_image_ctx = {
            'prefix': doc_prefix,
            'rels': load_image_relationships(z, 'word/document.xml'),
            'used': used_images,
        }
        walk_container(
            body,
            elements,
            'word/document.xml',
            doc_counters,
            footnote_id=None,
            current_section_ref=section_ref,
            image_ctx=doc_image_ctx,
        )

        if 'word/footnotes.xml' in z.namelist():
            fn_tree = ET.fromstring(z.read('word/footnotes.xml'))
            fn_elements = []
            fn_section_ref = ['Footnotes and References']
            fn_image_ctx = {
                'prefix': doc_prefix,
                'rels': load_image_relationships(z, 'word/footnotes.xml'),
                'used': used_images,
            }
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
                        image_ctx=fn_image_ctx,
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

        if media_site_root:
            count = export_media(z, doc_prefix, used_images, media_site_root)
            print(f'Exported {count} images for {doc_prefix}.')

    for idx, item in enumerate(elements):
        item['block_id'] = f'{doc_prefix}-{idx:04d}'

    return elements


if __name__ == '__main__':
    os.makedirs('_site_data', exist_ok=True)

    doc1_path = '_paper/2026 YK_Regional_Directory Draft.docx'
    doc2_path = '_paper/Yukon-Kuskokwim Delta Housing Resources Guide & Directory (YK Directory) Jan. 27 2026.docx'

    data1 = process_docx(doc1_path, 'dir', media_site_root=SITE_ROOT)
    data2 = process_docx(doc2_path, 'guide', media_site_root=SITE_ROOT)

    with open('_site_data/regional_directory.json', 'w', encoding='utf-8') as f:
        json.dump(data1, f, indent=2, ensure_ascii=False)

    with open('_site_data/housing_guide.json', 'w', encoding='utf-8') as f:
        json.dump(data2, f, indent=2, ensure_ascii=False)

    print(f'Extracted {len(data1)} blocks from Regional Directory.')
    print(f'Extracted {len(data2)} blocks from Housing Resources Guide.')
