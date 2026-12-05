# Install and use Vector Foundry

## Codex CLI

Use Codex CLI and Python 3.11 or later. Register the public marketplace and install the skill.

```sh
codex plugin marketplace add https://github.com/jgangini/codex-plugin-vector-foundry.git
codex plugin add codex-plugin-vector-foundry@vector-foundry
codex plugin list --marketplace vector-foundry
```

To keep a fixed version, pass --ref with a published release tag with the marketplace add command. In a Codex session with Vector Foundry enabled, ask for the service ID, icon ID and region for Oracle Object Storage in commercial Chicago. The result identifies the service and the commercial region us-chicago-1.

For a presentation, ask for a generic workflow icon in SVG. Vector Foundry can export the bundled Lucide asset and its provenance. If a suitable vector is missing, use the [research and candidate workflow](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/references/obtaining-missing-assets.md) to prepare one for review.

## Standalone Python

From a checkout, query the catalog or export a generic icon with Python 3.11 or later.

```sh
python3 plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/scripts/icons.py region us-central1-a --provider gcp
python3 plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/scripts/icons.py fetch --library lucide --name workflow --out ./exports
```

On Windows, replace python3 with py -3.11. The commands return the GCP zone and its parent region, and write the Lucide workflow SVG with its provenance, respectively.

To explore additional UI icons, search the local Reicon reference index.

```sh
python3 plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/scripts/icons.py search "sort down" --library reicon
```

Open the returned source to compare its available weights. Review attribution and validate any chosen SVG through the [Reicon workflow](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/references/reicon.md).

To export a vendor icon from this checkout, use its catalog ID:

```sh
python3 plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/scripts/icons.py fetch --library aws --name amazon-api-gateway --out ./exports
```

The command downloads the official AWS archive on first use and records the source and SHA-256 hashes. Subsequent calls reuse the cache. Use the offline option for cached sources only, or the cache directory option to choose where verified archives are kept. Azure and current Google Cloud SVGs are also exported as published. OCI draw.io stencils are converted to SVG and AIDP is extracted from an official Oracle reference diagram. Search for the `okit-` names to use the five bundled Oracle OKIT vectors offline.

## Whiteboard integration

Register the marketplace on the Codex App Server host using the same Codex profile as Whiteboard. Whiteboard lists installed plugins and uses the service lookup when its visual profile exposes the tool. Ask Whiteboard Assistant to draw Oracle Object Storage using Vector Foundry. The agent resolves the service and Whiteboard uses the corresponding SVG from its catalog. Direct catalog export uses the standalone workflow above. The [SVG Icons skill](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/SKILL.md) also accepts an existing authorized SVG pack.

## Updates

Refresh the Git marketplace, install the available package, and verify the installed version.

```sh
codex plugin marketplace upgrade vector-foundry
codex plugin add codex-plugin-vector-foundry@vector-foundry
codex plugin list --marketplace vector-foundry
```

For a marketplace pinned to a tag, register the newly reviewed tag before installing the updated package. Keep the prior reviewed tag for rollback.
