# Testing

Run the repository tests on Windows with Python 3.11.

```powershell
py -3.11 -m unittest discover -s tests -v
```

On Linux run python3 -m unittest discover -s tests -v. The tests use synthetic SVGs and a temporary directory. They check catalog resolution, provenance, asset mismatches, manifest parity and unsafe SVG rejection. Reicon tests check the digest of the upstream website index, offline lookup, and the reference-only export boundary. Synthetic archives also exercise official download, offline reuse, integrity failure and host restrictions.

For the complete development check on Windows, run scripts/arch-preflight.ps1 before editing and scripts/arch-postflight.ps1 after editing. Install the marketplace into a clean temporary Codex profile and confirm the plugin can be read and its packaged skill and helpers work. Refresh the marketplace only when testing an update.
