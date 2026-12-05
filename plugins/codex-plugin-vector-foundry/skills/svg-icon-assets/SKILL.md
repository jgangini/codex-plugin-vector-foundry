---
name: svg-icon-assets
description: Find UI icon references and cloud service names, regions, zones and SVG icons for OCI, AWS, Azure and Google Cloud. Reuse valid local vectors, or research authoritative sources and prepare a new SVG candidate for approval.
---

# SVG Icons

Locate the directory that contains this SKILL.md. Run its scripts/icons.py with Python 3.11 or later. Use Python 3 on Linux and py -3.11 on Windows.

```bash
python3 <skill>/scripts/icons.py service "Oracle Object Storage"
python3 <skill>/scripts/icons.py region "Chicago" --provider oci
python3 <skill>/scripts/icons.py search "Amazon API Gateway" --library aws
python3 <skill>/scripts/icons.py search "sort down" --library reicon
python3 <skill>/scripts/icons.py fetch --library lucide --name workflow --out ./exports
python3 <skill>/scripts/icons.py validate ./drafts/my-icon.svg
```

- Resolve aliases and use provider filters. If a service or location query is ambiguous, show the matching IDs and ask for the intended option before using it. A zone result includes its parent region when the source catalog has one.
- Use the returned icon name, library and variant. Prefer current over legacy for new designs. Use Lucide for generic concepts.
- Lucide and five Oracle OKIT SVGs ship with the plugin. Search identifies them as bundled. For verified provider entries, run fetch with the listed library and exact name. It obtains official AWS, Azure, Google Cloud or OCI packages directly, records hashes and provenance, and caches the verified archive. Use --offline to limit export to bundled or cached sources.
- Use Reicon for additional UI icon references. Search by name or category and use the returned official icon page to compare the available weights. Before acquiring or adapting a chosen SVG, follow [the Reicon source and attribution guide](references/reicon.md) and validate the candidate.
- AWS, Azure and Google Cloud originals retain their bytes. OCI draw.io shapes are labeled converted vectors and AIDP is labeled an extracted vector. Prefer current Google Cloud icons. Use --allow-legacy only when restoring old diagrams.
- If an entry has no verified automatic source, consult the official page and use the candidate workflow below. Keep approved legacy packs optional through --asset-pack. The search and audit commands remain offline.
- Only Lucide supports color and size overrides. Keep vendor geometry and original bytes when exporting from an authorized pack or an official SVG archive.

## Research and prepare missing SVGs

Follow [the candidate workflow](references/obtaining-missing-assets.md) when a matching vector is unavailable or the user requests an original icon. Use the host's web research capability to verify URLs and sources. Save independent draft files, verify them with validate, and present the real preview and downloadable SVG. Keep source, permissions and derivation with the draft and get approval before incorporating it into a catalog.

To integrate SVGs, use an image element for isolated assets and a descriptive label outside the icon. Decorative images should have empty alternative text. Check the contrast against the actual canvas theme.
