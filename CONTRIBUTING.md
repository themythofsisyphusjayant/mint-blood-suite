# Contributing to mint-blood-suite

Contributions, bug reports, theme presets, and Linux Mint Xfce compatibility fixes are welcome!

## Prerequisites

- Linux (Mint 21/22 Xfce or Ubuntu 22.04/24.04)
- `clang` 16+, `pkg-config`, `libgtk-3-dev` (for native `blood_ui` FFI)
- [Blood `0.0.28`](https://github.com/anomalyco/blood) (`curl -fsSL https://blood-lang.org/install.sh | sh`)

## Local Verification Gate

Before opening a pull request, make sure every check passes:

```bash
chmod +x mint-xfce/*.sh ui/*.py packaging/*.sh
./mint-xfce/verify.sh
```

That verifies:
- `blood check`
- `blood test`
- `blood lint` (must report `0 lint findings`)
- Shell script syntax (`bash -n`)
- `.desktop` and autostart templates
- Python UI bridge syntax (`py_compile`)
- Live smoke tests across all compiled native Blood binaries

## Guidelines

- Prefer pure Blood (`std`) for all logic, parsing, state, CSS generation, and tests.
- Keep `blood lint` at zero warnings/advisories (`@derive(Copy)` on small value structs, explicit error handling, no unused exports).
- Do **not** add custom cryptography or a custom password manager written in Blood (see [SECURITY_NOTE.md](SECURITY_NOTE.md)).
- Test shell commands without `shell=True` / shell interpolation — pass argv arrays directly.
- When changing UI rendering, verify under Xfce or `xvfb-run` and attach updated screenshots if the layout changed.
