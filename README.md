# web-finder

输入一个网址和若干关键词，自动沿同域链接抓取页面，找出包含关键词的内容，并生成 Markdown 与 JSON 报告。

这个工具适合课程网站、文档站、博客、帮助中心和普通服务端渲染网页。它不执行 JavaScript，因此纯前端渲染、登录墙后的内容以及 PDF 不在第一版处理范围内。

## 特点

- 只使用 Python 标准库，运行时无第三方依赖
- 从起始页开始进行同域广度优先抓取
- 限制最大深度和最大页数，避免误爬整站
- 默认读取并遵守 `robots.txt`
- 页面请求之间默认等待 0.8 秒
- 支持“任一关键词”或“全部关键词”匹配
- 提取标题、正文上下文、匹配词和相关性分数
- 输出 `results.md` 与 `results.json`
- 支持命令行参数和交互式输入

## 安装

需要 Python 3.9 或更高版本。

```bash
python3 -m pip install .
```

也可以不安装，直接在项目目录运行：

```bash
python3 -m web_finder --help
```

## 交互式使用

```bash
web-finder
```

程序会依次询问：

1. 起始网址
2. 关键词，用逗号分隔

## 命令行使用

```bash
web-finder https://example.com/ \
  --keyword "期末" \
  --keyword "考点" \
  --match any \
  --max-depth 2 \
  --max-pages 100
```

关键词也可以用中文或英文逗号一次传入：

```bash
web-finder https://example.com/ -k "期末,考点,背诵"
```

结果默认写入 `web-finder-output/`：

```text
web-finder-output/
├── results.json
└── results.md
```

## 参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `url` | 交互输入 | 起始网址 |
| `-k, --keyword` | 交互输入 | 关键词，可重复或逗号分隔 |
| `--match` | `any` | `any` 表示命中任意词，`all` 表示命中全部词 |
| `--max-depth` | `2` | 从起始页向外最多跟随几层链接 |
| `--max-pages` | `100` | 最多请求多少个 HTML 页面 |
| `--delay` | `0.8` | 两次页面请求的最短间隔，单位秒 |
| `--timeout` | `15` | 单次请求超时，单位秒 |
| `--include-subdomains` | 关闭 | 是否跟随起始主机的子域名 |
| `--output` | `web-finder-output` | 报告输出目录 |
| `--user-agent` | `web-finder/0.1` | 请求使用的 User-Agent |

## 输出示例

`results.md` 便于人工阅读，包含匹配页面、URL、得分和关键词上下文。`results.json` 便于后续脚本处理：

```json
{
  "start_url": "https://example.com/",
  "keywords": ["期末", "考点"],
  "mode": "any",
  "stats": {
    "pages_scanned": 18,
    "pages_discovered": 26,
    "robots_blocked": 1,
    "non_html_skipped": 2,
    "page_limit_reached": false,
    "errors": []
  },
  "results": [
    {
      "url": "https://example.com/notes",
      "title": "课程复习",
      "score": 12,
      "matched_terms": ["期末", "考点"],
      "snippets": ["……期末复习时重点关注……"]
    }
  ]
}
```

## 抓取边界

- 默认只跟随与起始 URL 完全相同的主机名。
- 自动忽略 `mailto:`、`tel:`、`javascript:` 和外部站点链接。
- 自动跳过非 HTML 响应，例如 PDF、图片和压缩包。
- 页面达到 `--max-pages` 时停止，并在报告中提示结果可能不完整。
- 抓取失败不会中止整次任务，错误会写入报告。
- 遇到登录页、验证码、站点条款或访问限制时，请遵守站点规则。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

其中 HTTP 集成测试会在本机回环地址启动临时服务器。在受限沙箱中运行时，可能需要允许本地端口监听。

## 开发

项目结构：

```text
web_finder/
├── crawler.py   # 抓取调度、HTTP 请求和深度/页数限制
├── extract.py   # HTML 正文与链接提取
├── search.py    # 关键词匹配与上下文
├── robots.py    # robots.txt 规则
├── report.py    # Markdown/JSON 报告
└── cli.py       # 命令行与交互模式
```

## License

MIT
