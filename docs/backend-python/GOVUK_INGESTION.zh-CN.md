# GOV.UK 数据接入

本文说明 GOV.UK extraction、HTML 转文本、数据库导入和未来后台接入方式。

## 数据流

```text
Extraction
  -> 抓取 GOV.UK HTML JSONL
  -> 转换为 cleaned text JSONL

Ingestion
  -> 读取 cleaned text JSONL
  -> 写入 SourceDocument
  -> 可选向量化为 DocumentChunk
```

`extraction` 负责从 GOV.UK 拿数据；`ingestion` 负责把数据导入后端数据库。

## 代码位置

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

app/scripts/extract_govuk.py
app/scripts/convert_govuk_html_to_text.py
app/scripts/import_govuk.py
```

默认输出：

```text
data/extraction/raw/
data/extraction/text/
```

这些文件是运行产物，不应提交到 git。

## 抓取并转换

```powershell
cd apps/backend-python
python -m app.scripts.extract_govuk
```

默认输出：

```text
data/extraction/raw/govuk_pages.jsonl
data/extraction/raw/govuk_pages_categories.jsonl
data/extraction/text/govuk_pages_text.jsonl
```

限制抓取范围：

```powershell
python -m app.scripts.extract_govuk --max-top-categories 1 --max-branch-depth 2
```

## 只做 HTML 转文本

```powershell
cd apps/backend-python
python -m app.scripts.convert_govuk_html_to_text `
  --input data/extraction/raw/govuk_pages.jsonl `
  --output data/extraction/text/govuk_pages_text.jsonl
```

## 导入数据库

```powershell
python -m app.scripts.import_govuk `
  --file data/extraction/text/govuk_pages_text.jsonl
```

只导入 `SourceDocument`，不向量化：

```powershell
python -m app.scripts.import_govuk `
  --file data/extraction/text/govuk_pages_text.jsonl `
  --no-vectorize
```

## 后续后台化

未来可以新增管理员 API：

```text
POST /api/admin/extraction/govuk/run
POST /api/admin/extraction/govuk/convert
GET  /api/admin/extraction/runs/{id}
```

API route 不应直接写 crawler 逻辑，应调用：

```text
app.ingestion.govuk.extraction.service
```

后台化前需要补：

- `ExtractionRun` 数据模型；
- 后台任务状态记录；
- 防重复运行锁；
- 运行日志保存；
- 管理员权限控制；
- 可配置 max category、depth、输出路径。

## 注意事项

- GOV.UK 抓取需要网络访问；
- 完整抓取可能耗时较长；
- 不建议在普通请求线程同步跑完整 crawler；
- 当前最适合本地命令行运行 extraction，再运行 importer。
