# Publishing checklist

1. **Reference photo licence.** `images/reference/macbook_pro_internals_reference.png` is a third-party teardown photo. Find the original source (e.g. the iFixit guide it came from). iFixit images are CC BY-NC-SA, which allows this use **with attribution**. Then:
   - fill the credit line in `docs/assumptions_and_sources.md` and under the image in the README and `docs/01_problem_and_objectives.md`;
   - if you cannot find the source or licence, delete the image and its references before publishing.
2. **Username.** Already set to `Angad-The-Thermal-Guy` in `README.md` and the PDF footer.
3. **Create the repo** in GitHub Desktop: File › Add local repository → this folder → "create a repository" → Publish (public). Suggested name: `macbook-heatpipe-cooler-cfd`.
4. **Remove working folders** before the first commit: `_captures/` (raw exports, already copied into `images/`) and any `.lock` / `.bak` files (covered by `.gitignore`).
5. **About box:** "Conjugate heat transfer CFD of a laptop heat-pipe cooler. Ansys Meshing + Fluent, every result cross-checked against hand calculations." Topics: `cfd`, `ansys-fluent`, `heat-transfer`, `thermal-management`, `electronics-cooling`, `cadquery`.
6. **Pin** the repo on your profile.
7. **Check before you defend it in an interview:** the numbers in `results/RESULTS.md`, the meshing story in `docs/05_meshing_story.md`, the Δp story in `docs/07_results.md`, and the open items (mesh study, single precision).
