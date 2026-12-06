import { t } from "./i18n.js";

export const COMFY_ASSET_INFO_MIME = "application/x-comfy-asset-info";
export const PM4A_LIBRARY_CARD_MIME = "application/x-pm4a-library-card";

const MAX_IMAGE_BYTES = 32 * 1024 * 1024;
const MIME_TO_IMAGE_EXT = Object.freeze({
  "image/png": ".png",
  "image/jpeg": ".jpg",
  "image/jpg": ".jpg",
  "image/webp": ".webp",
  "image/gif": ".gif",
  "image/bmp": ".bmp",
  "image/tiff": ".tiff",
  "image/avif": ".avif",
});

export function looksLikeImageFile(file) {
  return Boolean(file && (
    file.type?.startsWith("image/")
    || /\.(?:png|jpe?g|webp|gif|bmp|tiff?|avif)$/i.test(file.name || "")
  ));
}

function hasExplicitNonImageExtension(fileName) {
  const base = String(fileName || "").trim().replace(/\\/g, "/").split("/").pop() || "";
  if (!/\.[a-z0-9]{1,8}$/i.test(base)) return false;
  return !looksLikeImageFile({ name: base });
}

function resolveFetchedImageName(fileName, contentType) {
  const base = String(fileName || "").trim().replace(/\\/g, "/").split("/").pop() || "asset";
  if (looksLikeImageFile({ name: base })) return base;
  const ext = MIME_TO_IMAGE_EXT[contentType] || "";
  return ext ? `${base}${ext}` : base;
}

export function hasLibraryCardTransfer(dataTransfer) {
  return Array.from(dataTransfer?.types || []).includes(PM4A_LIBRARY_CARD_MIME);
}

export function libraryCardFromTransfer(dataTransfer) {
  try {
    const raw = dataTransfer?.getData?.(PM4A_LIBRARY_CARD_MIME);
    if (!raw) return null;
    const value = JSON.parse(raw);
    if (!value || typeof value !== "object" || Array.isArray(value)) return null;
    const key = typeof value.key === "string" ? value.key.trim() : "";
    if (!key) return null;
    return {
      version: Number(value.version) || 1,
      key,
      name: typeof value.name === "string" && value.name.trim() ? value.name.trim() : key,
      format: value.format === "txt_wildcard" ? "txt_wildcard" : "json_card",
      dragMode: value.drag_mode === "card" ? "card" : "image",
      browserMode: value.browser_mode === "nai" ? "nai" : "comfy",
      hasImage: Boolean(value.has_image),
      imageUrl: typeof value.image_url === "string" ? value.image_url.trim() : "",
      entryUrl: typeof value.entry_url === "string" && value.entry_url.trim()
        ? value.entry_url.trim()
        : `/pm4a/api/entry?key=${encodeURIComponent(key)}`,
    };
  } catch (_) {
    return null;
  }
}

function parseComfyAssetInfo(raw) {
  try {
    const value = JSON.parse(raw || "");
    return value && typeof value.filename === "string" ? value : null;
  } catch (_) {
    return null;
  }
}

export function hasSupportedImageTransfer(dataTransfer) {
  const files = Array.from(dataTransfer?.files || []);
  const items = Array.from(dataTransfer?.items || []);
  const types = Array.from(dataTransfer?.types || []);
  return files.some(looksLikeImageFile)
    || items.some((item) => item.kind === "file" && item.type?.startsWith("image/"))
    || types.includes("Files")
    || types.includes(COMFY_ASSET_INFO_MIME)
    || types.includes(PM4A_LIBRARY_CARD_MIME)
    || types.includes("text/uri-list");
}

async function responseBlobWithinLimit(response) {
  const reader = response.body?.getReader?.();
  if (!reader) {
    const blob = await response.blob();
    if (blob.size > MAX_IMAGE_BYTES) throw new Error(t("图片不能超过 32 MB"));
    return blob;
  }

  const chunks = [];
  let size = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > MAX_IMAGE_BYTES) {
      await reader.cancel();
      throw new Error(t("图片不能超过 32 MB"));
    }
    chunks.push(value);
  }
  return new Blob(chunks, { type: response.headers.get("Content-Type") || "" });
}

export async function fetchImageFile(url, fileName) {
  if (hasExplicitNonImageExtension(fileName)) {
    throw new Error(t("拖入的资产不是支持的图片"));
  }

  const response = await fetch(url);
  if (!response.ok) throw new Error(t("图片读取失败：{status}", { status: response.status }));

  const contentType = response.headers.get("Content-Type")?.split(";", 1)[0].trim().toLowerCase();
  if (contentType
    && !contentType.startsWith("image/")
    && contentType !== "application/octet-stream") {
    throw new Error(t("拖入的资产不是支持的图片"));
  }

  const contentLength = Number(response.headers.get("Content-Length"));
  if (Number.isFinite(contentLength) && contentLength > MAX_IMAGE_BYTES) {
    throw new Error(t("图片不能超过 32 MB"));
  }

  const blob = await responseBlobWithinLimit(response);
  const resolvedType = (blob.type || contentType || "").split(";", 1)[0].trim().toLowerCase();
  const resolvedName = resolveFetchedImageName(fileName, resolvedType);
  const file = new File([blob], resolvedName, { type: resolvedType || blob.type });
  if (!looksLikeImageFile(file)) throw new Error(t("拖入的资产不是支持的图片"));
  return file;
}

export async function imageFileFromTransfer(dataTransfer, { viewPath = "/view" } = {}) {
  const directFile = Array.from(dataTransfer?.files || []).find(looksLikeImageFile);
  const itemFile = directFile ? null : Array.from(dataTransfer?.items || [])
    .filter((item) => item.kind === "file")
    .map((item) => item.getAsFile?.())
    .find(looksLikeImageFile);
  const localFile = directFile || itemFile;
  if (localFile) return localFile;

  const libraryCard = libraryCardFromTransfer(dataTransfer);
  if (libraryCard) {
    if (!libraryCard.hasImage || !libraryCard.imageUrl) return null;
    const cardUri = new URL(libraryCard.imageUrl, location.href);
    if (cardUri.origin !== location.origin) return null;
    return fetchImageFile(cardUri, libraryCard.name || "card");
  }

  const asset = parseComfyAssetInfo(dataTransfer?.getData?.(COMFY_ASSET_INFO_MIME));
  const uriText = dataTransfer?.getData?.("text/uri-list") || "";
  const firstUri = uriText.split(/\r?\n/).find((line) => line && !line.startsWith("#"));
  let uri = null;
  try {
    uri = firstUri ? new URL(firstUri, location.href) : null;
  } catch (_) {
    /* malformed uri-list entry */
  }
  // Asset cards may carry only a basename without its subfolder; the
  // frontend's content URL is the reliable location.
  let fetchError = null;
  if (uri?.origin === location.origin) {
    try {
      return await fetchImageFile(
        uri,
        asset?.filename || uri.searchParams.get("filename") || uri.pathname.split("/").pop(),
      );
    } catch (error) {
      fetchError = error;
    }
  }
  if (!asset?.filename) {
    if (fetchError) throw fetchError;
    return null;
  }
  const url = new URL(viewPath, location.href);
  url.searchParams.set("filename", asset.filename);
  url.searchParams.set("type", asset.type || "output");
  if (asset.subfolder) url.searchParams.set("subfolder", asset.subfolder);
  return fetchImageFile(url, asset.filename);
}

export function bindOfficialImageDrop(root, { app, node, onDrop }) {
  const setGlow = (active) => {
    if (active) app.dragOverNode = node;
    else if (app.dragOverNode?.id === node.id) app.dragOverNode = null;
    node.setDirtyCanvas?.(false, true);
    app.canvas?.setDirty?.(false, true);
  };
  const accept = (event) => {
    if (!hasSupportedImageTransfer(event?.dataTransfer)) return false;
    event.preventDefault();
    event.stopPropagation();
    setGlow(true);
    return true;
  };
  root.addEventListener("dragenter", accept);
  root.addEventListener("dragover", accept);
  root.addEventListener("dragleave", (event) => {
    if (!root.contains?.(event.relatedTarget)) setGlow(false);
  });
  root.addEventListener("drop", (event) => {
    if (!accept(event)) return undefined;
    setGlow(false);
    return onDrop(event.dataTransfer);
  });

  const originalOnDragDrop = node.onDragDrop;
  node.onDragDrop = function (event) {
    if (hasSupportedImageTransfer(event?.dataTransfer)) return onDrop(event.dataTransfer);
    return originalOnDragDrop?.apply(this, arguments) ?? false;
  };
  const originalOnDragOver = node.onDragOver;
  node.onDragOver = function (event) {
    if (hasSupportedImageTransfer(event?.dataTransfer)) return true;
    return originalOnDragOver?.apply(this, arguments) ?? false;
  };
}
