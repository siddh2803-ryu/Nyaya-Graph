# Security Policy

## Scope & Trust Model

NyayaGraph ([https://github.com/siddh2803-ryu/Nyaya-Graph](https://github.com/siddh2803-ryu/Nyaya-Graph)) is designed to detect tampered or forged judicial PDFs while respecting citizen privacy:

- **Zero Disk Retention for Verification**: Uploaded PDFs sent to `POST /api/verify` are processed in volatile memory (`BytesIO` / PyMuPDF stream) and are never persisted to disk.
- **Key Custody Separation**: Bench private signing keys (`secrets/bench_keys_private.json`) are excluded via `.gitignore` and generated with `0600` permissions; public verification relies strictly on `seed/bench_keys_public.json` and the `bench_keys` registry.
- **Deterministic Verification**: The verification pipeline executes without external LLM calls, preventing prompt-injection or non-deterministic verdict drift.
- **Upload Bounds**: PDFs are bounded to `10 MB` (`MAX_FILE_BYTES`) and `50` pages (`MAX_PAGE_COUNT`) in `services/api/app/verify/verifier.py`.

---

## Reporting a Vulnerability

If you discover a cryptographic bypass, verification false-negative (e.g., a tampered PDF returning `GREEN`), key-custody issue, or XSS/injection vulnerability:

1. **Do not** open a public issue with exploit details.
2. Contact the maintainer directly via GitHub (`@siddh2803-ryu`) or email (`siddh2803@gmail.com`) with reproduction steps and affected commit hash.
3. Include sample test vectors or redacted PDF fixtures where applicable so the issue can be reproduced and patched quickly.
