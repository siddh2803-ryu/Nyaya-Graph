#!/usr/bin/env python3
"""
NyayaGraph Idempotent Demo Seed Loader

Implements ADM-04 and Section 14.2 strictly:
- Loads seeded bench DLHC-DB-04
- Seeds actors (one Court Issuer, two Lawyers, one Platform Admin)
- Seeds Case A: Demolition stay case with 3 orders (#101, #102, #103)
- Seeds Case B: Bail surety case with 1 order (#101 BAIL_GRANTED)
- Seeds Live Demo Case: Empty case ready for live demo issuance
- Idempotent: safe to run multiple times with identical state outcome
"""

import json
import os
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "services" / "api"))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.db.session import DATABASE_URL, connect_args, Base
from app.db.models import install_append_only_triggers
from app.crypto.canonical import canonicalise
from app.crypto.merkle import compute_leaf_hash, rfc6962_merkle_tree_hash
from app.crypto.signing import sign_message, signature_to_base64
from app.crypto.payload import build_issuance_payload, to_canonical_json_bytes
from app.dag.integrity import compute_node_hash, GENESIS_PARENT_HASH
from app.pdf.stamp import generate_stamped_order_pdf

PRIVATE_KEYS_FILE = REPO_ROOT / "secrets" / "bench_keys_private.json"
PUBLIC_KEYS_FILE = REPO_ROOT / "seed" / "bench_keys_public.json"
ORDERS_DIR = REPO_ROOT / "data" / "orders"


def seed_database():
    engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    print("=== Loading NyayaGraph Seed Data ===")

    # 1. Load bench private and public keys
    if not PRIVATE_KEYS_FILE.exists():
        print("Generating bench keys via gen_keys.py...")
        from scripts.gen_keys import generate_and_save_keys
        generate_and_save_keys()

    with open(PRIVATE_KEYS_FILE, "r") as f:
        priv_keys = json.load(f)
    with open(PUBLIC_KEYS_FILE, "r") as f:
        pub_keys = json.load(f)

    # Insert bench keys into DB
    for pk in pub_keys:
        db.execute(text("""
            INSERT OR REPLACE INTO bench_keys (
                bench_id, court_name, ed25519_public_key_hex,
                key_status, valid_from, valid_to, revoked_at, created_at
            ) VALUES (
                :bench_id, :court_name, :ed25519_public_key_hex,
                :key_status, :valid_from, :valid_to, :revoked_at, CURRENT_TIMESTAMP
            )
        """), pk)

    # 2. Seed Actors (Section 14.2)
    actors = [
        {
            "id": "actor-issuer-dlhc-04",
            "role": "ISSUER",
            "display_name": "Registrar, Delhi High Court (DB-IV)",
            "bench_id": "DLHC-DB-04",
            "bar_id": None,
        },
        {
            "id": "actor-lawyer-9921",
            "role": "LAWYER",
            "display_name": "Adv. Vikram Malhotra",
            "bench_id": None,
            "bar_id": "ADV-DL-9921",
        },
        {
            "id": "actor-lawyer-4410",
            "role": "LAWYER",
            "display_name": "Adv. Priya Sharma",
            "bench_id": None,
            "bar_id": "ADV-DL-4410",
        },
        {
            "id": "actor-admin-01",
            "role": "ADMIN",
            "display_name": "Platform Administrator",
            "bench_id": None,
            "bar_id": None,
        },
    ]

    for a in actors:
        db.execute(text("""
            INSERT OR REPLACE INTO actors (id, role, display_name, bench_id, bar_id, created_at)
            VALUES (:id, :role, :display_name, :bench_id, :bar_id, CURRENT_TIMESTAMP)
        """), a)

    # 3. Seed Cases (Section 14.2)
    cases = [
        {
            "case_cnr": "DLHC01-048291-2026",
            "case_title": "Ramesh Kumar vs. Municipal Corporation of Delhi & Ors.",
            "court_name": "High Court of Delhi",
            "bench_id": "DLHC-DB-04",
            "parties": json.dumps({"petitioner": "Ramesh Kumar", "respondent": "Municipal Corporation of Delhi & Ors."}),
            "lawyers": ["actor-lawyer-9921", "actor-lawyer-4410"],
        },
        {
            "case_cnr": "DLHC01-073190-2026",
            "case_title": "State vs. Aman Verma & Anr.",
            "court_name": "High Court of Delhi",
            "bench_id": "DLHC-DB-04",
            "parties": json.dumps({"prosecution": "State (NCT of Delhi)", "applicant": "Aman Verma"}),
            "lawyers": ["actor-lawyer-9921"],
        },
        {
            "case_cnr": "DLHC01-088210-2026",
            "case_title": "Sunil Mehra vs. Delhi Development Authority & Ors.",
            "court_name": "High Court of Delhi",
            "bench_id": "DLHC-DB-04",
            "parties": json.dumps({"petitioner": "Sunil Mehra", "respondent": "Delhi Development Authority"}),
            "lawyers": ["actor-lawyer-9921"],
        },
    ]

    for c in cases:
        db.execute(text("""
            INSERT OR REPLACE INTO cases (case_cnr, case_title, court_name, bench_id, parties, created_at)
            VALUES (:case_cnr, :case_title, :court_name, :bench_id, :parties, CURRENT_TIMESTAMP)
        """), {
            "case_cnr": c["case_cnr"],
            "case_title": c["case_title"],
            "court_name": c["court_name"],
            "bench_id": c["bench_id"],
            "parties": c["parties"],
        })
        for lid in c["lawyers"]:
            db.execute(text("""
                INSERT OR IGNORE INTO case_lawyers (case_cnr, actor_id, created_at)
                VALUES (:cnr, :aid, CURRENT_TIMESTAMP)
            """), {"cnr": c["case_cnr"], "aid": lid})

    # Helper function to issue order deterministically
    def seed_order(
        case_cnr: str,
        case_title: str,
        court_name: str,
        bench_id: str,
        order_id: str,
        state_effect: str,
        issued_at_iso: str,
        parent_order_id: str = None,
        parent_node_hash: str = GENESIS_PARENT_HASH,
        raw_clauses: list = None,
    ) -> str:
        # Check if order already seeded
        exists = db.execute(text("SELECT node_hash FROM orders WHERE order_id = :oid"), {"oid": order_id}).scalar()
        if exists:
            return exists

        processed_clauses = []
        leaf_hashes_bytes = []
        for idx, c in enumerate(raw_clauses):
            # Fixed deterministic salt for seed repeatability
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
        node_hash = compute_node_hash(root_hex, parent_node_hash, state_effect, issued_at_iso)

        bench_priv = priv_keys[bench_id]["ed25519_private_key_hex"]
        payload = build_issuance_payload(
            case_cnr=case_cnr,
            order_id=order_id,
            bench_id=bench_id,
            merkle_root_hex=root_hex,
            parent_node_hash_hex=parent_node_hash,
            state_effect=state_effect,
            issued_at_iso=issued_at_iso,
        )
        sig_bytes = sign_message(to_canonical_json_bytes(payload), bench_priv)
        sig_b64 = signature_to_base64(sig_bytes)

        # Generate official stamped PDF
        pdf_bytes = generate_stamped_order_pdf(
            case_cnr=case_cnr,
            case_title=case_title,
            court_name=court_name,
            bench_id=bench_id,
            order_id=order_id,
            state_effect=state_effect,
            issued_at_iso=issued_at_iso,
            merkle_root_hex=root_hex,
            parent_node_hash_hex=parent_node_hash,
            signature_b64=sig_b64,
            clauses=processed_clauses,
        )

        ORDERS_DIR.mkdir(parents=True, exist_ok=True)
        with open(ORDERS_DIR / f"{order_id}.pdf", "wb") as f:
            f.write(pdf_bytes)

        # Insert order
        db.execute(text("""
            INSERT INTO orders (
                order_id, case_cnr, bench_id, state_effect, merkle_root,
                parent_node_hash, node_hash, signature, signed_payload_version,
                issued_at, issued_by, created_at
            ) VALUES (
                :order_id, :case_cnr, :bench_id, :state_effect, :merkle_root,
                :parent_node_hash, :node_hash, :signature, 1,
                :issued_at, 'actor-issuer-dlhc-04', CURRENT_TIMESTAMP
            )
        """), {
            "order_id": order_id,
            "case_cnr": case_cnr,
            "bench_id": bench_id,
            "state_effect": state_effect,
            "merkle_root": root_hex,
            "parent_node_hash": parent_node_hash,
            "node_hash": node_hash,
            "signature": sig_b64,
            "issued_at": issued_at_iso,
        })

        if parent_order_id:
            db.execute(text("""
                INSERT INTO order_parents (order_id, parent_order_id, created_at)
                VALUES (:order_id, :parent_id, CURRENT_TIMESTAMP)
            """), {"order_id": order_id, "parent_id": parent_order_id})

        for pc in processed_clauses:
            db.execute(text("""
                INSERT INTO clauses (
                    order_id, clause_index, clause_type, display_text,
                    canonical_text, salt, leaf_hash, created_at
                ) VALUES (
                    :order_id, :idx, :type, :text, :c14n, :salt, :leaf_hash, CURRENT_TIMESTAMP
                )
            """), {
                "order_id": order_id,
                "idx": pc["index"],
                "type": pc["type"],
                "text": pc["display_text"],
                "c14n": pc["canonical_text"],
                "salt": pc["salt"],
                "leaf_hash": pc["leaf_hash"],
            })

        db.execute(text("""
            INSERT INTO events (id, type, ref_id, payload, created_at)
            VALUES (:id, 'ORDER_ISSUED', :ref_id, :payload, CURRENT_TIMESTAMP)
        """), {
            "id": os.urandom(16).hex(),
            "ref_id": order_id,
            "payload": json.dumps({"order_id": order_id, "case_cnr": case_cnr, "issued_at": issued_at_iso}),
        })

        return node_hash

    # 4. Seed Orders for Case A (Demolition Stay Case, 3 orders)
    case_a_cnr = "DLHC01-048291-2026"
    case_a_title = "Ramesh Kumar vs. Municipal Corporation of Delhi & Ors."

    # Order #101 (ORD-2026-1012-01)
    clauses_101 = [
        {"type": "HEADER_META", "text": "IN THE HIGH COURT OF DELHI AT NEW DELHI\nW.P.(C) 8821/2026\nBEFORE HON'BLE DIVISION BENCH IV"},
        {"type": "FACTS", "text": "The petitioner is a small shopkeeper who asserts possession of property situated at Karol Bagh since 1998 under valid allotment."},
        {"type": "SUBMISSIONS", "text": "Learned counsel submits that MCD issued a sudden 24-hour demolition notice without issuing a statutory show-cause notice under Section 343 DMC Act."},
        {"type": "OPERATIVE_DIRECTIVE", "text": "Ad-interim stay on demolition of premises granted subject to deposit of Rs. 5,00,000 with the Registrar General within 7 days."},
        {"type": "OTHER", "text": "Notice issued to respondents returnable on 15.11.2026. Compliance report to be filed 3 days before next hearing."},
    ]
    node_101 = seed_order(
        case_cnr=case_a_cnr, case_title=case_a_title, court_name="High Court of Delhi",
        bench_id="DLHC-DB-04", order_id="ORD-2026-1012-01", state_effect="INTERIM_STAY_GRANTED",
        issued_at_iso="2026-10-12T10:30:00Z", parent_order_id=None,
        parent_node_hash=GENESIS_PARENT_HASH, raw_clauses=clauses_101
    )

    # Order #102 (ORD-2026-1015-01)
    clauses_102 = [
        {"type": "HEADER_META", "text": "IN THE HIGH COURT OF DELHI AT NEW DELHI\nW.P.(C) 8821/2026\nBEFORE HON'BLE DIVISION BENCH IV"},
        {"type": "FACTS", "text": "Application CM No. 1204/2026 filed by petitioner seeking modification of the pre-deposit surety condition."},
        {"type": "SUBMISSIONS", "text": "Petitioner demonstrates extreme financial hardship due to seasonal market shutdown."},
        {"type": "OPERATIVE_DIRECTIVE", "text": "Order dated 12.10.2026 modified: deposit amount reduced to Rs. 2,00,000, payable within 10 days from today."},
        {"type": "OTHER", "text": "All other directions and conditions of order dated 12.10.2026 shall remain unaltered."},
    ]
    node_102 = seed_order(
        case_cnr=case_a_cnr, case_title=case_a_title, court_name="High Court of Delhi",
        bench_id="DLHC-DB-04", order_id="ORD-2026-1015-01", state_effect="STAY_MODIFIED",
        issued_at_iso="2026-10-15T10:30:00Z", parent_order_id="ORD-2026-1012-01",
        parent_node_hash=node_101, raw_clauses=clauses_102
    )

    # Order #103 (ORD-2026-1018-02)
    clauses_103 = [
        {"type": "HEADER_META", "text": "IN THE HIGH COURT OF DELHI AT NEW DELHI\nW.P.(C) 8821/2026\nBEFORE HON'BLE DIVISION BENCH IV"},
        {"type": "FACTS", "text": "Status report submitted by Registry confirming no deposit was made within the modified timeline."},
        {"type": "FINDINGS", "text": "Having failed to comply with the conditional order, the petitioner has forfeited equitable protection of this Court."},
        {"type": "OPERATIVE_DIRECTIVE", "text": "Interim stay granted on 12.10.2026 and modified on 15.10.2026 is hereby VACATED with immediate effect."},
        {"type": "OTHER", "text": "MCD is at liberty to proceed in accordance with law. List on 15.11.2026."},
    ]
    seed_order(
        case_cnr=case_a_cnr, case_title=case_a_title, court_name="High Court of Delhi",
        bench_id="DLHC-DB-04", order_id="ORD-2026-1018-02", state_effect="STAY_VACATED",
        issued_at_iso="2026-10-18T10:30:00Z", parent_order_id="ORD-2026-1015-01",
        parent_node_hash=node_102, raw_clauses=clauses_103
    )

    # 5. Seed Orders for Case B (Bail Surety Case, Section 14.2)
    case_b_cnr = "DLHC01-073190-2026"
    case_b_title = "State vs. Aman Verma & Anr."
    clauses_bail = [
        {"type": "HEADER_META", "text": "IN THE HIGH COURT OF DELHI AT NEW DELHI\nBail Appln. 1104/2026\nBEFORE HON'BLE SINGLE BENCH"},
        {"type": "FACTS", "text": "Application under Section 439 CrPC (corresponding to Section 483 of Bharatiya Nagarik Suraksha Sanhita, 2023) seeking regular bail in FIR No. 402/2025 PS Preet Vihar under Section 420 IPC."},
        {"type": "SUBMISSIONS", "text": "Applicant has been in custody for 11 months; chargesheet has been filed and investigation is complete."},
        {"type": "OPERATIVE_DIRECTIVE", "text": "Regular bail granted to the applicant Aman Verma on furnishing personal bond of Rs. 50,000 with one surety of like amount to the satisfaction of the Trial Court."},
        {"type": "OTHER", "text": "Applicant shall surrender his passport and shall not leave NCT of Delhi without prior permission of the Trial Court."},
    ]
    seed_order(
        case_cnr=case_b_cnr, case_title=case_b_title, court_name="High Court of Delhi",
        bench_id="DLHC-DB-04", order_id="ORD-2026-1014-01", state_effect="BAIL_GRANTED",
        issued_at_iso="2026-10-14T11:00:00Z", parent_order_id=None,
        parent_node_hash=GENESIS_PARENT_HASH, raw_clauses=clauses_bail
    )

    db.commit()
    db.close()
    print("✓ Successfully loaded all seed data for Case A, Case B, and Live Demo.")


if __name__ == "__main__":
    seed_database()
