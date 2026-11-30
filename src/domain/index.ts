/**
 * Domain model surface area for content-machine.
 *
 * This module is the centralized place to import:
 * - Zod schemas (artifact contracts)
 * - TypeScript types inferred from schemas
 * - Stable error taxonomy types
 *
 * It intentionally does NOT export pipelines, services, or side-effectful code to avoid cycles.
 */

/** Error taxonomy (stable codes + context). */
export * from '../core/errors';

/** Feedback schema + types. */
export * from '../feedback/schema';

/** Script artifact schema + types. */
export * from '../script/schema';
/** Audio artifact schema + types. */
export * from '../audio/schema';
/** Portable caption export schema + types. */
export * from '../render/captions/export';
/** Audio mix artifact schema + types. */
export * from '../audio/mix/schema';
/** Visuals artifact schema + types. */
export * from '../visuals/schema';
/** Visual quality preflight schema + types. */
export * from '../visuals/quality';
/** Highlight selection schema + types. */
export * from '../highlights/schema';
/** Local media/style library schemas + types. */
export * from '../library/schema';
/** Asset provenance schema + types. */
export * from '../provenance/schema';
/** Media synthesis artifact schema + types. */
export * from '../media/schema';
/** Hook asset schema + types. */
export * from '../hooks/schema';
/** VideoSpec (reverse-engineering) schema + types. */
export * from '../videospec/schema';

/** Archetype schema + types. */
export * from '../archetypes/schema';

/** Video Intelligence (theme + blueprint) schema + types. */
export * from '../videointel/schema';

/** Ubiquitous language IDs (branded string types). */
export * from './ids';

/**
 * Render schema exports are explicit to avoid name collisions with other domains
 * (e.g., `HookClip`, `HookClipInput`, `VideoClip`).
 */
export {
  RENDER_SCHEMA_VERSION,
  CaptionStyleSchema,
  FontSourceSchema,
  OverlayAssetSchema,
  OverlayKindSchema,
  OverlayLayerSchema,
  OverlayPositionSchema,
  CaptionConfigSchema,
  RenderPropsSchema,
  RenderOutputSchema,
} from '../render/schema';

/** Render schema types (explicit to avoid collisions). */
export type {
  CaptionStyle,
  FontSource,
  CaptionConfig,
  OverlayAsset,
  OverlayKind,
  OverlayLayer,
  OverlayPosition,
  RenderProps,
  RenderPropsInput,
  RenderOutput,
  VideoScene,
} from '../render/schema';
/** Packaging schema + types. */
export * from '../package/schema';
/** Publish schema + types. */
export * from '../publish/schema';
/** Research schema + types. */
export * from '../research/schema';
/** Generation policy schema + types. */
export * from '../policy/schema';
/** Validation schema + types. */
export * from '../validate/schema';
/** Scoring schema + types. */
export * from '../score/schema';
/** Sync scoring schema + types. */
export * from '../score/sync-schema';

/** Evaluation schema + types. */
export * from '../evaluate/schema';

/** Quality score schemas + types. */
export * from '../quality-score/label-schema';
export * from '../quality-score/feature-schema';

// Production archetype registry schemas
export {
  ProductionArchetypeFamilySchema,
  ProductionArchetypeRegistrySchema,
  ProductionArchetypeSchema,
  ProductionArchetypeStatusSchema,
  ProductionCostClassSchema,
  type ProductionArchetype,
  type ProductionArchetypeRegistry,
} from '../archetypes/production-schema';
