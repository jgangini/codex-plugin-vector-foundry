# Install and resolve your first cloud icon

Use the same host and Codex profile as Whiteboard's App Server. The runtime needs Python 3.11 or later for the helper and read access to the GitHub marketplace. An access token stays on the server through the configured Git credential helper. For a fixed installation, add --ref v0.1.0 to the marketplace add command. The command below tracks the marketplace for future updates.

```sh
codex plugin marketplace add https://github.com/jgangini/codex-plugin-vector-foundry.git
codex plugin add codex-plugin-vector-foundry@vector-foundry
codex plugin list --marketplace vector-foundry
```

Whiteboard displays installed plugins in its catalog. Installing a package there makes it available to the App Server profile. The Whiteboard visual agent currently needs an explicit profile change before it can use that package. Adding the plugin does not grant browsing in a restricted profile.

In a Codex session with Vector Foundry enabled, ask for Oracle Object Storage in a commercial Chicago region. The service lookup returns the canonical Oracle name and icon ID. The region lookup can return more than one Chicago match. Ask to confirm the commercial region or supply its exact ID, us-chicago-1.

For offline use, run the examples in [SVG Icons](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/SKILL.md). Supply --asset-pack with an authorized Whiteboard catalog directory to export the package's existing icon bytes. Without that pack, the index can still identify the asset and point to its source. For a missing icon, follow the [research and candidate workflow](../plugins/codex-plugin-vector-foundry/skills/svg-icon-assets/references/obtaining-missing-assets.md).

To update a Git-backed marketplace, refresh its source with codex plugin marketplace upgrade vector-foundry and inspect the reported candidate in Whiteboard. Keep the prior reviewed tag or checkout for rollback. For a marketplace pinned to a tag, register the newly reviewed tag before upgrading the installed plugin.
