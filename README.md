<p align="center"><img src="docs/assets/portada.png" width="224" alt="A small foundry robot forging a cyan vector curve"></p>

<h3 align="center">Vector Foundry</h3>

<p align="center">Cloud service and region catalogs, SVG icon lookup, and a review workflow for missing vectors.</p>

<p align="center"><a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=flat-square"></a> <a href="plugins/codex-plugin-vector-foundry/plugin.json"><img alt="Plugin version 0.1.3" src="https://img.shields.io/badge/plugin-0.1.3-blue?style=flat-square"></a></p>

<p align="center"><strong>Technologies</strong></p>
<p align="center"><a href="https://www.python.org/"><img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-blue?style=flat-square"></a> <a href="https://learn.chatgpt.com/docs/cli"><img alt="Codex CLI" src="https://img.shields.io/badge/Codex-CLI-blue?style=flat-square"></a></p>

## Quick start

Vector Foundry works in a regular Codex session or as a standalone Python helper. To install the skill, use Codex CLI and Python 3.11 or later. Register the public marketplace, then add the plugin.

```sh
codex plugin marketplace add https://github.com/jgangini/codex-plugin-vector-foundry.git
codex plugin add codex-plugin-vector-foundry@vector-foundry
```

Open a Codex session with the skill and ask it to resolve a cloud service and region, or export a generic Lucide SVG for a slide, interface or diagram. You can also run the helper with Python from a checkout. [Tutorial](docs/tutorial.md)

## Integrations

Vector Foundry provides catalog lookup and SVG preparation. A host application can use the results alongside its own canvas or workflow. [Whiteboard integration](docs/tutorial.md#whiteboard-integration)

## Catalog coverage

The plugin contains 795 service records, 455 region and zone records, and an offline icon index. It bundles Lucide and five UPL-licensed OCI vectors from Oracle OKIT. For the rest of its verified provider catalog, it fetches AWS, Azure, Google Cloud and OCI assets from their official packages and caches the verified archives for offline reuse. Reicon contributes 2,630 searchable UI icon references with direct links to the official icon pages. [Asset notices](THIRD-PARTY-NOTICES.md)

## Documentation

- [Architecture](docs/architecture.md)
- [Testing](docs/testing.md)
- [Installation and first SVG](docs/tutorial.md)
