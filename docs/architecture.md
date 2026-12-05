# Architecture

![GitHub releases supply the Codex marketplace, which installs the SVG Icons skill. The skill reads local catalogs and SVGs or researches a missing icon for review.](assets/arquitectura.png)

Vector Foundry is a reusable Codex skill with a standalone Python helper. The GitHub marketplace points to the plugin package in this repository. Codex CLI can load the skill locally and a host application can install it in its App Server profile. The illustration shows the App Server integration. Catalog resolution and SVG export can also run directly through the helper.

| Component | Responsibility |
|---|---|
| [Marketplace](../.agents/plugins/marketplace.json) | Registers Vector Foundry and its install path. |
| [Portable manifest](../plugins/codex-plugin-vector-foundry/plugin.json) and Codex compatibility manifest | Describe the same package identity and version. |
| [SVG Icons skill](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/SKILL.md) | Chooses the lookup or research workflow and presents drafts for review. |
| [Offline CLI](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/scripts/icons.py) | Reads catalog snapshots, exports SVGs with provenance, and validates candidate files. |
| [Catalog sources](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/references/catalog-sources.json) | Records hashes of the reviewed source snapshots for traceability. |

Catalog search and bundled exports run offline. A provider export can fetch only an HTTPS archive recorded in the official icon index. The helper verifies the complete archive and the selected source, limits the download and decompression, rejects cross-host redirects and active SVG content, and writes a provenance record with the exported icon. Verified archives can be reused offline. Existing IDs and optional authorized legacy asset packs remain supported. The pinned Reicon index contains names, categories and search tags for offline search and links to the official details for individual review.

If the catalog has no verified direct source for a service, the host agent can consult the official library and prepare a candidate for review. The plugin has no access to the Whiteboard drawing state. The visual-agent enablement and publishing of diagrams are integration steps in Whiteboard.
