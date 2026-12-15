# Force Curve Library · fc-3.5.2

**Library refresh, 15 December 2026.** Based on the published
[fc-3.5.1](https://github.com/BuddyOG/topre-force-curves/tree/fc-3.5.1).
This package does not update the storefront or the archived preprint.

## Reading the Library

- Tests no longer inherits readouts from the previous chart. Turnaround
  ranges sort by unrounded endpoints, not a rounded display string.
  Narrow screens can reach the filters and dismiss the component tooltip.
- Pending assembly details travel with the affected records, including
  comparison and export context. The method distinguishes commanded
  displacement from verified physical movement and the displayed press
  trace from the two acquired strokes.
- A neutral press trace, inspection accent, numbered markers, five shapes and
  solid/dashed strokes identify comparisons without relying on color. The
  force-wall comparison includes a numeric scale.
  Turnarounds beyond the 4.5 mm plot limit are identified as off scale in
  Detailed view. They do not move the wall.
- Mobile slope labels move above the trace. Small-screen PNGs use a wider rendering surface for readable attribution.
  Incompatible record IDs in shared links are rejected.
- Pinned traces are checked against both packaged strokes. Inconsistent
  traces fall back to the embedded data. Fleet views can also use embedded
  data by design; a snapshot does not necessarily indicate a network failure.

## Viewer and sharing

- On a standalone page, the UN mark returns to that tool at Unreal Keyboards.
  The Library carries the selected tests, record kind and chart with it.
  Embedded tools leave navigation to the surrounding page.

- The studio layout includes light and dark themes, a keyboard and touch
  inspector, selectable legend entries, and mobile-sized controls. A dedicated
  empty-state prompt sits inside the plot. Export uses a light background and
  includes trace identity, evidence and export time.
- **Copy link** preserves the selected tests, chart and record kind. An empty
  selection stays empty after reload. The embedded viewer can synchronize
  selection and height with the approved store origin; standalone use does not
  require the store.
- The combined edition includes EC Switch Explorer cad-04.2. It uses display
  meshes of the Silent slider and housing to show how the switch fits together.
  The animation and simulated controller thresholds are explanatory, not
  measured actuation or reset data. Check the site manifest for the edition.
- In **Section**, choose **Half · ¼ removed** to open the front-right quarter.
  The cuts follow the front and side faces and meet at the switch centerline.
  **Full · ½ removed** takes off the entire front half. The Top preset shows
  the cut footprint, and 3D view shows both faces of the quarter cut.
- The pilot page now fits narrow screens and separates the download links.
  Only its CSS and its entry in the pilot checksum list changed. The six
  other pilot files and all reported results are unchanged.

## Evidence and release checks

No CSV, canonical value, retained run, subjective observation, index definition,
historical manifest or unrelated tool is revised. The
[paper audit](research-paper/AUDIT_2026-12-12.md) documents a session-comparison
correction and descriptive sensitivity checks without altering the archive.

The patch verifier tightens inventory and predecessor checks. Its
`verify . --full` option also regenerates the JavaScript parity report.
See [reproduction](REPRODUCING.md), [local browser checks](BROWSER_ACCEPTANCE.md)
and the [viewer guide](VIEWER_GUIDE.md). For rollback, use the complete
fc-3.5.1 tree, not a mixture of two viewers and their inventories.
