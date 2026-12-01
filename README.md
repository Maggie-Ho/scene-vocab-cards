# 多语言场景动漫单词卡（`scene-vocab-cards`）

> Turn vocabulary lists, wordbooks, or spoken life scenarios into illustrated comic vocabulary cards and offline interactive self-test pages.

把**词表截图、整本词书或口述生活场景**，做成带**图内词条、音标、中文释义与细弯箭头**的动漫故事单词卡。支持英语、法语、日语、韩语，默认交付**高清成品 PNG** 与**可点按隐藏的离线互动网页**（可按需导出 A4 打印 PDF）。

---

## 效果预览

| 温暖彩铅绘本（菜市场 8 词） | 15 词高密度 · 彩铅 vs 平涂线稿 | 韩语陶艺工坊（词典核音） | 离线互动自测（隐藏文字） |
| :---: | :---: | :---: | :---: |
| ![菜市场样卡](examples/market-storybook.jpg) | ![番茄彩铅](examples/tomato-pencil.jpg) | ![韩语陶艺工坊](examples/korean-pottery.jpg) | ![互动隐藏自测](examples/interactive-hide.jpg) |

<details>
<summary>查看平涂线稿漫画风格对比（同一组 15 词）</summary>

![番茄平涂线稿](examples/tomato-flat.jpg)

</details>

---

## 核心特点

- **让词义在故事里发生**：单词不是堆在图下面，而是贴在对应的实物与动作上（如 `scale` 指向秤、`weigh` 指向称重动作，`cash` 指向纸钞、`pay` 指向付款手势）。
- **底图与文字彻底分离（零错字且可编辑）**：先生成干净的无字故事底图，再根据实际画面坐标由 `scripts/render_cards.py` 叠加可编辑的单词、读音、释义与二次贝塞尔弯箭头；后期想改任何词条，直接修改 JSON 数据即可重渲。
- **三路输入**：支持**词表截图**（macOS 内置 `scripts/read_source.swift` 走 Vision OCR）、**整本词书**（提取去重并生成可搜索主题分类目录）、**口述生活场景**。
- **高密度与多画风**：默认单页 **12–15 词**（上限 16 词），默认**温暖彩铅绘本风**，也可切换**平涂线稿漫画风**或提供参考图。
- **多语言与权威词典核对**：支持 **英语（美式/英式 IPA）**、**法语（标准 IPA）**、**日语（汉字+假名）**、**韩语（谚文+实际标准音变，如 `찰흙 [찰흑]`、`빚다 [빋따]`）**，规则约束逐词核验音标与语义。
- **离线点按自测网页**：生成的自包含单文件 HTML 顶部提供「单词」「读音」「中文释义」三个独立开关；全关闭时保留空便签和箭头在原位，直接看图回忆。

---

## 安装方式

### 一键安装（推荐）

```bash
npx skills add Maggie-Ho/scene-vocab-cards
```

### 手动安装

克隆仓库到对应工具的 Skills 目录即可：

```bash
# Codex
git clone https://github.com/Maggie-Ho/scene-vocab-cards.git ~/.codex/skills/scene-vocab-cards

# Claude Code
git clone https://github.com/Maggie-Ho/scene-vocab-cards.git ~/.claude/skills/scene-vocab-cards

# Antigravity
git clone https://github.com/Maggie-Ho/scene-vocab-cards.git ~/.agents/skills/scene-vocab-cards
```

---

## 使用示例

在支持 Agent Skills 的工具中直接调用：

```text
用 $scene-vocab-cards 把这张词表做成一页在菜市场买水果的英语场景单词卡。
```

```text
用 $scene-vocab-cards 处理这份词书，先整理场景目录，再选一个生活场景做一张彩铅绘本风格的单词卡。
```

```text
用 $scene-vocab-cards 围绕“周末去陶艺工坊”做一张韩语场景单词卡，逐词核对标准发音。
```

### 本地渲染器手动运行

```bash
# 生成离线交互 HTML
python3 scripts/render_cards.py card.json --out card.html

# 同时导出 A4 打印版 PDF（需要本机 Chromium / Chrome）
python3 scripts/render_cards.py card.json --out card.html --pdf
```

---

## 目录结构

```text
scene-vocab-cards/
├── SKILL.md                  # 5 步工作流、画风规范与多语言核验规则
├── agents/openai.yaml        # Skill 元数据与默认提示
├── references/card-data.md   # 卡片 JSON 坐标与标注协议说明
├── assets/cards.css          # 柔和四色便签、自测显隐与 A4 打印样式
├── scripts/
│   ├── read_source.swift     # macOS 原生 PDFKit + Vision 截图/扫描件提取脚本
│   └── render_cards.py       # JSON -> 离线交互 HTML / A4 PDF 渲染脚本
└── examples/                 # 成品样式预览图
```

---

## 使用边界说明

- **整本大型词书**：面对数千词的大型词书，Skill 会先输出可搜索的场景分类工作目录并标记跨主题多义词供人工复核，再按场景分批生图，避免盲目批量消耗生图额度。
- **跨平台说明**：`scripts/read_source.swift` 依赖 macOS 系统框架（`PDFKit` / `Vision`）；在非 macOS 环境使用时，Skill 会自动改用宿主环境提供的读图与 OCR 能力。

## License

[MIT](LICENSE)
