# Content Factory handoff list

**Status:** 30 November 2026. Content Machine is retired (see the project status in
[README.md](../README.md)). Its successor is
[45ck/content-factory](https://github.com/45ck/content-factory), which reads this
repository as read-only lineage and pins commit
`46cfe459d9ffbf40f847399e3f88c7c380074e7b`. Nothing here is being moved. This list
records which parts Content Factory could adopt later, so that work starts from the
right files instead of a rewrite.

Content Factory already maps the _ideas_ in
[docs/research/content-machine-lineage.md](https://github.com/45ck/content-factory/blob/main/docs/research/content-machine-lineage.md).
This list adds the concrete files.

## Candidates worth adopting

| Area                      | Files here                                                                                                                                                                   | Gap in Content Factory today                                                           | How to adopt                                                                                     |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Word-level caption timing | `skills/token-level-caption-timestamps`, `skills/timing-sync`, `skills/karaoke-ass-captions`, `skills/boundary-snap`                                                         | `skills/depth-captions` covers placement, not word timing or ASS output                | Port the timing contract into `packages/contracts`; keep rendering in the chosen upstream engine |
| Long-form to shorts       | `skills/longform-highlight-select`, `skills/highlight-approval-loop`, `skills/longform-clip-extract`, `skills/text-selection-to-timestamps`, `flows/longform-to-shorts.flow` | Lineage doc names this boundary; no adapter or recipe exists yet                       | Recipe plus Scarlet/FFmpeg adapter calls, with candidate IDs and review receipts                 |
| Caption verification      | `tests/vv/caption-*.visual.test.ts`, `src/evaluate/`, `skills/scene-pacing-verifier`                                                                                         | `skills/verify-delivery` checks files and frames, not caption OCR, jitter or spacing   | Reuse the test ideas as checks in `packages/analysis`                                            |
| Format archetypes         | `assets/archetypes/production/registry.v1.json`, `src/archetypes/production-schema.ts`                                                                                       | Production recipes exist; no catalogue of short-form lanes                             | Import as reference data with a version and checksum, not as code                                |
| Shared vocabulary         | `registry/ubiquitous-language.yaml`, `docs/reference/ubiquitous-language-system-20260210.md`                                                                                 | `docs/ontology.md` already cites these                                                 | Fold remaining terms into the ontology; do not keep two glossaries                               |
| Asset versioning          | `skills/asset-ledger`, `skills/asset-fingerprint-cache`, `skills/generated-asset-versioning`                                                                                 | Receipts and hash locks exist per production                                           | Compare with the asset-lock format before adopting anything                                      |
| Post-publication learning | `skills/metrics-feedback-loop`, `skills/reverse-engineer-winner`, `skills/virality-review`                                                                                   | `cf-record-feedback`, `retention-experiment` and `hook-engineering` cover most of this | Reference only; merge any missing rules into those skills                                        |

## Not worth adopting

- The legacy `cm` CLI, `archive/` and the MCP server in `src/server/`. Content Factory
  deliberately has no all-in-one control plane.
- Provider wrappers in `src/` (TTS, ASR, LLM, stock media). Content Factory calls
  upstream tools through thin adapters.
- Remotion templates in `assets/templates/`. Remotion is only one candidate lane there.
- `scripts/marketing/` and `src/publish/`. Publishing is out of scope for Content Factory.
- `experiments/`, `evaluations/`, `bench/` results. They are historical evidence and
  stay here.
