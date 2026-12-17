# EC Parts Builder

EC Parts Builder is a standalone assembly-planning tool for Topre and related
electrostatic-capacitive keyboard parts. It presents one build as component
rows, opens the relevant catalog category when a row is selected, and reports
the compatibility evidence recorded for the resulting assembly.

## EC Parts Builder lib-6.2 · 17 December 2026

[Open on Unreal Keyboards](https://unrealkeyboards.com/pages/topre-ec-parts-library-builder) ·
[Open standalone](https://buddyog.github.io/topre-force-curves/dome-lab-parts.html)

Start blank or choose one of 28 keyboards or three parts kits. A preset loads
parts, not a promise that they work together. The 11 component rows include
a 2u assembly chooser with nine setups. You can edit individual parts afterward.
The three kits start without a dome. Realforce 106U, 108U, 89U and 91U use a
2u assembly instead of a separate spacebar stabilizer.

### Reading the checks

- Check the 1u and 2u assemblies independently. An MX mount specifies the
  keycap interface, not the fit between the slider legs and housing rails.
  Shared manufacturer and manufacturer data are not independent test results.
- A missed press or dead key fails the registration requirement. Deskeys
  and KLC conical springs failed on Topre and Cipulot PCBs. The exclusion
  does not apply to original Topre or DynaCaps springs.
- On both sizes, DynaCaps housings interfere with non-DynaCaps sliders.
  Even the matching slider feels scratchy. Changing a ring cannot correct
  rail interference. The 1u travel estimate is suppressed for this conflict.
- Deskeys 1u adds 0.20 mm to the usual ring thickness. Its 2u housing
  has no verified slider fits. Both Deskeys 2u seat depths are catalog
  estimates, including the 0.70 mm preset total.
- KLC and NovaTouch 2u housings take all eight listed sliders, but Topre
  keycaps may hit their removable crowns. Check keycap clearance separately.
  Standard and Silenced Topre housings need extra stem holes for MX 2u keys.
  The Silenced housing requires 1.00 mm **plus** the slider seat: a Type-S
  slider needs 1.50 mm total. Combined choices describe two rings, not a new SKU.
- HHKB (including Type-S) and Realforce RC1 molded housings follow standard
  Topre 1u and non-silenced 2u rules. MX 2u conversions need stem clearance.
  **RC1 only:** take the plungers from an MX spacebar stabilizer assembly
  and swap them into the RC1 housings. Retain the unique RC1 stabilizer bar.
  Choosing a donor does not remove the RC1 shell. Restore stock reverts
  the plungers. Other spacebar stabilizers are selected by stem type.

### Travel and measured references

The 1u estimate subtracts positive ring preload from nominal slider travel.
Preload is the ring thickness minus the combined slider and housing seats,
floored at zero. A missing or unsupported dimension is not an estimate.
Ring checks do not establish diameter, material behavior or production tolerances.

Force-wall onset is a separate measurement from the reference assembly,
not a physical stop or a cap on geometric travel. All 68 specimen records
retain their full precision. The four Pro 2 presets use the same HHKB Pro 2
45g library sample; Japanese and Type-S variants are not separate tests.
Realforce R2 uses the R2 45g sample. No other generic weight is automatically
matched to a test. No known dome fit exclusions are recorded, which does
not certify a complete build. Unverified fits are not treated as successful tests.

### Reproduction and checks

From a checkout with the predecessor commit available and Node.js 22 or later:

```sh
node tools/ec-parts-builder/build.cjs --check
node tools/ec-parts-builder/test.cjs
```

The Builder-only source is in `tools/ec-parts-builder/`. The build reads
the hash-checked predecessor `9c100ec482064c83fda25bf096aeee308651fb77`
from Git history. Use `--write` instead of `--check` to regenerate both pages
locally. It does not publish or regenerate scientific evidence. Prior generators,
attestations and tests describe their historical releases; the current overlay
is identified in `SITE_RELEASE_MANIFEST.json` and `SHA256SUMS`.

The release candidate passed the 31 starter checks, 48 loose 2u pairs,
30 molded housing/slider checks and all 68 reference mappings. Local Chromium
checks used embedded widths 320, 390, 844 and 1440 and standalone widths 390
and 1440. These are not physical device or hardware tests.
See the [Shopify embed contract](SHOPIFY_EMBED.md).

---

## Historical lib-6.0 and lib-6.1 records

The remaining sections document older versions. In particular, the old
minimum-of-two-limits calculation and positive same-brand fallback do **not**
apply to lib-6.2.

### Historical lib-6.0 scope

The preceding lib-6.0 release contained:

- **9 component rows:** dome, main slider, 1u housing, conical spring,
  silencing ring, keycaps, 2u stabilizer housing, 2u stabilizer slider, and
  spacebar stabilizer;
- **13 keyboard starters** selected from source-backed keyboard records;
- **68 exact dome-specimen measurements** carrying measured collapse force plus
  released Weight Index and Tactility Index values;
- **2 public keycap additions** projected from the larger vendored catalog;
  and
- **338 decision-changing compatibility edges** in the consumer payload.

Its complete **3,403-edge** compatibility configuration remains the historical
audit authority for that tag. The lib-6.0 release notes and Git tag remain
available for exact citation.

Categories without a meaningful build row remain in the source catalog but are
not exposed as unfinished consumer choices.

## Released lib-6.1 scope

The lib-6.1 release expanded the build to 11 rows. A top-level **2u
stabilizer assembly** can load its 2u housing, slider, and separate 2u
silencing ring together; customers can then change those constituent parts
individually, which marks the assembly as modified. Shell-integrated HHKB,
HHKB Type-S, and Realforce RC1 housings are identified as integrated rather
than invented as loose parts.

The release exposes 28 keyboard starters and 4 manufacturer-parts shortcuts.
The owner's September 3, 2026 review supplies the displayed defaults for all
32. The Deskeys, DynaCaps, KLC, and MetaKeebs shortcuts load their selected
ring, MX keycaps, and manufacturer 2u assembly while intentionally loading no
dome. Realforce 106U, 108U, 89U, and 91U intentionally use their selected 2u
assembly in place of a separate spacebar stabilizer. A manufacturer shortcut
still does not claim that every selected relationship has been physically
verified.

Its consumer projection contains **241 decision-changing pair edges**. The
complete 3,570-edge audit closure remains authoritative. Ninety-seven generic
matrix-expanded edges for Deskeys, KLC, and MetaPulse conical springs are not
sent to the browser because the release represents those findings directly
on the affected spring instead.

The 2u ring uses the same calculation as the 1u ring: total ring seat is the
slider seat plus the housing seat, and fit delta is total ring seat minus ring
thickness. Zero is flush, a negative result is compression, and a positive
result is top-out clearance with chatter risk. In a complete DynaCaps
slider-and-housing stack, the manufacturer's published 0.05 mm and 0.25 mm
pre-compression configurations remain visible as measurements but are
informational rather than fit warnings. This exception does not apply to
mixed-brand stacks or other compression values. See the
[lib-6.1 release notes](RELEASE_NOTES_lib-6.1.md) for the ten 2u
assemblies, added NovaTouch parts, Realforce Variable dome, and promotion
boundary.

The release also adds a visible build **Travel** result. It first calculates
the current 1u stack geometry:

```text
total ring seat = slider ring seat + housing ring seat
dome compression = max(0, ring thickness - total ring seat)
ring-adjusted slider travel = slider nominal travel - dome compression
```

When the selected dome resolves to one exact measured specimen, or to one
unambiguous sole measured specimen, its canonical `travel_mm` value is exposed
as **Force-Wall**. If both limits are numeric, the displayed build result is:

```text
Travel = min(ring-adjusted slider travel, Force-Wall)
```

Thus a detected force wall limits Travel only when it occurs before the
ring-adjusted slider limit. The calculation retains canonical values at full
precision and rounds only for display. If no wall was detected, **Force-Wall**
displays **Not detected** and the ring-adjusted slider travel remains the only
available Travel limit; the builder never substitutes another specimen, a
family value, the recorded turnaround, or the final acquired sample.

## Starting and changing a build

Customers may begin with an empty build or choose **Start from a keyboard**.
A starter loads the selections recorded in the owner-reviewed starting-point
registry. Intentional absence is shown as such rather than as unresolved data.
After a loaded selection is changed, the build is labeled as modified rather
than continuing to imply the recorded starting configuration.

In `lib-6.1`, **Choose a starting point** also includes
manufacturer-parts shortcuts. These shortcuts are assembly aids, not keyboard
records or compatibility verdicts.

## Compatibility status: Evidence beta

Compatibility is an **Evidence beta** feature. It reports the structured
evidence currently available; it does not guarantee every physical tolerance,
production revision, layout, or modified part has been tested.

The exact public labels are:

- **Works** — recorded evidence supports the evaluated pairing or build within
  its stated scope.
- **Works with conditions** — use depends on the displayed condition or
  modification.
- **Does not work** — a recorded conflict applies.
- **Not verified** — evidence is absent, pending, or not sufficient to make a
  stronger public statement.
- **Manufacturer matched** — an otherwise-unverified pair has the same
  canonical, nonempty manufacturer. The builder treats that pair as positive
  under a library policy; the label does not claim recorded compatibility
  evidence or physical testing.

The manufacturer policy is a fallback, not an evidence override. An unchanged
recorded keyboard or 2u assembly is accepted as exact configuration context.
Outside that context, explicit incompatible or adjudicated conditional evidence
takes precedence, followed by explicit compatible evidence; only an otherwise
unverified same-manufacturer pair receives **Manufacturer matched**. An
unresolved cross-manufacturer pair remains **Not verified**. Ring geometry and
part-scoped spring findings are evaluated independently and remain visible even
when other parts receive **Manufacturer matched**. A part-scoped finding is
shown once on the affected conical-spring row, not repeated as “spring + other
part” for every selected component. Unrelated rows remain unflagged, while the
whole-build status inherits the spring's result. True pair-specific findings
that are not covered by a part-scoped issue continue to be evaluated normally.
Keycap-to-ring and keycap-to-conical-spring pairs are non-interacting and
therefore are not compatibility checks.

Domes are outside the compatibility engine and are labeled **Not evaluated**.
A measured dome is not evidence that it fits or functions with every housing,
spring, slider, PCB, plate, or keyboard.

The whole-build result follows the most conservative applicable state. A known
part issue or pair conflict cannot be hidden by other working relationships,
and an absent edge cannot be silently treated as **Works**.

## Exact dome measurements

The `lib-6.1` release may show measured collapse force, Weight Index,
Tactility Index, and **Force-Wall** for an exact measured dome specimen.
Collapse force and Force-Wall are released mechanical measurements for that
specimen. The two indices are percentile positions within the 68-dome tested
reference fleet. None of these values is a compatibility result.

**Force-Wall** is the public label for the canonical `travel_mm` field. It is a
detected onset in the complete measured assembly, not nominal dome height,
physical switch travel, or a universal bottom-out coordinate. A null value is
displayed as **Not detected** and is never replaced with the last sample or
recorded turnaround.

Measurements are never borrowed from another specimen or averaged into a
family value. Force curves, exact assembly-match cards, retained runs, and full
provenance records remain in the Force Curve Bench and generator-side evidence
rather than being duplicated in EC Parts Builder.

## Interpretation limits

- Catalog inclusion is not an endorsement.
- **Manufacturer matched** is a library policy for a shared canonical
  manufacturer, not recorded evidence that a pairing was tested.
- **Not verified** does not establish that parts work or do not work.
- **Works with conditions** is not unconditional compatibility.
- Measurements from one specimen do not establish variation across a product
  family.
- Compatibility evidence for one revision or assembly does not automatically
  apply to another.

## Updating the builder

Edit the structured catalog, keyboard registry, compatibility evidence, and
mapping files, then regenerate the tool. Do not hand-edit generated public
HTML. A changed part identity, evidence edge, source, keyboard record, or
measured-specimen mapping is a reviewed data change.

Any later release requires deterministic regeneration, runtime and browser
acceptance, Shopify iframe checks, protected-predecessor byte checks, and
explicit publication authorization. A locally generated review build does not
satisfy or bypass that publication gate.

See [SHOPIFY_EMBED.md](SHOPIFY_EMBED.md) for the iframe contract,
[EC_PARTS_LIBRARY_REVIEW_PLAN.md](EC_PARTS_LIBRARY_REVIEW_PLAN.md) for the
completed historical `lib-6.0` review record,
[EC_PARTS_LIBRARY_LIB61_REVIEW.md](EC_PARTS_LIBRARY_LIB61_REVIEW.md) for the
completed lib-6.1 prepublication acceptance record,
[RELEASE_NOTES_lib-6.1.md](RELEASE_NOTES_lib-6.1.md) for the historical lib-6.1 release,
and [RELEASE_NOTES_lib-6.0.md](RELEASE_NOTES_lib-6.0.md) for the historical
lib-6.0 release.
