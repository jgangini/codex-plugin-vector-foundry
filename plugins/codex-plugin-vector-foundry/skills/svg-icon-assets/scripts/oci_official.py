"""Extract vector artwork from Oracle's reviewed architecture sources.

The draw.io renderer follows the static M/L/C conversion used by the
SVG Icons catalog builder. It preserves the toolkit's filled layers.
"""
import base64
import hashlib
import json
import math
import re
from urllib.parse import unquote
from xml.etree import ElementTree as ET
import zlib

from svg_prepare import MAX_BYTES, NS, validate_svg

SVG = f"{{{NS}}}"
STENCIL_LIMIT = 64 * 1024
STENCIL_ELEMENTS = {"shape", "foreground", "path", "move", "line", "curve", "fillstroke"}
PATH_OPS = {
    "move": ("M", ("x", "y")),
    "line": ("L", ("x", "y")),
    "curve": ("C", ("x1", "y1", "x2", "y2", "x3", "y3")),
}


def _xml(data):
    if len(data) > MAX_BYTES:
        raise ValueError("Oracle XML exceeds the size limit")
    text = data.decode("utf-8-sig")
    declaration = re.match(r"<\?xml\s+([^?]*)\?>", text)
    body = text
    if declaration:
        encoding = re.search(r"""\bencoding\s*=\s*(['"])(.*?)\1""", declaration[1])
        if encoding and encoding[2].lower() != "utf-8":
            raise ValueError("Expected UTF-8 Oracle XML")
        body = text[declaration.end():]
    if "\0" in body or "<?" in body or re.search(r"<!DOCTYPE|<!ENTITY", body, re.I):
        raise ValueError("Oracle XML contains a declaration or processing instruction")
    return ET.fromstring(text)


def _verify(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Oracle source SHA-256 does not match the catalog")


def _inflate(value, limit):
    if len(value) > 4 * ((limit + 2) // 3) + 4:
        raise ValueError("Oversized compressed Oracle drawing")
    decoder = zlib.decompressobj(-15)
    try:
        data = decoder.decompress(base64.b64decode(value, validate=True), limit + 1)
    except (ValueError, zlib.error) as error:
        raise ValueError("Invalid compressed Oracle drawing") from error
    if len(data) > limit or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("Invalid or oversized Oracle drawing")
    return unquote(data.decode("utf-8"), errors="strict").encode("utf-8")


def _number(value):
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError("Invalid Oracle drawing coordinate") from error
    if not math.isfinite(number) or abs(number) > 65_536:
        raise ValueError("Unexpected Oracle drawing coordinate")
    return number


def _offset(cell, cells):
    x = y = 0.0
    seen = set()
    while cell is not None:
        identity = cell.get("id")
        if identity in seen:
            raise ValueError("Cyclic Oracle drawing group")
        seen.add(identity)
        geometry = cell.find("mxGeometry")
        if geometry is not None:
            x += _number(geometry.get("x", "0"))
            y += _number(geometry.get("y", "0"))
        cell = cells.get(cell.get("parent"))
    return x, y


def _path_data(path):
    commands = []
    for op in path:
        if op.tag not in PATH_OPS:
            raise ValueError("Unsupported Oracle drawing path operation")
        command, names = PATH_OPS[op.tag]
        values = []
        for name in names:
            value = op.get(name, "")
            _number(value)
            values.append(value)
        commands.append(command + " ".join(values))
    if not commands:
        raise ValueError("Oracle drawing path is empty")
    return " ".join(commands)


def _add_layer(root, cell, shape, style, cells):
    if not shape.startswith("stencil(") or not shape.endswith(")"):
        raise ValueError("Oracle drawing needs a static stencil")
    if style.get("rotation", "0") != "0" or style.get("flipH", "0") != "0" or style.get("flipV", "0") != "0":
        raise ValueError("Rotated or flipped Oracle stencil needs review")
    stencil = _xml(_inflate(shape[8:-1], STENCIL_LIMIT))
    if stencil.tag != "shape" or any(node.tag not in STENCIL_ELEMENTS for node in stencil.iter()):
        raise ValueError("Unsupported Oracle stencil operation")
    geometry = cell.find("mxGeometry")
    if geometry is None:
        raise ValueError("Missing Oracle stencil geometry")
    width = _number(geometry.get("width", "0"))
    height = _number(geometry.get("height", "0"))
    if min(width, height) <= 0:
        raise ValueError("Invalid Oracle stencil dimensions")
    x, y = _offset(cell, cells)
    transform = f"translate({x:g} {y:g}) scale({width / 100:g} {height / 100:g})"
    layer = ET.SubElement(root, SVG + "g", {"transform": transform})
    for path in stencil.iter("path"):
        ET.SubElement(layer, SVG + "path", {
            "d": _path_data(path),
            "fill": style.get("fillColor", "none"),
            "stroke": style.get("strokeColor", "none"),
            "stroke-width": style.get("strokeWidth", "1"),
        })
    if not len(layer):
        raise ValueError("Oracle stencil contains no paths")
    return x, y, x + width, y + height


def _svg_bytes(root):
    output = ET.tostring(root, encoding="utf-8")
    validate_svg(output)
    return output


def _stencil_row(library_bytes, title, expected_sha256):
    library = _xml(library_bytes)
    if library.tag != "mxlibrary" or len(library):
        raise ValueError("Unexpected Oracle draw.io library")
    rows = json.loads(library.text or "null")
    if not isinstance(rows, list) or len(rows) > 512 or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Unexpected Oracle draw.io library entries")
    matches = [row for row in rows if row.get("title") == title and isinstance(row.get("xml"), str)]
    if not matches:
        raise ValueError("Oracle draw.io icon is missing")
    verified = [row for row in matches if hashlib.sha256(row["xml"].encode("utf-8")).hexdigest() == expected_sha256]
    if not verified:
        raise ValueError("Oracle source SHA-256 does not match the catalog")
    if len(verified) != 1:
        raise ValueError("Oracle draw.io icon is ambiguous")
    return verified[0]


def stencil_svg(library_bytes: bytes, title: str, expected_sha256: str) -> bytes:
    """Render a draw.io row after verifying the exact XML string in the catalog."""
    row = _stencil_row(library_bytes, title, expected_sha256)
    model = row["xml"]
    width = _number(row.get("w", "0"))
    height = _number(row.get("h", "0"))
    if min(width, height) <= 0 or max(width, height) > 1024:
        raise ValueError("Oracle drawing is not an individual icon")
    drawing = _xml(model.encode("utf-8") if model.lstrip().startswith("<") else _inflate(model, MAX_BYTES))
    nodes = list(drawing.iter("mxCell"))
    cells = {cell.get("id"): cell for cell in nodes}
    if drawing.tag != "mxGraphModel" or None in cells or len(cells) != len(nodes) or len(cells) > 96:
        raise ValueError("Unexpected Oracle drawing cell model")

    root = ET.Element(SVG + "svg")
    bounds = []
    for cell in cells.values():
        style = dict(field.split("=", 1) for field in cell.get("style", "").split(";") if "=" in field)
        if cell.get("value"):
            if style.get("fillColor", "none") == style.get("strokeColor", "none") == "none":
                continue
            raise ValueError("Oracle drawing contains a painted label")
        if shape := style.get("shape"):
            bounds.append(_add_layer(root, cell, shape, style, cells))
    if not bounds:
        raise ValueError("Oracle drawing contains no stencil layers")
    left = min(box[0] for box in bounds)
    top = min(box[1] for box in bounds)
    right = max(box[2] for box in bounds)
    bottom = max(box[3] for box in bounds)
    root.set("viewBox", f"{left:g} {top:g} {right-left:g} {bottom-top:g}")
    return _svg_bytes(root)


def aidp_svg(diagram_bytes: bytes, expected_sha256: str) -> bytes:
    """Extract the reviewed AIDP symbol from the verified Oracle reference diagram."""
    _verify(diagram_bytes, expected_sha256)
    diagram = _xml(diagram_bytes)
    if diagram.tag != SVG + "svg" or len(diagram) <= 50 or not len(diagram[50]):
        raise ValueError("AIDP symbol is missing from the Oracle diagram")
    group = diagram[50][0]
    if group.tag != SVG + "g" or len(group) != 18 or any(path.tag != SVG + "path" for path in group):
        raise ValueError("Unexpected AIDP symbol in the Oracle diagram")
    root = ET.Element(SVG + "svg", {"viewBox": "412 237 64 64"})
    root.append(group)
    return _svg_bytes(root)
