# Global Champions Cricket

The current rollback baseline is [Unified 10.4](releases/playable/GCC-Unified-10.4.html). Download the raw HTML to play. For local HTTP testing run `python -m http.server 3000 --bind 127.0.0.1 --directory releases/playable` and open http://127.0.0.1:3000/GCC-Unified-10.4.html. Use a separate browser profile for experiments. Builds on the same origin share career storage.

## Branches

- main holds the 10.4 baseline, tagged v10.4.
- develop collects tested features before release.
- feature/finals-bracket holds the 10.5 engineering preview and Finals contract.
- feature/engine and feature/ui start at the same 10.4 baseline.

## Build and verify

Use Node 22, Python 3.12 and Chromium. From the repository root run

```sh
npm ci --ignore-scripts
python -m pip install playwright==1.55.0
python -m playwright install chromium
bash scripts/check.sh
```

Set CHROMIUM to a local browser executable to use an existing Chromium installation. Tests use disposable contexts and a loopback HTTP server. The saved 2008 test season is synthetic.

Build 14 supplies the bundled game. Build 8 supplies the two extracted modules in src/engine/build8.js. The build scripts apply the integration changes, then add the Screen 13 adapter and embedded styles. Original modular JSX sources are unavailable. The earlier 10.3 checkpoint is releases/playable/GCC-Unified.html. The two original tags identify the same import commit containing both inputs.

Read [the integration contract](contracts/integration.md) and [build reconciliation](docs/reconciliation.md). Historical handoff instructions describe prior work. The current scorecard and Finals bridges cover specific screens. Full GameHost conversion, a complete 19-season stress run and cross-browser testing remain open.
