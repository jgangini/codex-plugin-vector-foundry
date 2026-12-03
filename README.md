<p align="center"><img src="docs/assets/portada.png" width="224" alt="A small foundry robot forging a cyan vector curve"></p>

<h3 align="center">Vector Foundry</h3>

<p align="center">Cloud service and region catalogs, SVG icon lookup, and a review workflow for missing vectors.</p>

<p align="center"><a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=flat-square"></a> <a href="plugins/codex-plugin-vector-foundry/plugin.json"><img alt="Plugin version 0.1.0" src="https://img.shields.io/badge/plugin-0.1.0-blue?style=flat-square"></a></p>

<p align="center"><strong>Technologies</strong></p>
<p align="center"><a href="https://www.python.org/"><img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-blue?style=flat-square"></a> <a href="https://learn.chatgpt.com/docs/app-server"><img alt="Codex App Server" src="https://img.shields.io/badge/Codex-App%20Server-blue?style=flat-square"></a></p>

## Quick start

With Codex CLI and GitHub access to this repository, register the marketplace, then add the plugin.

```sh
codex plugin marketplace add https://github.com/jgangini/codex-plugin-vector-foundry.git
codex plugin add codex-plugin-vector-foundry@vector-foundry
```

In Whiteboard, register it on the host running Codex App Server. The Plugins catalog lists and manages packages installed on that host. The first install runs on the host. The visual agent needs a separate change to enable the plugin and its web capability. See the [installation tutorial](docs/tutorial.md).

## Catalog coverage

The plugin contains 795 service records, 455 region and zone records, and an offline index of 5,309 SVG variants covering 4,637 names. Lucide vectors are bundled. Vendor and branded icons can be found by name and source, and reused from a matching authorized asset pack. [Asset notices](THIRD-PARTY-NOTICES.md)

## Documentation

- [Architecture](docs/architecture.md)
- [Testing](docs/testing.md)
- [Installation and first SVG](docs/tutorial.md)
