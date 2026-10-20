"""
NyayaGraph XMP Metadata Engine

Implements PDF-03 and selective disclosure redaction metadata strictly per Section 9.4:
- Namespace: https://nyayagraph.local/ns/1.0/
- Property: ng:manifest
- Content: JSON containing signed payload, signature, and clauses with salts and leaf hashes.
- Redacted exports drop display text and salts for hidden clauses, marking them redacted: true.
"""

import json
import re
from typing import Any, Dict, List, Optional
import xml.etree.ElementTree as ET

import fitz  # PyMuPDF

XMP_NAMESPACE = "https://nyayagraph.local/ns/1.0/"
XMP_PREFIX = "ng"


def build_xmp_manifest(
    payload: Dict[str, Any],
    signature_b64: str,
    clauses: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Construct the raw manifest dictionary.
    Each clause dict contains:
      - index (int)
      - type (str)
      - display_text (str) [omitted if redacted]
      - salt (str hex) [omitted if redacted]
      - leaf_hash (str hex)
      - redacted (bool) [optional, true if redacted]
    """
    clean_clauses = []
    for c in clauses:
        is_redacted = bool(c.get("redacted", False))
        item = {
            "index": c["index"],
            "type": c["type"],
            "leaf_hash": c["leaf_hash"],
        }
        if is_redacted:
            item["redacted"] = True
        else:
            item["display_text"] = c["display_text"]
            item["salt"] = c["salt"] if isinstance(c["salt"], str) else c["salt"].hex()
        clean_clauses.append(item)

    return {
        "payload": payload,
        "sig": signature_b64,
        "clauses": clean_clauses,
    }


def inject_xmp_manifest(doc: fitz.Document, manifest: Dict[str, Any]) -> None:
    """
    Embed the manifest JSON into the PDF's XMP metadata packet.
    """
    manifest_json = json.dumps(manifest, ensure_ascii=False)

    # Standard XMP XML packet wrapping ng:manifest
    xmp_xml = f"""<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
  <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
    <rdf:Description rdf:about="" xmlns:ng="{XMP_NAMESPACE}">
      <ng:manifest><![CDATA[{manifest_json}]]></ng:manifest>
    </rdf:Description>
  </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""

    doc.set_xml_metadata(xmp_xml)


def extract_xmp_manifest(doc: fitz.Document) -> Optional[Dict[str, Any]]:
    """
    Extract and parse the ng:manifest JSON from a PDF's XMP packet.
    Returns None if missing or invalid.
    """
    try:
        xmp_str = doc.get_xml_metadata()
        if not xmp_str:
            return None

        # Look for <ng:manifest>...</ng:manifest> (handling CDATA or raw JSON)
        match = re.search(r"<ng:manifest>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</ng:manifest>", xmp_str, re.DOTALL)
        if match:
            json_text = match.group(1).strip()
            return json.loads(json_text)

        # Fallback to direct substring search if namespace prefix varied
        match_fallback = re.search(r"<[^:>]+:manifest>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</[^:>]+:manifest>", xmp_str, re.DOTALL)
        if match_fallback:
            return json.loads(match_fallback.group(1).strip())

        return None
    except Exception:
        return None
