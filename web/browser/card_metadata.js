import { parsePromptDocument } from "./image_prompt_metadata.js";
import { naiTextForComfyField } from "./nai_settings.js";

function cleanText(value) {
  return typeof value === "string" ? value.trim() : "";
}

function nonEmptyObject(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  return Object.keys(value).length ? value : null;
}

/**
 * Convert a library entry (`/pm4a/api/entry`) into a normalized PromptDocument
 * consumed by Prompt Display (Meta Loader) and Meta Apply.
 */
export function buildPromptDocumentFromCardEntry(entry, { dimensions = null } = {}) {
  if (!entry || typeof entry !== "object" || Array.isArray(entry)) return null;

  const isTxt = entry.format === "txt_wildcard";
  let sourceType = "4a";
  let positive = "";
  let negative = "";

  if (isTxt) {
    positive = cleanText(entry.wildcard_syntax)
      || (cleanText(entry.key) ? `__${cleanText(entry.key)}__` : "");
  } else {
    const comfyPositive = cleanText(entry.content);
    const comfyNegative = cleanText(entry.negative);
    if (comfyPositive || comfyNegative) {
      positive = comfyPositive;
      negative = comfyNegative;
    } else {
      const naiPositive = cleanText(naiTextForComfyField(entry, "content"));
      const naiNegative = cleanText(naiTextForComfyField(entry, "negative"));
      if (naiPositive || naiNegative) {
        sourceType = "novelai";
        positive = naiPositive;
        negative = naiNegative;
      }
    }
  }

  const models = !isTxt && Array.isArray(entry.models) && entry.models.length
    ? entry.models
    : undefined;
  const lora = !isTxt && entry.lora && typeof entry.lora === "object"
    ? entry.lora
    : undefined;
  const parameters = !isTxt ? nonEmptyObject(entry.parameters) : null;
  const doubleSample = !isTxt ? nonEmptyObject(entry.double_sample_parameters) : null;

  const normalized = parsePromptDocument(JSON.stringify({
    source_type: sourceType,
    source_label: "卡片",
    tracks: positive ? [{ id: "positive", name: "正面", text: positive }] : [],
    positive,
    negative,
    characters: [],
    models,
    loras: lora,
    parameters: parameters || undefined,
    double_sample_parameters: doubleSample || undefined,
  }));
  if (!normalized) return null;

  const hasContent = Boolean(
    normalized.positive
    || normalized.negative
    || normalized.tracks.length
    || normalized.models?.length
    || normalized.loras?.text
    || normalized.loras?.hashes?.length
    || (normalized.parameters && Object.keys(normalized.parameters).length)
    || (normalized.double_sample_parameters && Object.keys(normalized.double_sample_parameters).length),
  );
  if (!hasContent) return null;

  const hasValidDimensions = Boolean(
    dimensions
    && Number(dimensions.width) > 0
    && Number(dimensions.height) > 0,
  );
  return {
    ...normalized,
    card_key: cleanText(entry.key) || undefined,
    card_name: cleanText(entry.name) || cleanText(entry.key) || undefined,
    card_has_image: Boolean(entry.has_image),
    raw_metadata: entry,
    image_dimensions: hasValidDimensions
      ? {
        width: Math.trunc(Number(dimensions.width)),
        height: Math.trunc(Number(dimensions.height)),
      }
      : undefined,
  };
}
