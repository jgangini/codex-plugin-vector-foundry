# Architecture

![GitHub releases supply the Codex marketplace, which installs the SVG Icons skill. The skill reads local catalogs and SVGs or researches a missing icon for review.](assets/arquitectura.png)

Vector Foundry is a skill plugin. The GitHub marketplace points to the plugin package in this repository. Codex loads the skill and runs its Python helper on the machine hosting the session. In a Whiteboard installation that machine is the Codex App Server host.

| Component | Responsibility |
|---|---|
| [Marketplace](../.agents/plugins/marketplace.json) | Registers Vector Foundry and its install path. |
| [Portable manifest](../plugins/codex-plugin-vector-foundry/plugin.json) and Codex compatibility manifest | Describe the same package identity and version. |
| [SVG Icons skill](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/SKILL.md) | Chooses the lookup or research workflow and presents drafts for review. |
| [Offline CLI](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/scripts/icons.py) | Reads catalog snapshots, exports SVGs with provenance, and validates candidate files. |
| [Catalog sources](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/references/catalog-sources.json) | Records hashes of the reviewed source snapshots for traceability. |

The Python helper operates without network access. If an icon is missing, the host agent can research source pages and prepare a local candidate. The index preserves existing IDs and supports hash-checked reuse of a separately provided Whiteboard asset pack. The plugin has no access to the Whiteboard drawing state. The visual-agent enablement and publishing of diagrams are integration steps in Whiteboard.
