# Contributing to NyayaGraph

Thank you for helping strengthen **NyayaGraph** ([https://github.com/siddh2803-ryu/Nyaya-Graph](https://github.com/siddh2803-ryu/Nyaya-Graph)) in the fight against online judicial and document fraud.

---

## Development Setup

1. Fork and clone the repository:
   ```bash
   git clone https://github.com/siddh2803-ryu/Nyaya-Graph.git
   cd Nyaya-Graph
   cp .env.example .env
   ```
2. Set up the Python API environment and run tests:
   ```bash
   make install-api
   make keys
   make test
   make preflight
   ```
3. Set up the Next.js frontend:
   ```bash
   cd apps/web
   npm install
   npx tsc --noEmit
   ```

---

## Commit & Pull Request Conventions

Use small, focused, single-purpose commits following Conventional Commits:
- `feat(...)`: new fraud-detection checks, UI workflows, or API capabilities
- `fix(...)`: bug fixes in verification, DAG traversal, PDF extraction, or UI
- `docs(...)`: README, threat model, architecture, or API guides
- `test(...)`: unit, integration, or cryptographic vector tests
- `chore(...)`: build, tooling, or configuration updates

Before opening a pull request:
1. Ensure `make test` and `make preflight` pass with zero failures.
2. Ensure `cd apps/web && npx tsc --noEmit` passes.
3. Never commit files in `secrets/`, `.env`, `*.key`, `*.pem`, or `*.db`.
