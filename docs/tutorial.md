# Install and use Vector Foundry

## Codex CLI

Use Codex CLI and Python 3.11 or later. Register the public marketplace and install the skill.

```sh
codex plugin marketplace add https://github.com/jgangini/codex-plugin-vector-foundry.git
codex plugin add codex-plugin-vector-foundry@vector-foundry
codex plugin list --marketplace vector-foundry
```

To keep a fixed version, use --ref v0.1.1 with the marketplace add command. In a Codex session with Vector Foundry enabled, ask for the service ID, icon ID and region for Oracle Object Storage in commercial Chicago. The result identifies the service and the commercial region us-chicago-1.

For a presentation, ask for a generic workflow icon in SVG. Vector Foundry can export the bundled Lucide asset and its provenance. If a suitable vector is missing, use the [research and candidate workflow](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/references/obtaining-missing-assets.md) to prepare one for review.

## Standalone Python

From a checkout, query the catalog or export a generic icon with Python 3.11 or later.

```sh
python3 plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/scripts/icons.py region us-central1-a --provider gcp
python3 plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/scripts/icons.py fetch --library lucide --name workflow --out ./exports
```

On Windows, replace python3 with py -3.11. The commands return the GCP zone and its parent region, and write the Lucide workflow SVG with its provenance, respectively.

## Whiteboard integration

Register the marketplace on the Codex App Server host using the same Codex profile as Whiteboard. Whiteboard lists installed plugins and uses the service lookup when its visual profile exposes the tool. Ask Whiteboard Assistant to draw Oracle Object Storage using Vector Foundry. The agent resolves the service and Whiteboard uses the corresponding SVG from its catalog. To export bytes from another authorized Whiteboard pack with the helper, use the asset pack option described in [SVG Icons](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/SKILL.md).

## Updates

To update a Git-backed marketplace, refresh its source with codex plugin marketplace upgrade vector-foundry and inspect available versions with codex plugin list --marketplace vector-foundry. Keep the prior reviewed tag or checkout for rollback. For a marketplace pinned to a tag, register the newly reviewed tag before upgrading the installed plugin.
