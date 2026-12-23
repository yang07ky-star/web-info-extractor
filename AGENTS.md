# web-info-extractor 开发约定

## 目标与边界
给定一个 HTTP(S) 网页 URL，输出标题、按首次出现顺序去重的绝对链接及其数量。
使用 requests 获取页面，设置有限超时并处理失败。使用 beautifulsoup4 解析 HTML。
缺少标题时返回空字符串。无有效链接时返回空列表和零个链接。

## 工具与代码组织
- 使用 Python 3.12、uv 和 Git。运行时依赖用 `uv add`，开发工具用 `uv add --dev`，同步提交 pyproject.toml 与 uv.lock。
- 实现在 src/web_info_extractor/，后续测试放在 tests/。分离纯解析函数、HTTP 获取类和命令行入口。
- 采用 PEP 8、类型注解、清楚的英文命名和短函数，行宽 88。业务代码尽量在 100 行左右，原则上不超过 150 行。
- 保持命令行简单，避免额外框架。不要用集合的迭代顺序输出链接。

## 给 Coding Agent 的要求
先读相关文件并检查 Git 状态。只改与当前阶段有关的文件，保留已有改动，不改写历史。
开发时先验证样例，再验证异常路径。自动化测试要模拟网络，不能依赖公网。
不得把凭据、虚拟环境、缓存或个人信息写入仓库。报告实际执行的命令、结果和未验证事项。

## 实际结构与接口
- `src/web_info_extractor/__init__.py` 公开 PageInfo、FetchError、parse_html 与 WebInfoExtractor。
- `src/web_info_extractor/extractor.py` 实现解析与请求。解析不联网，按重定向后的地址补全链接。保留首次出现顺序，跳过纯锚点及无效地址；count 从 links 动态计算。
- `src/web_info_extractor/cli.py` 定义 main，对应 `uv run web-info-extractor URL`。成功输出 Title、Links 和逐行地址；请求失败输出到 stderr，返回 1。
- `examples/index.html` 是可复现的本地输入，启动方法见 README.md。
- `tests/test_extractor.py` 用 monkeypatch 和 Mock 隔离请求，检查解析、超时、重定向、错误原因及 CLI 输出。新增行为需补充结果断言。

## 验证和提交
首次使用运行 `uv sync --locked` 和 `uv run pre-commit install`。提交前在根目录依次运行：

```bash
uv run pytest --cov=web_info_extractor --cov-branch --cov-report=term-missing
uv run coverage json -o coverage.json
uv run ruff check .
uv run ruff format --check .
uv run pre-commit run --all-files
```

- 自编业务代码语句覆盖率须达到 100%，分支覆盖率至少 50%。按 coverage.json 的 totals 分别核算，不能只看合计 Cover。若有未覆盖分支，列明文件、行号、路径和原因。
- 不得使用覆盖率排除项或无效断言达标。失败时先查明哪项行为不符，再修改代码或测试。
- Ruff 使用 E4、E7、E9、F 规则。若格式检查失败，运行 `uv run ruff format .` 并检查差异后重新验证。
- 两个本地 pre-commit 钩子均通过 uv 调用锁定的 Ruff。提交前检查 `git diff --cached`，不要跳过钩子。
