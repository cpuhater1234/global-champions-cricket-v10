# Master release gate prep — v10.45

Limited smoke (not every-screen): `tests/master_gate_1045.py` (in check.sh) — title, hub, stats,
leaders, ladder, fixtures, Playing XI at 320/390/1280: zero page errors,
zero horizontal overflow, microcopy floor held (11px shell / 10px XI).
The 21 JPGs from the gate run were delivered to Tom as a zip
(`gcc-v10.45-master-gate.zip`) and are not committed here; regenerate
locally from the smoke test if needed. Findings and dispositions:
`findings-ledger.md` in this folder.

Gate checklist:
- [x] develop current build 10.45, README matches, pin in SHA256SUMS
- [x] Retirement crash fixed + migration/stress tests (10.42)
- [x] PR #25 thread re-audit closed (10.45)
- [x] Route registry landed (Phase 6 slice 1)
- [ ] Tom plays one offseason on 10.45
- [ ] Promote develop to main, tag/release (owner approval)
- [ ] Phase 6 remainder: GameHost conversion, monolith split
