# Development instructions

Keep original HTML and design exports unchanged. Preserve previous releases and version new playable files. Do development on feature branches and review against develop. Promote to main after owner acceptance. Keep the historical game repository separate.

Use contracts/ for shared interface declarations. The engine owns cricket calculations, eligibility, standings and progression. Preserve one canonical delivery ledger and one migration path. Use the existing save adapter and gcc-save-v10 key. Keep automatic saving and recovery. Never put storage access, engine calls, invented statistics or qualification calculations in screen components. Use read-only models and named actions. Preserve keyboard access, 44px targets and nullable statistics.

Run bash scripts/check.sh after changes. Review checksum changes against the intended release. Keep test data synthetic. Report untested scenarios and failing seeds. Do not commit browser profiles, credentials, dependency folders or personal saves.
