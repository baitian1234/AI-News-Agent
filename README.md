# 🤖 AI News Agent

<div align="center">

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**一个基于 Python + AsyncIO + AI 的自动化新闻分析系统**

专门用于追踪和分析全球人工智能动态的智能工具

[🚀 快速开始](#-快速开始) • [📖 功能特性](#-功能特性) • [⚙️ 配置说明](#️-配置说明) • [🤝 贡献指南](#-贡献指南)

</div>

## ✨ 功能特性

- 🔍 **多源数据抓取**：支持 Reddit、HackerNews、官方博客等多个数据源
- 🧠 **AI 智能分析**：使用 Moonshot AI 进行深度新闻分析和摘要
- 🔄 **异步处理架构**：基于 AsyncIO 的高性能并发处理
- 🎯 **智能去重**：基于 sentence-transformers 的文本相似度检测
- 📊 **结构化报告**：自动生成 Markdown 格式的分析报告
- ⏰ **定时任务调度**：支持 cron 表达式的自动化执行
- 🌍 **全球时区支持**：智能处理不同网站的时间格式
- 🛡️ **完善的错误处理**：自动重试和回退机制

## 📸 系统架构

```mermaid
graph TD
    A[数据源] --> B[数据抓取]
    B --> C[文本清洗]
    C --> D[智能去重]
    D --> E[AI分析]
    E --> F[报告生成]
    F --> G[定时调度]

    A1[Reddit] --> B
    A2[HackerNews] --> B
    A3[官方博客] --> B
    A4[RSS订阅] --> B

    E1[Moonshot AI] --> E
    E2[智能分类] --> E
    E3[趋势分析] --> E

    F1[日报] --> F
    F2[周报] --> F
    F3[趋势报告] --> F
```

## 🚀 快速开始

### 环境要求

- Python 3.8+
- 可访问国外网络（如需抓取国外数据源）

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/baitian1234/AI-News-Agent.git
cd AI-News-Agent
```

2. **安装依赖**
```bash
pip install -r requirements.txt
```

3. **配置设置**

复制配置模板并填入你的配置：
```bash
# 复制配置模板
cp config/apis.yaml.template config/apis.yaml
cp .env.template .env
```

编辑 `config/apis.yaml`，填入你的 API 密钥：
```yaml
moonshot:
  api_key: "your_moonshot_api_key"  # 获取：https://platform.moonshot.cn/
  model: "kimi-k2-0905-preview"
  base_url: "https://api.moonshot.cn/v1"
```

编辑 `.env` 文件：
```bash
MOONSHOT_API_KEY=your_moonshot_api_key_here
```

4. **运行系统**

```bash
# 交互模式运行
python main.py --mode interactive

# 或直接运行一次分析
python main.py --mode run --hours 24
```

## 📖 使用指南

### 基本命令

```bash
# 运行单次分析（默认24小时）
python main.py --mode run

# 分析指定时间范围
python main.py --mode run --hours 12

# 启动定时任务调度器
python main.py --mode scheduler

# 查看系统状态
python main.py --mode status

# 启用调试模式
python main.py --mode run --debug
```

### 交互模式

进入交互模式后可使用以下命令：

- `help` - 显示帮助信息
- `status` - 查看系统状态
- `run` - 运行一次分析
- `run N` - 分析过去 N 小时的数据
- `scheduler` - 启动定时任务
- `quit` - 退出程序

## ⚙️ 配置说明

### 主要配置文件

- **`config/apis.yaml`**：API密钥和数据源配置
- **`.env`**：环境变量配置

### 数据源配置

系统支持以下数据源：

```yaml
data_sources:
  reddit:
    enabled: true
    subreddits: ["MachineLearning", "artificial", "deeplearning"]

  hackernews:
    enabled: true

  official_sites:
    enabled: true
    sites:
      - name: "OpenAI Blog"
        url: "https://openai.com/news/rss.xml"
      - name: "Anthropic Blog"
        url: "https://www.anthropic.com/news"
      # ... 更多数据源
```

### 代理配置

如需访问国外网站，请配置代理：

```yaml
proxy:
  enabled: true
  http_proxy: "http://127.0.0.1:7890"
  https_proxy: "http://127.0.0.1:7890"
```

## 📊 输出文件

系统会在以下目录生成输出文件：

- **`output/reports/`**：生成的分析报告
  - `ai_news_report_YYYY-MM-DD.md`：每日报告
  - `weekly_report_YYYY-MM-DD_to_YYYY-MM-DD.md`：周报汇总

- **`output/analysis_results_YYYY-MM-DD.json`**：分析数据

- **`logs/`**：运行日志

- **`debug_output/`**：调试信息（仅调试模式下生成）

## 🔧 开发指南

### 项目结构

```
ai-news-agent/
├── main.py                 # 主入口文件
├── config/                 # 配置文件
│   ├── apis.yaml          # API配置
│   └── proxy_config.py    # 代理配置
├── data_sources/          # 数据抓取模块
│   ├── base_scraper.py   # 基础抓取类
│   ├── reddit_scraper.py # Reddit抓取器
│   ├── hackernews_scraper.py
│   └── official_sites_scraper.py
├── processors/            # 数据处理模块
│   ├── text_cleaner.py   # 文本清洗
│   └── embedding_deduplicator.py  # 去重处理
├── llm_analysis/          # AI分析模块
│   ├── summarizer.py     # 摘要生成
│   ├── report_generator.py  # 报告生成
│   └── trend_analyzer.py # 趋势分析
├── scheduler/             # 定时任务模块
└── output/               # 输出目录
```

### 技术栈

- **异步框架**：AsyncIO
- **AI分析**：Moonshot AI API
- **文本处理**：sentence-transformers, FAISS
- **数据抓取**：aiohttp, BeautifulSoup4, feedparser
- **任务调度**：APScheduler
- **报告生成**：Jinja2

## 🤝 贡献指南

我们欢迎所有形式的贡献！请查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详细信息。

### 贡献方式

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add some amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

## 📝 待办事项

- [ ] 支持更多数据源（Twitter、LinkedIn等）
- [ ] 添加 Web UI 界面
- [ ] 支持多语言报告生成
- [ ] 添加数据可视化图表
- [ ] 支持邮件/微信通知推送
- [ ] 添加用户权限管理
- [ ] 支持 Docker 部署

## 🐛 问题反馈

如果遇到问题，请：

1. 查看 [FAQ](docs/FAQ.md)
2. 搜索已有的 [Issues](https://github.com/yourusername/ai-news-agent/issues)
3. 创建新的 Issue，包含：
   - 详细的错误描述
   - 运行环境信息
   - 相关日志文件

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [Moonshot AI](https://platform.moonshot.cn/) - 提供强大的 AI 分析能力
- [sentence-transformers](https://github.com/UKPLab/sentence-transformers) - 文本向量化工具
- [FAISS](https://github.com/facebookresearch/faiss) - 高效相似度搜索
- 所有贡献者和使用者的支持

## ⭐ Star History

如果这个项目对你有帮助，请给我们一个 Star⭐！

[![Star History Chart](https://api.star-history.com/svg?repos=yourusername/ai-news-agent&type=Date)](https://star-history.com/#yourusername/ai-news-agent&Date)

---

<div align="center">

**[⬆ 回到顶部](#-ai-news-agent)**

Made with ❤️ by AI News Agent Community

</div>
