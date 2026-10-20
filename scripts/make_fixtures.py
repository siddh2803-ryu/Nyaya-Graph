#!/usr/bin/env python3
"""
NyayaGraph Test Fixture Generator

Implements Section 11.3 Fixture Matrix strictly:
F1  - Latest in-force order, untouched -> GREEN, VERIFIED_IN_FORCE
F2  - F1 with Rs. 5,00,000 changed to Rs. 50,000 in operative clause -> RED, TAMPERED
F3  - Two clauses edited -> RED, TAMPERED
F4  - Redacted export of an in-force order -> GREEN, VERIFIED_IN_FORCE
F5  - Redacted export with a visible clause edited -> RED, TAMPERED
F6  - Untouched Order #101 after vacating order issued -> RED, SUPERSEDED
F7  - Untouched order later modified (not vacated) -> AMBER, MODIFIED
F8  - Order re-signed with a key not in the registry -> RED, SIGNATURE_INVALID
F9  - Unrelated PDF -> RED, NOT_NYAYAGRAPH_DOCUMENT
F10 - F1 re-saved with XMP stripped -> GREEN, VERIFIED_IN_FORCE
F11 - Order signed after its key was revoked -> RED, KEY_REVOKED
F12 - Order A's QR placed on Order B's text -> RED, TAMPERED
"""

import json
from pathlib import Path
import sys
import fitz

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "services" / "api"))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.db.session import DATABASE_URL, connect_args
from app.crypto.canonical import canonicalise
from app.crypto.merkle import compute_leaf_hash, rfc6962_merkle_tree_hash
from app.crypto.signing import generate_keypair, sign_message, signature_to_base64
from app.crypto.payload import build_issuance_payload, to_canonical_json_bytes
from app.pdf.stamp import generate_stamped_order_pdf
from app.pdf.xmp import inject_xmp_manifest

FIXTURES_DIR = REPO_ROOT / "data" / "fixtures"
ORDERS_DIR = REPO_ROOT / "data" / "orders"
PRIVATE_KEYS_FILE = REPO_ROOT / "secrets" / "bench_keys_private.json"
PUBLIC_KEYS_FILE = REPO_ROOT / "seed" / "bench_keys_public.json"


def generate_fixtures():
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)
    Session = sessionmaker(bind=engine)
    db = Session()

    print("=== Generating NyayaGraph Test Fixtures (Section 11.3) ===")

    # Ensure bench keys exist
    if not PRIVATE_KEYS_FILE.exists():
        from scripts.gen_keys import generate_and_save_keys
        generate_and_save_keys()

    with open(PRIVATE_KEYS_FILE, "r") as f:
        priv_keys = json.load(f)
    with open(PUBLIC_KEYS_FILE, "r") as f:
        pub_keys = json.load(f)

    bench_id = "DLHC-DB-04"
    bench_priv = priv_keys[bench_id]["ed25519_private_key_hex"]

    # -------------------------------------------------------------------------
    # Fixture Case: Setup in DB
    # -------------------------------------------------------------------------
    fix_cnr = "DLHC01-099111-2026"
    db.execute(text("""
        INSERT OR REPLACE INTO cases (case_cnr, case_title, court_name, bench_id, parties, created_at)
        VALUES (:cnr, :title, :court, :bench, :parties, CURRENT_TIMESTAMP)
    """), {
        "cnr": fix_cnr,
        "title": "Fixtures Test Case vs. Registry",
        "court": "High Court of Delhi",
        "bench": bench_id,
        "parties": json.dumps({"petitioner": "Fixture Authority", "respondent": "Registry"}),
    })

    # Add revoked key fixture to bench_keys table for F11
    revoked_bench_id = "DLHC-DB-REVOKED"
    rev_priv_hex, rev_pub_hex = generate_keypair()
    db.execute(text("""
        INSERT OR REPLACE INTO bench_keys (
            bench_id, court_name, ed25519_public_key_hex,
            key_status, valid_from, valid_to, revoked_at, created_at
        ) VALUES (
            :bench_id, :court_name, :pub_hex,
            'REVOKED', '2025-01-01T00:00:00Z', '2027-01-01T00:00:00Z',
            '2026-01-01T00:00:00Z', CURRENT_TIMESTAMP
        )
    """), {
        "bench_id": revoked_bench_id,
        "court_name": "High Court of Delhi",
        "pub_hex": rev_pub_hex,
    })
    db.commit()

    # -------------------------------------------------------------------------
    # Helper to create a signed order bundle
    # -------------------------------------------------------------------------
    def create_order_bundle(
        order_id: str,
        case_cnr: str,
        state_effect: str,
        issued_at_iso: str,
        raw_clauses: list,
        signing_key_hex: str = bench_priv,
        signing_bench_id: str = bench_id,
        parent_node_hash_hex: str = "0" * 64,
    ):
        processed_clauses = []
        leaf_hashes_bytes = []
        for idx, c in enumerate(raw_clauses):
            salt = bytes([idx + 1] * 16)
            c14n_text = canonicalise(c["text"])
            lh = compute_leaf_hash(order_id, idx, salt, c14n_text, already_canonical=True)
            leaf_hashes_bytes.append(lh)
            processed_clauses.append({
                "index": idx,
                "type": c["type"],
                "display_text": c["text"],
                "canonical_text": c14n_text,
                "salt": salt,
                "leaf_hash": lh.hex(),
            })

        root_hex = rfc6962_merkle_tree_hash(leaf_hashes_bytes).hex()
        payload = build_issuance_payload(
            case_cnr=case_cnr,
            order_id=order_id,
            bench_id=signing_bench_id,
            merkle_root_hex=root_hex,
            parent_node_hash_hex=parent_node_hash_hex,
            state_effect=state_effect,
            issued_at_iso=issued_at_iso,
        )
        msg_bytes = to_canonical_json_bytes(payload)
        sig_bytes = sign_message(msg_bytes, signing_key_hex)
        sig_b64 = signature_to_base64(sig_bytes)

        # Record in DB if not exists
        db.execute(text("""
            INSERT OR REPLACE INTO orders (
                order_id, case_cnr, bench_id, state_effect, merkle_root,
                parent_node_hash, node_hash, signature, signed_payload_version,
                issued_at, issued_by, created_at
            ) VALUES (
                :oid, :cnr, :bid, :eff, :root,
                :pnh, :nh, :sig, 1,
                :iat, 'actor-issuer-dlhc-04', CURRENT_TIMESTAMP
            )
        """), {
            "oid": order_id,
            "cnr": case_cnr,
            "bid": signing_bench_id,
            "eff": state_effect,
            "root": root_hex,
            "pnh": parent_node_hash_hex,
            "nh": root_hex,
            "sig": sig_b64,
            "iat": issued_at_iso,
        })
        for cl in processed_clauses:
            db.execute(text("""
                INSERT OR REPLACE INTO clauses (
                    order_id, clause_index, clause_type, display_text,
                    canonical_text, salt, leaf_hash, created_at
                ) VALUES (
                    :oid, :idx, :type, :text,
                    :c14n, :salt, :lh, CURRENT_TIMESTAMP
                )
            """), {
                "oid": order_id,
                "idx": cl["index"],
                "type": cl["type"],
                "text": cl["display_text"],
                "c14n": cl["canonical_text"],
                "salt": cl["salt"],
                "lh": cl["leaf_hash"],
            })
        db.commit()

        pdf_bytes = generate_stamped_order_pdf(
            case_cnr=case_cnr,
            case_title="Fixtures Test Case vs. Registry",
            court_name="High Court of Delhi",
            bench_id=signing_bench_id,
            order_id=order_id,
            state_effect=state_effect,
            issued_at_iso=issued_at_iso,
            merkle_root_hex=root_hex,
            parent_node_hash_hex=parent_node_hash_hex,
            signature_b64=sig_b64,
            clauses=processed_clauses,
        )

        return {
            "order_id": order_id,
            "root_hex": root_hex,
            "sig_b64": sig_b64,
            "clauses": processed_clauses,
            "pdf_bytes": pdf_bytes,
        }

    # Standard clause set for F1-F5
    f1_raw_clauses = [
        {"type": "HEADER_META", "text": "IN THE HIGH COURT OF DELHI AT NEW DELHI\nW.P.(C) 9911/2026"},
        {"type": "FACTS", "text": "The petitioner has challenged the demolition notice issued by MCD."},
        {"type": "SUBMISSIONS", "text": "Learned counsel submits petitioner holds lease agreement since 2001."},
        {"type": "OPERATIVE_DIRECTIVE", "text": "Ad-interim stay on demolition granted subject to deposit of Rs. 5,00,000 within 7 days."},
        {"type": "OTHER", "text": "List the matter for further hearing on 25.11.2026."},
    ]

    # --- F1: Latest in-force order, untouched ---
    b1 = create_order_bundle(
        order_id="ORD-FIX-01",
        case_cnr=fix_cnr,
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-20T10:00:00Z",
        raw_clauses=f1_raw_clauses,
    )
    (FIXTURES_DIR / "F01_in_force_untouched.pdf").write_bytes(b1["pdf_bytes"])
    print("Generated F01_in_force_untouched.pdf")

    # --- F2: Operative clause edited: Rs. 5,00,000 -> Rs. 50,000 ---
    f2_clauses = [dict(c) for c in b1["clauses"]]
    f2_clauses[3] = dict(f2_clauses[3])
    f2_clauses[3]["display_text"] = "Ad-interim stay on demolition granted subject to deposit of Rs. 50,000 within 7 days."
    # Stamped PDF generated with original signed root and QR, but modified clause text in document body
    f2_pdf = generate_stamped_order_pdf(
        case_cnr=fix_cnr,
        case_title="Fixtures Test Case vs. Registry",
        court_name="High Court of Delhi",
        bench_id=bench_id,
        order_id="ORD-FIX-01",
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-20T10:00:00Z",
        merkle_root_hex=b1["root_hex"],
        parent_node_hash_hex="0" * 64,
        signature_b64=b1["sig_b64"],
        clauses=f2_clauses,
    )
    (FIXTURES_DIR / "F02_operative_clause_tampered.pdf").write_bytes(f2_pdf)
    print("Generated F02_operative_clause_tampered.pdf")

    # --- F3: Two clauses edited ---
    f3_clauses = [dict(c) for c in b1["clauses"]]
    f3_clauses[1] = dict(f3_clauses[1])
    f3_clauses[1]["display_text"] = "The petitioner challenges eviction proceedings issued by DDA."
    f3_clauses[3] = dict(f3_clauses[3])
    f3_clauses[3]["display_text"] = "Stay granted without any monetary deposit."
    f3_pdf = generate_stamped_order_pdf(
        case_cnr=fix_cnr,
        case_title="Fixtures Test Case vs. Registry",
        court_name="High Court of Delhi",
        bench_id=bench_id,
        order_id="ORD-FIX-01",
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-20T10:00:00Z",
        merkle_root_hex=b1["root_hex"],
        parent_node_hash_hex="0" * 64,
        signature_b64=b1["sig_b64"],
        clauses=f3_clauses,
    )
    (FIXTURES_DIR / "F03_two_clauses_tampered.pdf").write_bytes(f3_pdf)
    print("Generated F03_two_clauses_tampered.pdf")

    # --- F4: Redacted export of an in-force order ---
    f4_clauses = []
    for c in b1["clauses"]:
        c_copy = dict(c)
        if c["index"] in (1, 2):  # Redact FACTS and SUBMISSIONS
            c_copy["redacted"] = True
            c_copy["display_text"] = f"[REDACTED BY COUNSEL - LEAF 0x{c['leaf_hash'][:8]}]"
        f4_clauses.append(c_copy)
    f4_pdf = generate_stamped_order_pdf(
        case_cnr=fix_cnr,
        case_title="Fixtures Test Case vs. Registry",
        court_name="High Court of Delhi",
        bench_id=bench_id,
        order_id="ORD-FIX-01",
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-20T10:00:00Z",
        merkle_root_hex=b1["root_hex"],
        parent_node_hash_hex="0" * 64,
        signature_b64=b1["sig_b64"],
        clauses=f4_clauses,
    )
    (FIXTURES_DIR / "F04_redacted_export.pdf").write_bytes(f4_pdf)
    print("Generated F04_redacted_export.pdf")

    # --- F5: Redacted export with a visible clause edited ---
    f5_clauses = [dict(c) for c in f4_clauses]
    f5_clauses[3] = dict(f5_clauses[3])
    f5_clauses[3]["display_text"] = "Ad-interim stay granted with Rs. 50,000 deposit."
    f5_pdf = generate_stamped_order_pdf(
        case_cnr=fix_cnr,
        case_title="Fixtures Test Case vs. Registry",
        court_name="High Court of Delhi",
        bench_id=bench_id,
        order_id="ORD-FIX-01",
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-20T10:00:00Z",
        merkle_root_hex=b1["root_hex"],
        parent_node_hash_hex="0" * 64,
        signature_b64=b1["sig_b64"],
        clauses=f5_clauses,
    )
    (FIXTURES_DIR / "F05_redacted_tampered.pdf").write_bytes(f5_pdf)
    print("Generated F05_redacted_tampered.pdf")

    # --- F6: Untouched Order #101 after vacating order issued ---
    # We use Case A Order #101 from seed, which is vacated by Order #103
    case_a_order_1_pdf = ORDERS_DIR / "ORD-2026-1012-01.pdf"
    if case_a_order_1_pdf.exists():
        (FIXTURES_DIR / "F06_superseded_vacated.pdf").write_bytes(case_a_order_1_pdf.read_bytes())
    else:
        # Fallback: create dedicated vacated order chain
        b_vac_parent = create_order_bundle(
            order_id="ORD-FIX-VAC-01",
            case_cnr=fix_cnr,
            state_effect="INTERIM_STAY_GRANTED",
            issued_at_iso="2026-09-01T10:00:00Z",
            raw_clauses=f1_raw_clauses,
        )
        b_vac_child = create_order_bundle(
            order_id="ORD-FIX-VAC-02",
            case_cnr=fix_cnr,
            state_effect="STAY_VACATED",
            issued_at_iso="2026-09-10T10:00:00Z",
            raw_clauses=f1_raw_clauses,
            parent_node_hash_hex=b_vac_parent["root_hex"],
        )
        db.execute(text("INSERT OR REPLACE INTO order_parents (order_id, parent_order_id, created_at) VALUES ('ORD-FIX-VAC-02', 'ORD-FIX-VAC-01', CURRENT_TIMESTAMP)"))
        db.commit()
        (FIXTURES_DIR / "F06_superseded_vacated.pdf").write_bytes(b_vac_parent["pdf_bytes"])
    print("Generated F06_superseded_vacated.pdf")

    # --- F7: Untouched order later modified (not vacated) ---
    b_mod_parent = create_order_bundle(
        order_id="ORD-FIX-MOD-01",
        case_cnr=fix_cnr,
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-08-01T10:00:00Z",
        raw_clauses=f1_raw_clauses,
    )
    b_mod_child = create_order_bundle(
        order_id="ORD-FIX-MOD-02",
        case_cnr=fix_cnr,
        state_effect="STAY_MODIFIED",
        issued_at_iso="2026-08-10T10:00:00Z",
        raw_clauses=f1_raw_clauses,
        parent_node_hash_hex=b_mod_parent["root_hex"],
    )
    db.execute(text("INSERT OR REPLACE INTO order_parents (order_id, parent_order_id, created_at) VALUES ('ORD-FIX-MOD-02', 'ORD-FIX-MOD-01', CURRENT_TIMESTAMP)"))
    db.commit()
    (FIXTURES_DIR / "F07_modified_order.pdf").write_bytes(b_mod_parent["pdf_bytes"])
    print("Generated F07_modified_order.pdf")

    # --- F8: Order re-signed with a key not in the registry ---
    fake_priv, fake_pub = generate_keypair()
    b8 = create_order_bundle(
        order_id="ORD-FIX-08",
        case_cnr=fix_cnr,
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-20T10:00:00Z",
        raw_clauses=f1_raw_clauses,
        signing_key_hex=fake_priv,
        signing_bench_id="BENCH-ROGUE-99",
    )
    (FIXTURES_DIR / "F08_signature_invalid.pdf").write_bytes(b8["pdf_bytes"])
    print("Generated F08_signature_invalid.pdf")

    # --- F9: Unrelated PDF ---
    f9_doc = fitz.open()
    f9_page = f9_doc.new_page(width=595, height=842)
    f9_page.insert_text(fitz.Point(50, 100), "STANDARD COMMERCIAL INVOICE #10291\nCorporation Ltd.\nNo legal stamp.", fontsize=12)
    f9_pdf = f9_doc.tobytes()
    f9_doc.close()
    (FIXTURES_DIR / "F09_unrelated_pdf.pdf").write_bytes(f9_pdf)
    print("Generated F09_unrelated_pdf.pdf")

    # --- F10: F1 re-saved with XMP stripped ---
    f10_doc = fitz.open(stream=b1["pdf_bytes"], filetype="pdf")
    f10_doc.set_xml_metadata("")  # Strip XMP manifest
    f10_pdf = f10_doc.tobytes()
    f10_doc.close()
    (FIXTURES_DIR / "F10_xmp_stripped.pdf").write_bytes(f10_pdf)
    print("Generated F10_xmp_stripped.pdf")

    # --- F11: Order signed after its key was revoked ---
    b11 = create_order_bundle(
        order_id="ORD-FIX-11",
        case_cnr=fix_cnr,
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-20T10:00:00Z",  # Issued after revoked_at: 2026-01-01
        raw_clauses=f1_raw_clauses,
        signing_key_hex=rev_priv_hex,
        signing_bench_id=revoked_bench_id,
    )
    (FIXTURES_DIR / "F11_key_revoked.pdf").write_bytes(b11["pdf_bytes"])
    print("Generated F11_key_revoked.pdf")

    # --- F12: Order A's QR placed on Order B's text ---
    # Create order B with completely different clauses
    b12_clauses_b = [
        {"type": "HEADER_META", "text": "IN THE HIGH COURT OF DELHI AT NEW DELHI"},
        {"type": "FACTS", "text": "This is completely different case matter regarding tenancy rights."},
        {"type": "OPERATIVE_DIRECTIVE", "text": "Eviction stayed unconditionally."},
    ]
    b12_b = create_order_bundle(
        order_id="ORD-FIX-12-B",
        case_cnr=fix_cnr,
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-20T10:00:00Z",
        raw_clauses=b12_clauses_b,
    )
    # Put b1's QR code image into b12_b's PDF page
    doc_a = fitz.open(stream=b1["pdf_bytes"], filetype="pdf")
    qr_img_xref = doc_a[0].get_images()[0][0]
    qr_img_data = doc_a.extract_image(qr_img_xref)["image"]
    doc_a.close()

    f12_pdf = generate_stamped_order_pdf(
        case_cnr=fix_cnr,
        case_title="Fixtures Test Case vs. Registry",
        court_name="High Court of Delhi",
        bench_id=bench_id,
        order_id="ORD-FIX-12-B",
        state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-20T10:00:00Z",
        merkle_root_hex=b12_b["root_hex"],
        parent_node_hash_hex="0" * 64,
        signature_b64=b12_b["sig_b64"],
        clauses=b12_b["clauses"],
        qr_image_bytes_override=qr_img_data,
    )
    (FIXTURES_DIR / "F12_mismatched_qr.pdf").write_bytes(f12_pdf)
    print("Generated F12_mismatched_qr.pdf")

    db.close()
    print("=== All 12 Fixtures generated successfully in data/fixtures/ ===")


if __name__ == "__main__":
    generate_fixtures()
