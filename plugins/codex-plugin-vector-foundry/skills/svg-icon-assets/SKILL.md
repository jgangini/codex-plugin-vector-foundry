---
name: svg-icon-assets
description: Find cloud service names, regions, zones and SVG icons for OCI, AWS, Azure and Google Cloud. Reuse valid local vectors, or research authoritative sources and prepare a new SVG candidate for approval.
---

# SVG Icons

Locate the directory that contains this SKILL.md. Run its scripts/icons.py with Python 3.11 or later. Use Python 3 on Linux and py -3.11 on Windows.

```bash
python3 <skill>/scripts/icons.py service "Oracle Object Storage"
python3 <skill>/scripts/icons.py region "Chicago" --provider oci
python3 <skill>/scripts/icons.py search "Amazon API Gateway" --library aws
python3 <skill>/scripts/icons.py fetch --library lucide --name workflow --out ./exports
python3 <skill>/scripts/icons.py validate ./drafts/my-icon.svg
```

- Resolve aliases and use provider filters. If a service or location query is ambiguous, show the matching IDs and ask for the intended option before using it. A zone result includes its parent region when the source catalog has one.
- Use the returned icon name, library and variant. Prefer current over legacy for new designs. Use Lucide for generic concepts.
- Lucide SVGs ship with the plugin. Vendor and branded icons are indexed. If an authorized Whiteboard asset pack is available, pass its flat catalog directory to fetch with --asset-pack. Its file must match the recorded SHA-256. Otherwise follow the source link and check its permitted use.
- Use audit to verify bundled SVGs. Passing --asset-pack also checks the indexed assets in the supplied pack. Search and audit are offline.
- Only Lucide supports color and size overrides. Keep vendor geometry and original bytes when exporting from an authorized pack.

## Research and prepare missing SVGs

Follow [the candidate workflow](references/obtaining-missing-assets.md) when a matching vector is unavailable or the user requests an original icon. Use the host's web research capability to verify URLs and sources. Save independent draft files, verify them with validate, and present the real preview and downloadable SVG. Keep source, permissions and derivation with the draft and get approval before incorporating it into a catalog.

To integrate SVGs, use an image element for isolated assets and a descriptive label outside the icon. Decorative images should have empty alternative text. Check the contrast against the actual canvas theme.
