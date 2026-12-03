"""Prepare static vector assets. Python standard library; no browser or network."""
import hashlib
import math
import re
import xml.etree.ElementTree as ET

NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
MAX_BYTES = 2 * 1024 * 1024
SAFE_TAGS = set('svg g defs path rect line polyline polygon circle ellipse title desc linearGradient radialGradient stop clipPath mask pattern use style filter feGaussianBlur feOffset feBlend feColorMatrix feComposite feFlood feMerge feMergeNode feDropShadow'.lower().split())
WHITE = {'white', '#fff', '#ffffff', 'rgb(255,255,255)', 'rgb(255, 255, 255)'}
BLACK = {'black', '#000', '#000000', 'rgb(0,0,0)'}

def local(node):
    return node.tag.rsplit('}', 1)[-1]

def validate_svg(data, *, allow_dimensions=False):
    if len(data) > MAX_BYTES or re.search(br'<!DOCTYPE|<!ENTITY', data, re.I):
        raise ValueError('SVG oversized or contains a document type/entity')
    root = ET.fromstring(data)
    if root.tag != '{' + NS + '}svg':
        raise ValueError('Expected SVG with its standard namespace')
    view_box = root.get('viewBox')
    if view_box is None and allow_dimensions:
        dimensions = [root.get('width', ''), root.get('height', '')]
        if all(re.fullmatch(r'(?:\d+(?:\.\d*)?|\.\d+)(?:px)?', n) for n in dimensions):
            view_box = '0 0 ' + ' '.join(n.removesuffix('px') for n in dimensions)
    box = [float(n) for n in (view_box or '').replace(',', ' ').split()]
    if len(box) != 4 or not all(math.isfinite(n) for n in box) or min(box[2:]) <= 0:
        raise ValueError('Invalid viewBox')
    if sum(1 for _ in root.iter()) > 20000:
        raise ValueError('Too many SVG elements')
    for node in root.iter():
        if not node.tag.startswith('{' + NS + '}') or local(node).lower() not in SAFE_TAGS:
            raise ValueError('Unsupported SVG element: ' + local(node))
        values = []
        for key, value in node.attrib.items():
            attr = key.rsplit('}', 1)[-1].lower()
            if attr.startswith('on') or attr in ('src', 'base'):
                raise ValueError('Active/external SVG attribute')
            if attr == 'href' and not re.fullmatch(r'#[A-Za-z0-9_][\w:./-]*', value):
                raise ValueError('Only local SVG references are supported')
            values.append(value)
        if local(node) == 'style':
            values.append(node.text or '')
        for value in values:
            if re.search(r'@import|@font-face|expression\s*\(|javascript\s*:|https?\s*:|data\s*:', value, re.I) or '\\' in value:
                raise ValueError('Active, escaped or external SVG/CSS value')
            for url in re.findall(r'url\s*\(([^)]*)\)', value, re.I):
                if not re.fullmatch(r'[\s\"\']*#[A-Za-z0-9_][\w:./-]*[\s\"\']*', url):
                    raise ValueError('Only local paint references are supported')
    return root

def declarations(text):
    return dict((k.strip(), v.strip()) for k, v in (piece.split(':', 1) for piece in text.split(';') if ':' in piece))

def class_styles(root):
    result = {}
    for node in root.iter('{' + NS + '}style'):
        for selectors, body in re.findall(r'([^{}]+)\{([^{}]*)\}', re.sub(r'/\*.*?\*/', '', node.text or '', flags=re.S)):
            for selector in selectors.split(','):
                selector = selector.strip()
                if re.fullmatch(r'\.[\w-]+', selector):
                    result.setdefault(selector[1:], {}).update(declarations(body))
    return result

def effective(node, inherited, styles):
    value = dict(inherited)
    for key in ('fill', 'stroke', 'opacity', 'fill-opacity'):
        if key in node.attrib:
            value[key] = node.attrib[key]
    for cls in node.get('class', '').split():
        value.update(styles.get(cls, {}))
    value.update(declarations(node.get('style', '')))
    return value

def inline_styles(root):
    sheets=list(root.iter('{'+NS+'}style'))
    for sheet in sheets:
        css=re.sub(r'/\*.*?\*/','',sheet.text or '',flags=re.S)
        if re.sub(r'[^{}]+\{[^{}]*\}','',css).strip():
            raise ValueError('Complex CSS requires review')
        for selectors,_ in re.findall(r'([^{}]+)\{([^{}]*)\}',css):
            if any(not re.fullmatch(r'\.[\w-]+',s.strip()) for s in selectors.split(',')):
                raise ValueError('Complex CSS selectors require review')
    styles=class_styles(root)
    properties={'fill','stroke','fill-rule','clip-rule','opacity','fill-opacity','stroke-opacity','stroke-width','stroke-linecap','stroke-linejoin','stroke-miterlimit','stroke-dasharray','stroke-dashoffset','display','visibility','stop-color','stop-opacity','color','vector-effect','filter','clip-path','mask','paint-order'}
    count=0
    for node in root.iter():
        own={}
        for cls in node.get('class','').split():own.update(styles.get(cls,{}))
        own.update(declarations(node.get('style','')))
        if own:
            count+=1
            for key,value in own.items():
                if key in properties:
                    node.set(key,value.removesuffix('!important').strip())
            other={k:v for k,v in own.items() if k not in properties}
            if other:node.set('style',';'.join(k+':'+v for k,v in other.items()))
            else:node.attrib.pop('style',None)
    for parent in root.iter():
        for child in list(parent):
            if child in sheets:parent.remove(child)
    return count

def identity_transform(value):
    if not value:return True
    pieces=re.findall(r'([A-Za-z]+)\s*\(([^)]*)\)',value)
    if not pieces or re.sub(r'[A-Za-z]+\s*\([^)]*\)','',value).strip():return False
    expected={'translate':[(0,),(0,0)],'scale':[(1,),(1,1)],'matrix':[(1,0,0,1,0,0)],'rotate':[(0,)]}
    try:return all(tuple(float(x) for x in re.split(r'[\s,]+',args.strip())) in expected.get(name,[]) for name,args in pieces)
    except ValueError:return False

def geometry(root):
    styles = class_styles(root)
    shapes = []
    def visit(node, inherited, hidden=False):
        props = effective(node, inherited, styles)
        props['__transformed'] = inherited.get('__transformed', False) or not identity_transform(node.get('transform'))
        hidden = hidden or local(node) in ('defs', 'clipPath', 'mask', 'pattern')
        if not hidden and local(node) in ('path', 'rect', 'circle', 'ellipse', 'polygon', 'polyline', 'line', 'use'):
            shapes.append((node, props))
        for child in node:
            visit(child, props, hidden)
    visit(root, {'fill':'black', 'stroke':'none'})
    return shapes

def canvas_rect(node, box):
    if local(node) != 'rect' or node.get('transform'):
        return False
    def number(key, default):
        value = node.get(key, str(default))
        return float(value[:-2] if value.endswith('px') else value)
    try:
        x, y, w, h = box
        return all(abs(a-b) < 0.001 for a,b in zip((number('x',0),number('y',0),number('width',-1),number('height',-1)),(x,y,w,h)))
    except ValueError:
        return False

def prepare_svg(data, profile='standard'):
    original_sha256 = hashlib.sha256(data).hexdigest()
    if len(data) > MAX_BYTES or re.search(br'<!ENTITY', data, re.I):
        raise ValueError('Oversized SVG or entity declaration')
    # Known legacy public SVG declaration only; no internal subset or entity expansion.
    data = re.sub(br'<!DOCTYPE\s+svg\s+PUBLIC\s+[\"\']-//W3C//DTD SVG 1[.]1//EN[\"\']\s+[\"\']http://www[.]w3[.]org/Graphics/SVG/1[.]1/DTD/svg11[.]dtd[\"\']\s*>', b'', data)
    if re.search(br'<!DOCTYPE', data, re.I):
        raise ValueError('Unsupported document declaration')
    root = ET.fromstring(data)
    rights = []
    for node in root.iter():
        if local(node).lower() in ('rights', 'copyright', 'copyrightnotice', 'license'):
            notice = ' '.join(''.join(node.itertext()).split())
            if notice and notice not in rights:
                if len(notice) > 4000 or len(rights) >= 20:
                    raise ValueError('Rights notices require manual review')
                rights.append(notice)
    removed_metadata = 0
    editor_namespaces = ('{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}', '{http://ns.adobe.com/AdobeIllustrator/10.0/}', '{http://www.inkscape.org/namespaces/inkscape}')
    for parent in list(root.iter()):
        for child in list(parent):
            if local(child) == 'metadata' or child.tag.startswith(editor_namespaces):
                parent.remove(child)
                removed_metadata += 1
        for attr in list(parent.attrib):
            if attr.startswith(editor_namespaces):
                del parent.attrib[attr]
    inferred_viewbox = False
    if 'viewBox' not in root.attrib:
        dimensions = [root.get(key,'').removesuffix('px') for key in ('width','height')]
        if all(re.fullmatch(r'\d+(?:\.\d+)?', value) and float(value)>0 for value in dimensions):
            root.set('viewBox', '0 0 '+' '.join(dimensions))
            inferred_viewbox = True
    # Reject active content before interpreting styles or modifying geometry.
    validate_svg(ET.tostring(root, encoding='utf-8'))
    styles_inlined=inline_styles(root)
    box = list(map(float, root.get('viewBox').replace(',', ' ').split()))
    removed = []
    parents = {child:parent for parent in root.iter() for child in parent}
    if profile in ('aws-plate','aws-category-plate'):
        for group in list(root.iter('{'+NS+'}g')):
            if group.get('id','').startswith('Icon-Architecture-BG/') and any(canvas_rect(n,box) for n in group.iter()):
                parents[group].remove(group)
                removed.append({'kind':'aws-official-background-layer','tag':'g','fill':group.get('fill')})
    shapes = geometry(root)
    category=profile=='aws-category-plate' or (profile=='aws-plate' and any((n.text or '').startswith('Icon-Architecture-Category/') for n in root.iter('{'+NS+'}title')))
    if category and len(shapes)>2 and box==[0.,0.,90.,90.]:
        plate=next(((n,p) for n,p in shapes[:2] if local(n)=='rect' and [n.get(k) for k in ('x','y','width','height')]==['5','5','80','80']),None)
        border=next(((n,p) for n,p in shapes[:2] if local(n)=='rect' and [n.get(k) for k in ('x','y','width','height')]==['1','1','88','88'] and p.get('stroke')=='#879196' and p.get('fill')=='none'),None)
        if plate and border:
            parents[plate[0]].remove(plate[0]);parents[border[0]].remove(border[0])
            removed.append({'kind':'aws-category-plate-and-frame','tag':'rect','fill':plate[1].get('fill')})
            shapes=geometry(root)
    if shapes:
        node, props = shapes[0]
        fill = props.get('fill', '').lower()
        # Full-canvas plates only. Internal white symbols are never globally erased.
        if not props.get('__transformed') and canvas_rect(node, box) and fill != 'none' and (fill in WHITE or profile in ('aws-plate','aws-category-plate','skill-icons-plate')):
            parents[node].remove(node)
            removed.append({'kind':'canvas-plate','tag':'rect','fill':fill})
    if profile == 'oci-outline':
        shapes = geometry(root)
        colored = any(p.get('fill','').lower() not in WHITE | {'none'} for _,p in shapes)
        if colored:
            for node, props in shapes:
                if props.get('fill','').lower() in WHITE and props.get('stroke','none').lower() in ('none',''):
                    parents[node].remove(node)
                    removed.append({'kind':'oci-white-underlay','tag':local(node),'fill':props['fill']})
    remaining = geometry(root)
    if not remaining:
        raise ValueError('No artwork remains after removing the canvas plate')
    # A second painted canvas plate means the layering needs review, not another guess.
    for node, props in remaining:
        if not props.get('__transformed') and canvas_rect(node, box) and props.get('fill','none').lower() != 'none':
            raise ValueError('Full-canvas artwork requires review')
    colors = {p.get(key,'none').lower() for _,p in remaining for key in ('fill','stroke')} - {'none'}
    contrast = 'dark-background' if colors and colors <= WHITE else ('light-background' if colors and colors <= BLACK else 'review-on-both')
    root.set('preserveAspectRatio', 'xMidYMid meet')
    for notice in rights:
        ET.SubElement(root, '{' + NS + '}desc').text = 'Source rights notice: ' + notice
    output = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    validate_svg(output)
    return output, {'profile':profile,'removed':removed,'metadata_removed':removed_metadata,'rights_notices':rights,'styles_inlined':styles_inlined,'viewbox_from_dimensions':inferred_viewbox,'contrast':contrast,'source_sha256':original_sha256}
