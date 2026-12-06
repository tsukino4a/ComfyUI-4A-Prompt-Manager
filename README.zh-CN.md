# ComfyUI-4A-Prompt-Manager

[English](README.md)

配套 NovelAI 生图插件：[ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI)

中文视频介绍（Bilibili）：https://www.bilibili.com/video/BV1DWKv6NE6t  
更新 #1（Bilibili）：https://www.bilibili.com/video/BV1Ccg86nErh

面向 ComfyUI 的文件夹提示词库、虚拟合集、多轨调度器、元数据复用与便携图像保存插件：浏览/编辑 JSON 卡片（支持 LoRA、稀疏生成设置与原生 NAI 字段）和传统 TXT Wildcard，多轨拼装与嵌套 Wildcard 批量调度、入队前自动套用模型/LoRA/推理参数、一键拖入图片或卡片数据回填，并保存带便携参数的生成结果。

## 更新日志

**当前版本：1.7.0**

- 新增 **虚拟合集（`__@合集名__`）**：零文件复制，将多个目录、单张卡片或其他虚拟合集映射为一个 Wildcard 抽取池，支持同卡片去重，并兼容 Prompt Scheduler、嵌套 Wildcard 与 `ComfyUI-4A-NovelAI`

<details>
<summary>历史版本（1.4.0 – 1.6.0）</summary>

**1.6.0**

- Browser 工具栏新增拖拽模式开关（默认「图片数据」，可切换为「卡片内容」，按工作流记忆）：切到「卡片内容」时，从库内拖出卡片（含无示例图的卡片和列表项）到元数据加载器或元数据一键应用会直接使用卡片内保存的提示词、LoRA、模型与参数，空字段自动跳过；从外部拖入的图片仍读取图片内嵌元数据
- 修复库内无后缀预览图 URL 拖入节点时被识别为无效图片的问题
- 修复元数据加载器文本框在纵向滚动条出现时最后一行被裁切的问题

**1.5.2**

- Browser 节点在画布缩放或拖动调整节点大小时暂时隐藏卡片预览图，操作停止后立即恢复，减少缩放和调整大小时的卡顿

**1.5.1**

- 图片元数据读取支持 ComfyUI 原生格式：没有 4APM 和 A1111 元数据时，从 ComfyUI 自带保存的执行图中读取正负面提示词、推理参数、模型和 LoRA（PNG / WebP）
- 完整元数据视图会显示 ComfyUI 执行图（`prompt`），画布数据（`workflow`）仍然隐藏

**1.5.0**

- 增加工作流级「接收调度器」：Browser、Prompt Display、Meta Apply 发送提示词时，按「`prompt_json` 连线 > 下拉选择 > 唯一的 Scheduler」决定目标；有多个 Scheduler 时可选其中一个或全部，选择随工作流保存
- 修复图像保存器未填写模型名时不再自动识别主模型的问题（重新使用 `images` 上游唯一的 Checkpoint / UNet）
- 兼容新版 ComfyUI 的资产面板：从资产面板拖出的图片（包括子文件夹里的）可以正常读取
- 卡片负面（含固定负面里的卡片）中嵌套的 `__wildcard__` 现在会递归展开
- 卡片内容没有变化时，保存不再重写文件和产生归档
- 详情页的发送、应用模型 / LoRA / 参数、发送 NAI 设置统一使用已保存的卡片内容
- 官方 Queue 临时应用卡片设置时，即使中途出错也会恢复画布
- 清理冗余代码和轮询，Browser 跟随工作流切换更可靠

**1.4.4**

- 修复了调度器换行前的逗号被清掉的问题

**1.4.3**

- 缓存 Wildcard 叶子数量，大文件夹 `__key__` 在第一次统计后展开不再全库重扫

**1.4.2**

- 图像保存器只写入已连接或已填写的提示词、参数和哈希；未连接的可选输入不再写入默认值或空结构

**1.4.1**

- 缓存 Wildcard 库快照，官方 Queue 不再每次整库拷贝；没有 `__通配符__` 时直接跳过
- 浏览器的文件夹、视图和发送模式改成按工作流分别记住，不再多图共用一份界面状态

**1.4.0**

- 增加 NovelAI（NAI）Browser 模式、稀疏 `nai` 卡片字段、NAI 图片元数据读取，以及向外部 NAI 节点发送提示词和参数
- 生成节点拆到独立的 [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI)；未安装该插件时 Prompt Manager 仍可单独使用
- Comfy / NAI 权重只在缺原生正文时自动转换；详情页、复制、发送、Wildcard 展开共用同一套规则
- NAI 角色在进入 Comfy 时拍成 `charN:` 行
- 编辑只写回当前模式，不覆盖另一侧的原生文本
- Meta Apply / Meta Loader 预览改为上传后走 `/view` 持久化，换工作流或重启不再丢图

</details>

![总览](docs/images/hero.png)

## 亮点

### 完整易用的提示词管理前端

基于普通文件夹目录 `wildcards/` 存储（JSON 卡片 + `.webp` 预览图 + 传统 TXT Wildcard），直接复制文件夹即可备份与分享。

- **双入口打开：** 既可在画布内使用 **Prompt Manager Browser** 节点，也可通过 ComfyUI **顶部菜单栏按钮**打开（左键新标签页、`Shift+左键` 独立窗口、右键直接在画布中心添加 Browser 节点）。
- **浏览与批量管理：** 支持搜索、排序、收藏、包含子文件夹、列表 / 卡片视图、中英双语以及批量操作（复制、移动、删除、复制为 Wildcard、加入虚拟合集）；当前目录、视图、发送/拖拽模式与接收调度器均按工作流独立记忆。
- **内置示例图生成：** 支持单卡或按文件夹批量生成示例图（内置 API 工作流，也可替换为自定义 `api.json`），直接保存为卡片 WebP 示例图，不污染 ComfyUI `output/` 目录。

![Browser](docs/images/browser.png)

### 批量导入、外部节点 Wildcards 检测与模型 Hash 对齐

- **便携导出 / 导入：** 任意文件夹或全库可一键导出为 `pm4a-prompt-bundle` JSON（混合 JSON 与 TXT），方便备份与跨库迁移。
- **两种 TXT 导入方式：** 可选拆成多张独立 JSON 卡片，或保留为单个传统 TXT Wildcard。
- **检测其他节点的 Wildcards：** 在导入弹窗中一键扫描其他已安装 ComfyUI 插件的 `wildcards/` 目录并批量导入。
- **本地模型 Hash 对齐：** 刷新提示词库后，可按 SHA-256 哈希一键将卡片内记录的模型名对齐到本地模型文件。

![批量导入与外部 Wildcards 检测](docs/images/import_external_wildcards.png)

### 虚拟合集（`__@合集名__`）

把多个目录、单张卡片甚至其他虚拟合集自由组合成一个 `__@合集名__` 抽取池，磁盘上**零文件复制**。

- **融入侧边栏目录树：** 虚拟合集显示在侧边栏顶部并可展开查看映射来源；侧边栏右键即可新建，在任意文件夹、卡片或批量选中项上右键可一键添加到合集。
- **同卡片去重与自动同步：** 通过级联目录树与来源排序管理合集内容，并提供**同卡片去重**开关（开启时重叠目录中的同一张卡片只计入 1 次；关闭时可通过重复来源实现自然加权）。在库内重命名或移动源目录/卡片时映射自动同步，删除合集不影响源文件。
- **全链路兼容：** `__@合集名__` 可直接用于 **Prompt Scheduler**（随机 / 顺序 / 洗牌 + 统计数量）、嵌套 Wildcard 以及 [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI)。

![虚拟合集](docs/images/virtual_collections.png)

### JSON 卡片 LoRA / 生成设置与 Wildcard 自动套用

JSON 卡片可稀疏保存模型、LoRA、一采推理参数（含比例辅助算宽高）与双采样参数；未填写的字段不会写入，存在双采样参数即视为开启二采。

- **便捷录入与一键推送：** 支持通过 LoraManager 搜索添加 LoRA 或批量粘贴 `<lora:名称:强度>`；可按需从卡片预览图加载生成设置；详情页支持一键把已保存的模型 / LoRA / 参数推到画布。
- **Wildcard 入队自动套用：** 当 Scheduler 栏目通过 Wildcard 语法引用卡片时，可分别开启**自动嵌入 Wildcard LoRA**、**自动应用模型**、**自动应用推理参数**——入队前写入对应节点，跑完恢复画布基线（种子不恢复）。冲突规则：LoRA 叠加（同名跳过），其余按字段先到先得。
- **Bypass Switch 与同栈连跑：** **Bypass Switch** 按卡片是否含双采样参数自动切换启用/旁路（接入二采子图或参数节点即可）；批量运行支持**相同模型/LoRA 连跑**，减少反复换模与重载。

![JSON 卡片 LoRA 与 Wildcard 自动套用](docs/images/json_card_lora.png)

![JSON 卡片生成设置与 Bypass Switch](docs/images/card_settings_auto_apply.png)

### 多层 Prompt Scheduler 与嵌套 Wildcard

- **多轨拼装：** 多轨正面拼装与固定负面栏，每栏均可连入外部 `STRING`，并可通过 `+` 一键保存到提示词库。
- **Wildcard 语法与补全：** 支持随机 / 顺序 / 洗牌三种模式，兼容 Impact 风格语法（`__key__`、`__@合集名__`、`{a|b}`、空选项 `{a|}`、权重、多选、文件夹与全局 `*/名称` 引用），并支持 [ComfyUI-Autocomplete-Plus](https://github.com/newtextdoc1111/ComfyUI-Autocomplete-Plus) 栏目内标签补全。
- **嵌套 Wildcard 与叶子空间调度：** 卡片正/负面与 TXT 正文均可递归嵌套 `__文件夹__` / `__@合集名__` / `__路径/文件__`，并携带内层 LoRA、负面与生成设置。顺序批量按**叶子空间**计数与展开（嵌套分支求和、同栏并排 `__a__, __b__` 求积、多栏目取最长；`{a|b}` 保持随机），点**统计数量**自动按真实叶子数填入任务。完整规则与示例见 [`docs/wildcard-nesting.zh-CN.md`](docs/wildcard-nesting.zh-CN.md)。
- **工作流级接收调度器：** 工作流存在多个 Scheduler 时，Browser、Meta Loader、Meta Apply 共享「接收调度器」选择（可选指定单个或**全部调度器**，随工作流保存）；已用 `prompt_json` 连线到某个 Scheduler 的节点优先发给连线目标。

![Scheduler](docs/images/scheduler.png)

### NovelAI（NAI）提示词与元数据管理

NAI 生图节点已拆分为独立的 [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI)。本项目保留双模式卡片存储、Wildcard 库、权重显示转换、NAI 元数据读取/应用以及向 NAI 节点发送提示词和参数的桥接能力，未安装生图插件时仍可独立使用。

- **双模式独立存储与权重转换：** JSON 卡片将通用 `content` / `negative` 与 NAI 原生 `nai.content` / `nai.negative` 分开保存。Browser 优先展示当前模式的原生文本，缺失时才临时转换另一侧；编辑只写回当前模式，避免 `{}`、`[]`、`N::text::` 被误改。
- **稀疏 NAI 参数与角色坐标：** `nai.parameters` 稀疏保存 `steps`、`cfg`、`sampler`、`scheduler`、`cfg_rescale`、`width`、`height`；`nai.characters` 按顺序保存角色正负面提示词与可视化 `x/y` 坐标（在 Comfy 模式使用时自动拍平为 `charN:` 行）。
- **NAI 元数据互通：** 识别 NAI 图片中的正负面、多角色提示词/坐标与采样尺寸参数，并可直接应用到 [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI) 的 Scheduler / Sampler。

![NAI 卡片与权重转换](docs/images/nai_cards.png)

### 元数据复用（Meta Loader / Meta Apply）与卡片内容拖拽模式

- **全格式元数据识别：** 按 **4APM → NovelAI → A1111 → ComfyUI 原生执行图** 的顺序识别 PNG / JPEG / WebP 元数据。
- **拖入图片或卡片数据：** 支持从 Browser、系统文件或 ComfyUI 资产面板直接拖入图片；在 Browser 工具栏切到**卡片内容**拖拽模式后，也可直接把库内卡片（含无示例图卡片与列表行）拖入 **Meta Loader** 或 **Meta Apply**，直接读取或应用卡片自身保存的数据。
- **Meta Loader（元数据加载器）：** 支持实时跟随 `prompt_json` 或查看拖入的图片/卡片快照；支持按栏回填调度器、单栏存库以及单项应用模型、LoRA（需安装 [Lora Manager](https://github.com/willmiao/ComfyUI-Lora-Manager)）或推理参数。
- **Meta Apply（元数据一键应用）：** 拖入即自动应用到画布，提供**模型 / LoRA / 推理参数 / 提示词**独立开关，并按双采样字段自动联动 **Bypass Switch**。

![Meta Apply](docs/images/meta_apply.png)

![Browser 拖拽模式切换（图片数据 / 卡片内容）](docs/images/browser_drag_mode.png)

![卡片内容拖拽模式与接收调度器](docs/images/card_drag_and_target.png)

### Input Parameters、Double Sample Parameters、Bypass Switch & Image Saver

- **Input Parameters & Double Sample Parameters：** 集中输出一采与二采采样参数及 `Parameters JSON`，内置 `1:1`–`21:9` 常用比例预设与一键交换宽高。
- **Bypass Switch：** 接线控制二采子图或节点的启用/旁路，可由 Wildcard 自动套用与 Meta Apply 联动。
- **Image Saver：** 保存 PNG / JPEG / WebP 并写入模型/LoRA 哈希与 A1111 风格元数据（JPEG/WebP 需 `piexif`）；未填模型名时自动识别 `images` 上游唯一的 Checkpoint / UNet。

![Input Parameters / Image Saver](docs/images/input_saver.png)

## 安装

### ComfyUI-Manager（推荐）

搜索 **4A Prompt Manager** / `ComfyUI-4A-Prompt-Manager` 安装。Manager 会自动处理 `requirements.txt` / `install.py`。

### 手动安装

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/tsukino4a/ComfyUI-4A-Prompt-Manager.git ComfyUI-4A-Prompt-Manager
cd ComfyUI-4A-Prompt-Manager
python install.py
# 或: pip install -r requirements.txt
```

安装后重启 ComfyUI。

## 快速开始

1. 打开 **工作流 → 浏览模板 → ComfyUI-4A-Prompt-Manager**，可试用：
   - `01_single_sampler_workflow` — Input Parameters → KSampler → Image Saver
   - `02_double_sampler_workflow` — Double Sample Parameters + 二次采样
2. 打开 **Prompt Manager Browser** 节点（或点顶栏快捷入口），即可看到自带示例目录 `wildcards/examples/`（JSON 卡片 + TXT）。
3. 体验 **批量导入**：使用 [`examples/pm4a_examples_bundle.json`](examples/pm4a_examples_bundle.json)，这是库「导出」同款的 `pm4a-prompt-bundle`（混合 `json` 与 `txt`）。请在 Browser 导入弹窗中导入，**不要**直接放进 `wildcards/`（它不是单条提示词卡片）。

## 节点一览

| 节点 | 作用 |
|------|------|
| Prompt Manager Browser | 节点内完整提示词库、虚拟合集与示例图生成 UI |
| Prompt Scheduler | 多轨正/负面拼装、嵌套 Wildcard 批量调度与自动套用 |
| Meta Loader（Prompt Display） | 查看图片/卡片元数据、按栏回填调度器、应用模型/LoRA/参数 |
| Meta Apply | 拖入图片/卡片自动应用到目标节点（含分项开关与 Bypass 联动） |
| Input Parameters | seed / steps / cfg / sampler / scheduler / denoise / 比例预设尺寸 + `Parameters JSON` |
| Double Sample Parameters | 二次采样参数 `Parameters JSON` |
| Bypass Switch | 接线控制节点 Bypass/Always；卡片含双采样字段时自动开启 |
| Image Saver | 保存 PNG / JPEG / WebP 与资源 hash / A1111 参数 |

## 示例工作流与提示词样例

| 路径 | 用途 |
|------|------|
| [`example_workflows/`](example_workflows/) | **浏览模板**用的 UI 工作流（含同名 `.png` 预览图） |
| [`wildcards/examples/`](wildcards/examples/) | 随包装的提示词样例（会被库加载） |
| [`examples/pm4a_examples_bundle.json`](examples/pm4a_examples_bundle.json) | 导出/导入格式演示 |
| [`workflows/default_api.json`](workflows/default_api.json) | 浏览器预览生图用的内置 UNet API 图（可替换） |
| [`docs/wildcard-nesting.zh-CN.md`](docs/wildcard-nesting.zh-CN.md) | 嵌套 Wildcard / 顺序叶子空间说明与示例（[English](docs/wildcard-nesting.md)） |

若模板里加载器为空或模型名在你本机不存在，运行前请先选好模型。

## 依赖

- **额外依赖：** [`piexif`](https://pypi.org/project/piexif/)（`>=1.1.3`），用于 Image Saver / 预览图的 JPEG·WebP EXIF
- Pillow、NumPy、aiohttp 由 ComfyUI 提供
- **可选联动插件：**
  - [ComfyUI-Lora-Manager](https://github.com/willmiao/ComfyUI-Lora-Manager)：LoRA 搜索、自动嵌入与元数据 LoRA 回填
  - [ComfyUI-Autocomplete-Plus](https://github.com/newtextdoc1111/ComfyUI-Autocomplete-Plus)：Scheduler 栏目内标签自动补全
  - [ComfyUI-4A-NovelAI](https://github.com/tsukino4a/ComfyUI-4A-NovelAI)：NovelAI 生图节点（未安装时 PM4A 仍可独立使用）

未安装 `piexif` 时：PNG 仍可保存；JPEG/WebP 写元数据会报错（预览 WebP 可能静默跳过 EXIF）。

## 许可证

本项目以 [MIT License](LICENSE) 发布。

Image Saver 部分逻辑改编自 [ComfyUI-Image-Saver](https://github.com/alexopus/ComfyUI-Image-Saver)，详见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
