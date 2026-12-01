# 多语言场景卡数据

一份 UTF-8 JSON 对应一页。以下为实际导出格式中的一条标注。

```json
{
  "target_lang": "en-US",
  "support_lang": "zh-CN",
  "annotation_style": "soft",
  "title": "周末去菜市场",
  "target_title": "At the Farmers’ Market",
  "story": "询价 → 称重 → 付款 → 找零",
  "illustration": {
    "file": "assets/market-art.jpg",
    "width": 1152,
    "height": 1536,
    "alt": "顾客在水果摊问价，摊主称重，顾客付钱后拿到零钱和小票。"
  },
  "annotations": [
    {
      "term": "scale",
      "reading": "/skeɪl/",
      "gloss": "n. 秤",
      "cue": "称重时秤盘下方的绿色表盘",
      "label": [60, 38],
      "anchor": [68, 34]
    }
  ]
}
```

- 图像文件相对 JSON 解析，支持 PNG、JPEG、WebP。`width` 和 `height` 填实际像素尺寸，保留底图比例。纯装饰画面不做箭头落点。
- `label` 是词条框的中心，`anchor` 是箭头尖。每对坐标按底图百分比计，左上是 `[0, 0]`，右下是 `[100, 100]`。根据实际图的位置填写。词条框在箭头上方，从框边自然引出。
- `cue` 是可选的校对说明，`story` 可作为成品上的顺序提示。词形、音标、词性与简短释义均可直接编辑。复杂义项使用视觉脚本或词书目录附注。
- `python3 <skill-dir>/scripts/render_cards.py <card.json> --out <card.html>` 导出自包含、离线可用的交互 HTML，可独立显示或隐藏单词、读音和中文释义。隐藏文字不改变标签和箭头位置。截图完整显示的卡片作为 PNG。需要打印 PDF 时加 `--pdf`，可用 `--chrome` 指定 Chromium 可执行文件。可以依次传入多个 JSON，开关作用于所有含图内词条的卡片。
- 早期以 `panels` 保存的卡片仍可用原结构导出。新卡使用 `annotations` 做图内排版。

## 截图与 PDF 提取

`swift <skill-dir>/scripts/read_source.swift <文件>` 用 macOS 本机 Vision 读截图，用 PDFKit 读文字 PDF。短文字层或纯扫描页使用 OCR。页面带有部分文字层、同时还有扫描词表时可加 `--ocr`。

结果每页包含方法及文字或 OCR 行。OCR 坐标从左上起，区间为 0–1，依次是 x、y、宽、高。对照坐标重组表列，低置信度和断词回看原图。OCR 容易把 IPA 当成相似拉丁字母，即使置信度高也需要核对音标。无法读的页面会保留页码和问题。

- 新卡使用 `"annotation_style": "soft"` 启用柔和彩色标签与弧形箭头。可在词条中用 `bend`（-0.5 到 0.5）调节弯曲方向和程度，默认 0.12。

## 语言和读音

`target_lang` 使用 BCP 47 标签，如 `en-US`、`fr-FR`、`ja-JP`、`ko-KR`；`support_lang` 标识释义语言，如 `zh-CN`。每个词条的 `term` 是目标语言原文，`reading` 是经核实、适合目标语言的读音：英语和法语可用 IPA；日语可用假名；韩语可用方括号中的标准发音。用户要求的其他读法按要求标注。标签的语言属性跟随 `target_lang`，要在目标设备检查字体与字形。

在词条数据或另附清单中保留词书位置、词典或原始教材的核验链接、发音地区和核对状态。若无法核实，则记录待核对并避免在正式卡上当作已确认。
