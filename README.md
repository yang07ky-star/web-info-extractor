# web-info-extractor

输入一个 HTTP 或 HTTPS 地址，输出网页标题及按首次出现顺序去重的链接。
程序只下载目标页，不会逐个访问提取到的链接，也不执行 JavaScript。

## 快速运行

安装 [uv](https://docs.astral.sh/uv/getting-started/installation/) 后，在项目根目录执行以下命令。项目选择 Python 3.12。

```bash
uv sync --locked
uv run web-info-extractor https://example.com/
```

如需稳定复现结果，先在一个终端运行以下命令，保持该窗口打开。

```bash
uv run python -m http.server 8765 --bind 127.0.0.1 --directory examples
```

在同一项目目录打开第二个终端，执行 `uv run web-info-extractor http://127.0.0.1:8765/`。完成后回到第一个窗口按 Ctrl+C 结束服务。

```text
Title: Example Page
Links: 2
- http://127.0.0.1:8765/docs
- https://example.com/about
```

## 行为约定

- 缺少标题时标题为空，无有效链接时数量为 0。基于最终响应 URL 解析相对路径、查询串与协议相对链接。
- 忽略空值、纯页内锚点、含未转义空白的地址、错误端口和非 HTTP(S) 链接。保留路径后的查询串及片段，按解析后的完整字符串去重。
- 请求使用 10 秒连接和读取超时。输入地址无效、请求失败或返回 HTTP 错误时，命令向标准错误输出原因并返回 1。

## Python 接口

```python
from web_info_extractor import WebInfoExtractor, parse_html

page = parse_html('<title>Docs</title><a href="/guide">Go</a>', "https://example.org/")
assert page.links == ["https://example.org/"]
assert page.count == 1

# 如需实际取回网页，可调用 WebInfoExtractor(timeout=5).extract(url)。
```

## 开发与检查

首次克隆后在仓库根目录安装提交钩子。每次提交时，两个钩子会检查整个项目，不会自动改写文件。

```bash
uv sync --locked
uv run pre-commit install
uv run pytest --cov=web_info_extractor --cov-branch --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
uv run pre-commit run --all-files
```

测试通过模拟响应验证请求成功、重定向、超时和 HTTP 错误，无需访问外部网站。
