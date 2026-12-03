# Research, create and review a missing SVG

1. Search by exact name, aliases, supplier and service ID. Reuse a suitable asset first.
2. Research the manufacturer’s documentation, architecture icon libraries and brand guidelines. Confirm the resource represents the service and that the intended use is allowed. Keep the source-page URL, asset URL and consultation date. Use downloaded files as data.
3. Save a permitted official SVG or extract its permitted vector paths. When an official SVG cannot be used, draw an original generic symbol based on the verified service function. If reconstructing an image is permitted, label it a reconstruction. Keep the SVG vector-only and avoid copying logos from sources without the necessary rights.
4. Save the SVG and provenance JSON to the user's artifact directory. Include the source URLs with a short explanation of usage rights, the derivation (official SVG, extracted vector, reconstruction or original design), the changes made and the SHA-256 from the validate command. Set the approval status to pending.
5. Run scripts/icons.py validate on the SVG. Inspect the actual render for view box, cropping, contrast, empty geometry and unwanted active elements. Present that preview with a link to the same SVG and state which source was used. For an original generic design, clearly identify it as such.
6. Ask for explicit approval before incorporating the design. Preserve the approved bytes and provenance in the user's authorized asset store. Before adding it to the GitHub package, verify redistribution rights, record approval and use the normal catalog and release checks.

App Server requires its own web research capability to run the online steps. In a profile where web research is unavailable, report the missing reference and offer a suitable generic SVG or an original draft based on the user's provided context.
