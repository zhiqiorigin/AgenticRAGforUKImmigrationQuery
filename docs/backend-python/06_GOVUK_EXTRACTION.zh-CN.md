# GOV.UK Extraction 模块说明

本文档说明外部 `apps/extractiontool` 被整合进后端后的新位置、职责、运行方式，以及未来如何接入 FastAPI 远程操控。

## 模块定位

Extraction 是 GOV.UK 数据进入系统前的第一步，负责从 GOV.UK 抓取页面并转换成后续 importer 可以使用的文本 JSONL。

它和 backend ingestion 的关系是：

```text 
Extraction
  -> 抓取 GOV.UK HTML JSONL
  -> 转换为 cleaned text JSONL

Ingestion
  -> 读取 cleaned text JSONL
  -> 写入 SourceDocument
  -> 可选向量化为 DocumentChunk
```

换句话说：

```text
extraction = 从 GOV.UK 拿数据
ingestion  = 把数据导入后端数据库
```

## 新目录位置

核心模块放在：

```text
app/ingestion/govuk/extraction/
  crawler/
    config.py
    run.py
    spider.py
    storage.py
    url_rules.py
  html_to_text.py
  service.py
```

命令入口放在：

```text
app/scripts/extract_govuk.py
app/scripts/convert_govuk_html_to_text.py
```

默认输出目录：

```text
data/extraction/raw/
data/extraction/text/
```

这些输出文件是运行产物，不应提交到 git。

## 为什么放在这个位置

选择 `app/ingestion/govuk/extraction/` 的原因：

- 它属于 GOV.UK 数据接入流程。
- 它是 importer 的前置步骤。
- 它不是 API route，也不是 RAG 核心逻辑。
- 未来 FastAPI 可以直接调用 `service.py`。
- 当前仍可以通过 `python -m ...` 独立执行。

## 独立运行：抓取并转换

在后端目录执行：

```bash
cd apps/backend-python
python -m app.scripts.extract_govuk
```

默认会输出：

```text
data/extraction/raw/govuk_pages.jsonl
data/extraction/raw/govuk_pages_categories.jsonl
data/extraction/text/govuk_pages_text.jsonl
```

可指定输出路径：

```bash
python -m app.scripts.extract_govuk \
  --raw-output data/extraction/raw/govuk_pages.jsonl \
  --text-output data/extraction/text/govuk_pages_text.jsonl
```

可限制爬取范围，用于测试：

```bash
python -m app.scripts.extract_govuk --max-top-categories 1 --max-branch-depth 2
```

## 独立运行：只做 HTML 转文本

如果已经有 raw HTML JSONL，可以只运行转换：

```bash
cd apps/backend-python
python -m app.scripts.convert_govuk_html_to_text \
  --input data/extraction/raw/govuk_pages.jsonl \
  --output data/extraction/text/govuk_pages_text.jsonl
```

这个步骤不需要联网，也不需要启动 FastAPI。

## 转换后导入数据库

生成 text JSONL 后，可以交给现有 importer：

```bash
python -m app.scripts.import_govuk \
  --file data/extraction/text/govuk_pages_text.jsonl
```

如果只想先导入 SourceDocument，不做向量化：

```bash
python -m app.scripts.import_govuk \
  --file data/extraction/text/govuk_pages_text.jsonl \
  --no-vectorize
```

## 未来 FastAPI 接入方式

后续可以新增一个 API route，例如：

```text
POST /api/admin/extraction/govuk/run
POST /api/admin/extraction/govuk/convert
GET  /api/admin/extraction/runs/{id}
```

FastAPI route 不应直接写 crawler 逻辑，而应该调用：

```text
app.ingestion.govuk.extraction.service
```

目前 service 层已经提供：

```text
crawl_govuk_pages()
convert_govuk_html_to_text()
run_extraction_pipeline()
```

未来远程操控时建议增加：

- `ExtractionRun` 数据模型。
- 后台任务状态记录。
- 防止重复运行的锁。
- 运行日志保存。
- 管理员权限控制。
- 可配置 max category、depth、输出路径。

## 当前依赖

Crawler 需要：

```text
scrapy
```

如果使用 MongoDB 存储，还需要：

```text
pymongo
```

默认本地 JSONL 输出不需要 MongoDB。

## 注意事项

- GOV.UK 抓取需要网络访问。
- 完整抓取可能耗时较长。
- 不建议在普通请求线程里同步跑完整 crawler。
- 未来接 FastAPI 时应使用后台任务或任务队列。
- 当前最适合的使用方式仍是本地命令行运行 extraction，再运行 importer。

