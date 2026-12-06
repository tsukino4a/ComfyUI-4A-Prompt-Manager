# ComfyUI-4A-Prompt-Manager

[中文说明](README.zh-CN.md)

Companion NovelAI generation plugin: [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI)

Chinese video guide (Bilibili): https://www.bilibili.com/video/BV1DWKv6NE6t  
Update #1 (Bilibili): https://www.bilibili.com/video/BV1Ccg86nErh

Folder-backed prompt library, virtual wildcard collections, multi-track scheduler, metadata reuse, and portable image saver for ComfyUI: browse/edit JSON cards (with LoRAs, sparse generation settings, and native NAI fields) and TXT wildcards, assemble multi-track nested wildcards, auto-apply models/LoRAs/parameters on batch runs, reuse image or card metadata in one drop, and save generations with portable parameters.

## What's new

**Current release: 1.7.0**

- Adds **Virtual Wildcard Collections (`__@name__`)**: map multiple folders, cards, or other collections into one wildcard pool with zero file duplication, per-collection deduplication, and full Scheduler / nested wildcard / `ComfyUI-4A-NovelAI` support

<details>
<summary>Earlier releases (1.4.0 – 1.6.0)</summary>

**1.6.0**

- Adds a Browser toolbar drag-mode toggle (defaults to **Image meta**, switchable to **Card data**, saved per workflow): in **Card data** mode, dragging library items—including cards without preview images and list rows—into Meta Loader or Meta Apply uses the card's saved prompts, LoRAs, models, and parameters while skipping empty fields; images dragged from outside still read embedded image metadata
- Fixes library preview image URLs without a file extension being rejected when dropped onto metadata nodes
- Fixes the last line of Meta Loader textareas being clipped when the vertical scrollbar appears

**1.5.2**

- The Browser node temporarily hides card previews while the canvas zooms or the node is being resized, and restores them as soon as the gesture stops, so zooming and resizing stay smooth

**1.5.1**

- Image metadata reading supports ComfyUI's native format: when no 4APM or A1111 metadata is present, prompts, sampler settings, models, and LoRAs are read from the executed graph ComfyUI saves by itself (PNG / WebP)
- The full-metadata view shows ComfyUI's executed graph (`prompt`) while still hiding the canvas data (`workflow`)

**1.5.0**

- Adds a workflow-level **receiving Scheduler**: Browser, Prompt Display, and Meta Apply pick the target by `prompt_json` wire > dropdown choice > the only Scheduler; with several Schedulers you can choose one or all, and the choice is saved with the workflow
- Fixes Image Saver no longer detecting the base model when no model name is given (it again uses the only Checkpoint / UNet upstream of `images`)
- Supports the assets panel in newer ComfyUI versions: images dragged from it, including ones in output subfolders, load correctly
- Nested `__wildcard__` references inside card negatives (including cards in the fixed negative) are now expanded recursively
- Saving an unchanged card no longer rewrites the file or creates an archive copy
- Detail-view send, apply models / LoRA / parameters, and send NAI settings all use the saved card content
- When official Queue temporarily applies card settings, the canvas is restored even if applying fails midway
- Removes redundant code and polling; Browser follows workflow switches more reliably

**1.4.4**

- Fixes commas before line breaks in the Scheduler being stripped

**1.4.3**

- Caches Wildcard leaf sizes so large folder `__key__` expands stay fast after the first count

**1.4.2**

- Image Saver writes prompt, parameter, and hash metadata only from connected or filled inputs; unconnected optional inputs no longer add default or empty structures

**1.4.1**

- Caches the Wildcard library snapshot so official Queue no longer rebuilds the whole library on every click; plain text skips the snapshot entirely
- Remembers Browser folder, view, and send mode per workflow instead of sharing one global UI state

**1.4.0**

- Adds NovelAI (NAI) Browser mode, sparse `nai` card fields, NAI image metadata reading, and sending prompts/settings to external NAI nodes
- Moves generation nodes into standalone [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI); Prompt Manager still works without that plugin
- Converts Comfy / NAI weights only when the active mode has no native text; detail view, copy, send, and Wildcard expansion share the same rules
- Flattens NAI characters into `charN:` lines when a card is used in Comfy
- Writes edits back to the current mode only, without overwriting the other mode's native text
- Persists Meta Apply / Meta Loader previews via `/view` after upload so they survive workflow switches and restarts

</details>

![Hero overview](docs/images/hero.png)

## Highlights

### Prompt Manager Browser & Library Organization

A full library UI backed directly by normal folders under `wildcards/` (JSON cards + `.webp` previews + traditional TXT wildcards), so backing up or sharing is as simple as copying folders.

- **Two ways to open:** embed the **Prompt Manager Browser** node on the canvas, or launch from the ComfyUI **top-bar button** (click for a new tab, `Shift+click` for a sized window, right-click to add a Browser node to the canvas).
- **Browsing & organization:** search, sorting, favorites, subfolder recursion, list / card views, Chinese / English UI toggle, and bulk operations (copy, move, delete, copy as wildcard, add to virtual collection). Browser state (active folder, view, send/drag mode, receiving Scheduler) is remembered per workflow.
- **Built-in preview generation:** generate preview images for a single card or an entire folder in bulk using the built-in API workflow or your own `api.json`, saved directly as card WebP previews without cluttering ComfyUI's `output/`.

![Browser](docs/images/browser.png)

### Batch Import, External Wildcard Detection & Local Model Alignment

- **Portable export & import:** export any folder or the entire library as a `pm4a-prompt-bundle` JSON (mixed JSON + TXT) for easy backup and sharing.
- **Two TXT import modes:** split each line into individual JSON cards, or keep the file as a single traditional TXT wildcard.
- **Detect Wildcards from other nodes:** scan other installed ComfyUI plugins' `wildcards/` directories right from the import dialog and import selected files in bulk.
- **Local model alignment by hash:** after refreshing the library, align saved card model names and SHA-256 hashes to your local checkpoints/UNets in one click.

![Batch import and external wildcard detection](docs/images/import_external_wildcards.png)

### Virtual Wildcard Collections (`__@name__`)

Combine multiple folders, individual cards, or other collections into a single `__@name__` wildcard pool with **zero file duplication** on disk.

- **Sidebar integration:** collections live at the top of the folder tree and expand to show their mapped sources; right-click the sidebar to create one, or right-click any folder, card, or bulk selection to add it to a collection.
- **Deduplication & live tracking:** edit collections with a cascading folder tree, source ordering, and a **Deduplicate same cards** toggle (ON = overlapping cards count once; OFF = repeated sources act as natural weights). Renaming or moving source folders/cards inside Prompt Manager updates mappings automatically, and deleting a collection never touches source files.
- **Works everywhere wildcards work:** use `__@name__` in **Prompt Scheduler** (random / sequence / shuffle + **Count tasks**), inside nested wildcards, and in [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI).

![Virtual wildcard collections](docs/images/virtual_collections.png)

### JSON Card LoRAs, Generation Settings & Wildcard Auto-Apply

JSON cards sparsely store models, LoRAs, first-pass sampler settings (with an aspect-ratio helper), and double-sample settings. Empty fields are omitted, and the presence of double-sample fields marks second pass ON.

- **Easy authoring:** add LoRAs via LoraManager search or bulk-paste `<lora:name:strength>` strings; pull generation settings from a card's preview image on demand; push saved models / LoRAs / parameters from the detail view straight to the canvas in one click.
- **Wildcard auto-apply on queue & batch:** when Scheduler tracks resolve cards via wildcard syntax, toggle **Auto-embed Wildcard LoRAs**, **Auto-apply models**, and/or **Auto-apply inference parameters** to write matching nodes before queueing and restore the canvas baseline afterward (seed is not restored). Conflict rules: LoRAs stack (skipping duplicate names); models and parameters are first-wins per field.
- **Bypass Switch & batch grouping:** **Bypass Switch** follows whether the resolved card has double-sample fields—wire your second-pass subgraph/parameters into it. **Group same model/LoRA** sorts batch jobs sharing the same stack together to minimize reloads.

![JSON card LoRAs / wildcard auto-apply](docs/images/json_card_lora.png)

![JSON card generation settings and Bypass Switch](docs/images/card_settings_auto_apply.png)

### Multi-track Prompt Scheduler & Nested Wildcards

- **Multi-track assembly:** stack positive tracks plus a fixed negative track, wire external `STRING` inputs into any track, and save any track straight to the prompt library with `+`.
- **Wildcard syntax & autocomplete:** supports random / sequence / shuffle modes, Impact-compatible parsing (`__key__`, `__@collection__`, `{a|b}`, empty choices `{a|}`, weights, multi-select, folder and global `*/name` lookup), and [ComfyUI-Autocomplete-Plus](https://github.com/newtextdoc1111/ComfyUI-Autocomplete-Plus) inside track textareas.
- **Nested wildcards & leaf-space sequencing:** JSON `content` / `negative` and TXT bodies can recursively reference further `__folder__` / `__@collection__` / `__path/file__`, carrying nested LoRAs, negatives, and sparse generation settings. Sequential batching uses a **leaf space** (nested branches **sum**, side-by-side `__a__, __b__` **multiply**, multiple tracks take the **longest**; `{a|b}` stays random), and **Count tasks** fills the job count from that leaf space. Full rules and examples: [`docs/wildcard-nesting.md`](docs/wildcard-nesting.md) ([中文](docs/wildcard-nesting.zh-CN.md)).
- **Receiving Scheduler:** in workflows with multiple Schedulers, Browser, Meta Loader, and Meta Apply share a synced **Receiving Scheduler** selector (one or **All Schedulers**, saved per workflow); a wired `prompt_json` always targets its connected Scheduler.

![Scheduler](docs/images/scheduler.png)

### NovelAI (NAI) Prompt & Metadata Management

NAI generation nodes live in the standalone [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI) plugin. Prompt Manager retains dual-mode card storage, Wildcard resolution, weight-display conversion, NAI metadata reading/apply, and the bridge that sends prompts and sparse settings to NAI nodes—and works standalone without it.

- **Separate native fields & safe conversion:** JSON cards keep Comfy `content` / `negative` independent from native `nai.content` / `nai.negative`. Browser displays the active mode's native text first and converts the other only as a fallback; edits save back to the active mode only so `{}`, `[]`, and `N::text::` are never corrupted.
- **Sparse NAI parameters & character positioning:** `nai.parameters` stores sparse `steps`, `cfg`, `sampler`, `scheduler`, `cfg_rescale`, `width`, and `height`; `nai.characters` stores ordered per-character prompts plus optional visual `x/y` coordinates (flattened to `charN:` lines when used in Comfy).
- **NAI metadata bridge:** reads positive/negative prompts, character prompts/coordinates, and sampler/size fields from NAI images and applies them to [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI) Scheduler / Sampler nodes.

![NAI cards and weight conversion](docs/images/nai_cards.png)

### Metadata Reuse (Meta Loader & Meta Apply) & Card-Data Drag Mode

- **Broad format support:** reads prompts, sampler settings, models, and LoRAs in priority order **4APM → NovelAI → A1111 → ComfyUI native executed graph** (PNG / JPEG / WebP).
- **Drop images or library cards:** drop images from Browser, local files, or the ComfyUI Assets panel. Switch Browser's toolbar drag mode to **Card data** to drag library cards directly (including cards without previews and list rows) into **Meta Loader** or **Meta Apply** to inspect or apply their saved card fields.
- **Meta Loader (`Prompt Display`):** live-follows a connected Scheduler's `prompt_json` or locks onto a dropped image/card snapshot; supports per-track refill to Scheduler, saving tracks to the library, and one-click apply for models, LoRAs (requires [Lora Manager](https://github.com/willmiao/ComfyUI-Lora-Manager)), and parameters.
- **Meta Apply:** one-drop auto-apply with separate toggles for **Model**, **LoRA**, **Inference Parameters**, and **Prompt**, automatically syncing **Bypass Switch** from double-sample presence.

![Meta Apply](docs/images/meta_apply.png)

![Browser drag mode toggle (Image meta / Card data)](docs/images/browser_drag_mode.png)

![Card-data drag mode and receiving Scheduler](docs/images/card_drag_and_target.png)

### Input Parameters, Double Sample Parameters, Bypass Switch & Image Saver

- **Input Parameters & Double Sample Parameters:** clean first-pass and second-pass sampler / resolution hubs with `1:1`–`21:9` aspect-ratio presets, one-click width/height swap, and `Parameters JSON` outputs.
- **Bypass Switch:** wire-controlled Bypass/Always switcher for second-pass subgraphs or nodes, synced automatically by Wildcard auto-apply and Meta Apply.
- **Image Saver:** saves PNG / JPEG / WebP with model/LoRA hashes and A1111-style metadata (`piexif` required for JPEG/WebP), and auto-detects the base model from the sole Checkpoint / UNet upstream of `images` when no model name is provided.

![Input Parameters and Image Saver](docs/images/input_saver.png)

## Install

### ComfyUI-Manager (recommended)

Search for **4A Prompt Manager** / `ComfyUI-4A-Prompt-Manager` and install. Dependencies from `requirements.txt` / `install.py` are handled by Manager.

### Manual

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/tsukino4a/ComfyUI-4A-Prompt-Manager.git ComfyUI-4A-Prompt-Manager
cd ComfyUI-4A-Prompt-Manager
python install.py
# or: pip install -r requirements.txt
```

Restart ComfyUI after install.

## Quick start

1. Open **Workflow → Browse Templates → ComfyUI-4A-Prompt-Manager** and try:
   - `01_single_sampler_workflow` — Input Parameters → KSampler → Image Saver
   - `02_double_sampler_workflow` — Double Sample Parameters + second pass
2. Open a **Prompt Manager Browser** node (or click the top-bar launcher). You should see shipped samples under `wildcards/examples/` (JSON cards + TXT wildcards).
3. To try **batch import**, use [`examples/pm4a_examples_bundle.json`](examples/pm4a_examples_bundle.json) — the same `pm4a-prompt-bundle` format produced by library export (mixed `json` + `txt` entries). Import it from the Browser import dialog; do not put this file inside `wildcards/` (it is not a single prompt card).

## Nodes

| Node | Role |
|------|------|
| Prompt Manager Browser | Full prompt library, virtual collections, and preview generator UI inside a node |
| Prompt Scheduler | Multi-track prompt & nested wildcard builder with batch runner and auto-apply |
| Meta Loader (`Prompt Display`) | Inspect image / card metadata, refill tracks to Scheduler, and apply LoRAs/models/params |
| Meta Apply | One-drop auto-apply of image / card metadata with per-category toggles and Bypass sync |
| Input Parameters | Seed / steps / cfg / sampler / scheduler / denoise / ratio-preset size + `Parameters JSON` |
| Double Sample Parameters | Second-pass sampler `Parameters JSON` |
| Bypass Switch | Wire-controlled Bypass/Always for connected nodes; ON when double-sample fields are present |
| Image Saver | Save PNG / JPEG / WebP with resource hashes and A1111-style metadata |

## Example workflows & library samples

| Path | Purpose |
|------|---------|
| [`example_workflows/`](example_workflows/) | UI templates for **Browse Templates** (+ `.png` previews) |
| [`wildcards/examples/`](wildcards/examples/) | Shipped prompt samples (loaded by the library) |
| [`examples/pm4a_examples_bundle.json`](examples/pm4a_examples_bundle.json) | Export/import demo bundle |
| [`workflows/default_api.json`](workflows/default_api.json) | Built-in UNet API graph for in-browser preview generation (replaceable) |
| [`docs/wildcard-nesting.md`](docs/wildcard-nesting.md) | Nested wildcards / sequential leaf-space guide ([中文](docs/wildcard-nesting.zh-CN.md)) |

Select models in template workflows before running if loaders are empty or point to names you do not have locally.

## Dependencies

- **Required extra:** [`piexif`](https://pypi.org/project/piexif/) (`>=1.1.3`) for JPEG/WebP EXIF when using Image Saver / preview EXIF
- Pillow, NumPy, aiohttp are provided by ComfyUI
- **Optional integrations:**
  - [ComfyUI-Lora-Manager](https://github.com/willmiao/ComfyUI-Lora-Manager) for LoRA search, auto-embed, and metadata LoRA apply
  - [ComfyUI-Autocomplete-Plus](https://github.com/newtextdoc1111/ComfyUI-Autocomplete-Plus) for tag autocomplete inside Scheduler tracks
  - [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI) for NovelAI generation nodes (PM4A works standalone without it)

Without `piexif`, PNG save still works; JPEG/WebP metadata write will error (preview WebP may skip EXIF silently).

## License

This project is released under the [MIT License](LICENSE).

Image Saver adaptations from [ComfyUI-Image-Saver](https://github.com/alexopus/ComfyUI-Image-Saver) are documented in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
