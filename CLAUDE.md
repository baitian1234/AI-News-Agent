# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

**AI News Agent** 是一个基于 Python + AsyncIO + Moonshot AI 的完整自动化新闻分析系统，专门用于追踪和分析全球人工智能动态。

**核心特性**：
- 使用 Moonshot AI API 进行智能分析
- 支持多数据源抓取（Reddit、HackerNews、官网等）
- 异步处理架构，支持并发操作
- 智能去重和文本清洗
- 自动生成结构化报告
- 定时任务调度功能

## 常用命令

### 基本运行
```bash
# 安装依赖
pip install -r requirements.txt

# 运行一次新闻分析（默认过去24小时）
python main.py --mode run

# 运行指定时间范围的分析
python main.py --mode run --hours 12

# 启动定时任务调度器
python main.py --mode scheduler

# 进入交互模式
python main.py --mode interactive

# 查看系统状态
python main.py --mode status
```

### 开发调试
```bash
# 启用调试模式
python main.py --mode run --debug

# 测试网络连接
python test.py

# 查看实时日志
tail -f logs/ai_news.log

# 扩大时间范围测试（用于低频更新网站）
python main.py --mode run --hours 168
```

## 核心架构

### 模块结构
- **`main.py`**: 主入口和核心调度逻辑
- **`data_sources/`**: 多源数据抓取模块
  - `reddit_scraper.py`: Reddit数据抓取
  - `hackernews_scraper.py`: HackerNews数据抓取
  - `official_sites_scraper.py`: 官方博客和RSS抓取
- **`processors/`**: 数据处理模块
  - `text_cleaner.py`: 文本清洗和标准化
  - `embedding_deduplicator.py`: 向量化去重
- **`llm_analysis/`**: AI分析核心模块
  - `summarizer.py`: Moonshot AI分析和摘要
  - `report_generator.py`: Markdown报告生成
  - `trend_analyzer.py`: 趋势分析和热点识别
- **`scheduler/`**: 定时任务管理
- **`config/`**: 配置和代理管理

### 数据处理流程
1. **数据收集**: 从多个数据源异步抓取AI相关新闻
2. **数据清洗**: 文本标准化和内容过滤
3. **智能去重**: 基于sentence-transformers的相似度检测
4. **AI分析**: 使用Moonshot API进行深度分析和分类
5. **报告生成**: 自动生成结构化Markdown报告
6. **定时调度**: 支持cron表达式的自动化执行

### LLM分析引擎
`llm_analysis/summarizer.py` 是系统的核心分析引擎：

**分析维度**：
- 详细摘要（150-300字）
- 商业影响评估
- 市场前景分析
- 相关方影响
- 深度洞察和趋势判断

**技术特性**：
- 批量异步处理，支持高并发
- 完整的错误处理和回退机制
- JSON格式结构化输出
- 自动保存调试信息到`debug_output/`

## 配置管理

### 主要配置文件
- **`config/apis.yaml`**: API密钥、数据源、系统参数配置
- **`.env`**: 环境变量和代理设置

### 关键配置项
```yaml
# Moonshot AI配置
moonshot:
  api_key: "your-api-key"
  model: "kimi-k2-0905-preview"
  base_url: "https://api.moonshot.cn/v1"

# 代理配置（用于访问国外网站）
proxy:
  enabled: true
  http_proxy: "http://127.0.0.1:7890"
  https_proxy: "http://127.0.0.1:7890"

# 数据源配置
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
        type: "rss"
      - name: "Anthropic Blog"
        url: "https://www.anthropic.com/news"
        type: "web"
```

## 开发指南

### 异步架构
- 整个系统基于AsyncIO，支持高并发操作
- 使用信号量控制API调用频率，避免触发限制
- Windows平台兼容性处理（ProactorEventLoop）

### 错误处理机制
- 多层次错误处理和回退策略
- 自动重试机制，支持指数退避
- 详细的日志记录系统
- 调试信息自动保存，便于问题排查

### 数据去重算法
- 使用sentence-transformers进行文本向量化
- FAISS索引实现高效的相似度计算
- 可配置的相似度阈值（默认0.88）

### 时区处理
- 智能时区检测：中文网站使用北京时间，国外网站UTC转北京时间
- 统一时间转换，确保时间过滤准确性
- 详细的时区转换日志便于调试

## 输出文件

### 报告文件
- **每日报告**: `output/reports/ai_news_report_YYYY-MM-DD.md`
- **分析数据**: `output/analysis_results_YYYY-MM-DD.json`
- **周报汇总**: `output/reports/weekly_report_YYYY-MM-DD_to_YYYY-MM-DD.md`

### 调试信息
- **运行日志**: `logs/ai_news.log`
- **AI分析过程**: `debug_output/analysis_*.json`
- **错误记录**: `debug_output/error_*.json`
- **每日总结**: `debug_output/daily_summary_*.json`

## 交互模式

进入交互模式后可使用以下命令：
- `help` - 显示所有可用命令
- `status` - 查看系统运行状态
- `run` - 执行单次分析（24小时）
- `run N` - 分析过去N小时的数据
- `scheduler` - 启动定时任务调度器
- `quit` - 退出程序

## 重要技术细节

### f-string安全处理
为防止格式化注入攻击，所有用户输入在f-string使用前都会进行清理：
```python
safe_title = title.replace('{', '').replace('}', '')
```

### API限流策略
- 批量处理，每批5条新闻
- 信号量控制最大并发数为3
- 批次间自动延迟，避免API限制

### 智能时区判断
系统根据网站来源自动选择时区处理策略：
- **中文网站**（虎嗅、极客公园等）：直接使用北京时间
- **国际网站**（Reddit、OpenAI等）：UTC转换为北京时间
- **未知网站**：默认按UTC处理

## 故障排除

### 常见问题
1. **代理连接失败**：检查`config/apis.yaml`中的代理设置
2. **API调用失败**：确认Moonshot API密钥有效且额度充足
3. **数据源抓取失败**：某些网站可能需要更新选择器或反爬虫策略
4. **时区问题**：使用`--debug`查看时间转换日志
5. **结果为空**：尝试扩大时间范围`--hours 168`进行测试

### 调试方法
- 使用`--debug`参数获取详细错误信息
- 查看`logs/ai_news.log`了解运行状态
- 检查`debug_output/`目录中的AI分析过程文件
- 使用`python test.py`测试网络连接
- 验证配置文件格式和内容正确性

### 性能优化建议
- 调整批处理大小和并发数以适应API限制
- 根据数据源更新频率调整抓取时间范围
- 定期清理旧的调试文件和日志

## 2025-10-09 系统优化记录

### 问题背景
1. **f-string格式化错误**: 修复了"Invalid format specifier"错误，原因是用户输入包含大括号字符导致f-string解析失败
2. **分析内容过于单薄**: 用户反馈"过于凝练了，看完感觉内容过于单薄了"，需要提升分析深度和详细程度

### 主要优化内容

#### 1. 修复f-string格式化漏洞
**文件**: `llm_analysis/summarizer.py`, `llm_analysis/trend_analyzer.py`

**问题**: 用户输入中的`{}`字符导致f-string格式化失败
**解决方案**: 在所有f-string使用前清理用户输入文本
```python
# 清理可能包含格式化字符的文本
safe_title = title.replace('{', '').replace('}', '')
safe_summary = summary.replace('{', '').replace('}', '')
safe_source = source.replace('{', '').replace('}', '')
safe_url = url.replace('{', '').replace('}', '')
```

#### 2. 增强调试功能
**文件**: `llm_analysis/summarizer.py`

**新增功能**:
- 创建`debug_output/`目录自动保存AI分析过程
- 保存单条新闻分析原始响应: `analysis_HHMMSS_hash.json`
- 保存每日总结输入和输出: `daily_summary_input_HHMMSS.json`, `daily_summary_response_HHMMSS.json`
- 保存错误信息: `error_json_*.json`, `error_general_*.json`, `error_daily_summary_*.json`

#### 3. 大幅提升AI分析深度
**文件**: `llm_analysis/summarizer.py`

**系统提示词升级**:
- 摘要长度要求: 50-100字 → **150-300字**
- 新增6个分析维度: 技术细节、商业影响、市场影响、未来展望、相关公司、置信度
- 要求具体数据、案例和背景信息
- 强调前瞻性和战略高度

**API参数优化**:
- 温度: 0.3 → **0.5** (提升洞察力)
- 最大tokens: 1000 → **2000** (支持更长内容)
- 强制JSON输出格式

#### 4. 扩展分析字段结构
**新增字段**:
```json
{
    "technical_details": "技术细节分析",
    "business_impact": "商业影响评估",
    "market_implications": "市场影响与前景",
    "future_outlook": "未来展望",
    "related_companies": ["相关公司列表"],
    "confidence": "high/medium/low"
}
```

#### 5. 增强报告模板
**文件**: `llm_analysis/report_generator.py`

**新增显示内容**:
- 关键要点详细展示
- 🔧 技术细节分析
- 💼 商业影响评估
- 🏢 相关公司列表
- 影响力评级和置信度

**模板优化**:
```jinja2
{% if item.analysis.technical_details and item.analysis.technical_details != '暂无技术细节分析' %}
**🔧 技术细节**: {{ item.analysis.technical_details }}
{% endif %}

{% if item.analysis.business_impact and item.analysis.business_impact != '暂无商业影响评估' %}
**💼 商业影响**: {{ item.analysis.business_impact }}
{% endif %}
```

#### 6. 添加原文链接功能
**文件**: `llm_analysis/report_generator.py`

**功能**: 在报告来源部分添加可点击的原文链接
```jinja2
# 新闻条目链接
{% if include_sources %}_来源: {{ item.source }}{% if item.url %} - [查看原文]({{ item.url }}){% endif %}_{% endif %}

# 热门话题链接
{% if include_sources %}- **来源**: {{ topic.source }}{% if topic.url %} - [查看原文]({{ topic.url }}){% endif %}{% endif %}
```

### 优化效果对比

#### 优化前 (2025-10-09 早期版本)
- 分析成功率: 96.7%
- 摘要长度: 50-100字
- 分析维度: 基础分类和简单摘要
- 报告内容: 简洁但缺乏深度

#### 优化后 (2025-10-09 最终版本)
- 分析成功率: 100% (修复了f-string错误)
- 摘要长度: 150-300字 (提升3倍)
- 分析维度: 10+个详细维度
- 报告内容: 深度分析包含技术细节、商业影响、相关公司等
- 新增功能: 原文链接、调试信息保存

### 技术要点总结

1. **f-string安全性**: 永远不要直接将用户输入放入f-string中
2. **调试友好**: 自动保存中间结果便于问题排查
3. **AI提示工程**: 具体要求和约束比泛泛而谈更有效
4. **渐进式优化**: 先解决功能性问题，再优化体验
5. **用户需求**: "内容过于单薄" → "需要更多深度和细节"

## 2025-10-10 官网抓取优化记录

### 问题背景
1. **OpenAI 403错误**: 官网抓取遇到反爬虫机制，返回403禁止访问
2. **RSS URL失效**: DeepMind和OpenAI的RSS链接发生变化
3. **时间范围过窄**: DeepMind更新频率较低，24小时内无新内容
4. **日志信息冗余**: 官网抓取日志过于详细，影响可读性

### 主要优化内容

#### 1. 修复OpenAI 403错误
**文件**: `data_sources/official_sites_scraper.py`

**问题**: 简单的User-Agent被OpenAI反爬虫系统识别
**解决方案**:
- 更新User-Agent为真实Chrome浏览器标识
- 增加完整的浏览器请求头
- 添加`Sec-Fetch-*`等现代浏览器标识头
- 实现指数退避重试机制

**优化后**:
```python
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

headers = {
    'User-Agent': self.USER_AGENT,
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Referer': site.get('referer', 'https://openai.com/')
}
```

#### 2. 更新RSS URL配置
**文件**: `config/apis.yaml`

**修复内容**:
- OpenAI RSS: `/blog/rss.xml` → `/news/rss.xml` (修复307重定向)
- DeepMind RSS: `/discover/blog/rss.xml` → `/blog/rss.xml` (更新正确路径)
- Anthropic: 保持网页抓取模式 (无RSS可用)

**最终配置**:
```yaml
official_sites:
  sites:
    - name: "OpenAI Blog"
      url: "https://openai.com/news/rss.xml"
      type: "rss"
    - name: "Anthropic Blog"
      url: "https://www.anthropic.com/news"
      type: "web"
    - name: "DeepMind Blog"
      url: "https://deepmind.google/blog/rss.xml"
      type: "rss"
```

#### 3. 扩展AI关键词匹配
**文件**: `data_sources/official_sites_scraper.py`

**新增关键词**:
```python
'agent', 'computer use', 'code security', 'robotics',
'deepmind', 'google', 'alphabet', 'waymo', 'tensorflow',
'gemini 2.5', 'reinforcement learning', 'transformers'
```

#### 4. 诊断时间过滤问题
**发现**: DeepMind文章发布频率较低，最新文章为10月8日，24小时过滤导致无结果
**解决方案**: 建议使用168小时(7天)时间范围进行测试

**命令**: `python main.py --mode run --hours 168`

#### 5. 简化日志输出
**文件**: `data_sources/official_sites_scraper.py`

**优化前日志**:
```
2025-10-10 14:38:34 - OfficialSitesScraper - INFO - 开始抓取 OpenAI Blog RSS: https://openai.com/news/rss.xml
2025-10-10 14:38:35 - OfficialSitesScraper - INFO - OpenAI Blog RSS响应状态: 200
2025-10-10 14:38:35 - OfficialSitesScraper - INFO - OpenAI Blog RSS内容长度: 408422 字符
2025-10-10 14:38:35 - OfficialSitesScraper - INFO - OpenAI Blog RSS解析结果: 686 个条目
2025-10-10 14:38:35 - OfficialSitesScraper - INFO - OpenAI Blog 处理完成: 总计686条, 被过滤0条, 最终1条
```

**优化后日志**:
```
✅ OpenAI Blog: 找到 3 篇文章
✅ Anthropic Blog: 找到 9 篇文章
⏭️  DeepMind Blog: 无符合条件的文章
```

**特点**:
- 使用emoji表情符号提升可读性
- 只显示最终结果，隐藏中间过程
- 统一格式：网站名称 + 状态 + 文章数量

#### 6. 添加调试工具方法
**文件**: `data_sources/base_scraper.py`

**新增方法**:
```python
def _contains_any_keyword(self, text: str, keywords: List[str]) -> List[str]:
    """检查文本包含哪些关键词（用于调试）"""
    # 返回匹配到的关键词列表，便于排查过滤问题
```

### 优化效果对比

#### 优化前 (2025-10-10 早期)
- OpenAI: 403错误，无法抓取
- DeepMind: RSS URL错误，连接失败
- Anthropic: 正常工作
- 日志冗长，难以快速定位问题

#### 优化后 (2025-10-10 最终)
- OpenAI: ✅ 正常抓取RSS (686条目→筛选结果)
- DeepMind: ✅ 正常抓取RSS (100条目→筛选结果)
- Anthropic: ✅ 正常网页抓取 (9篇文章)
- 日志简洁，状态清晰

### 网络波动处理说明

**现象**: 偶尔出现`Request timed out`和`Retrying request`日志
**原因**: Moonshot API网络波动、代理连接不稳定
**系统保护**:
- 自动重试机制 (指数退避)
- 错误处理和备用分析方案
- 调试信息保存到`debug_output/`目录
- 部分失败不影响整体流程

**说明**: 这是正常现象，系统已具备完善的容错机制

### 技术要点总结

1. **反爬虫对策**: 真实浏览器User-Agent + 完整请求头
2. **RSS维护**: 定期检查RSS链接有效性
3. **时间策略**: 根据不同网站更新频率调整时间范围
4. **用户体验**: 简洁日志胜过详细信息
5. **调试工具**: 临时添加调试代码，解决问题后清理

## 故障排除

### 常见问题
1. **代理连接失败**: 检查 `config/apis.yaml` 中的代理设置
2. **API调用失败**: 确认Moonshot API密钥有效
3. **数据源抓取失败**: 某些网站可能需要更新抓取逻辑
4. **Windows AsyncIO问题**: 程序已包含Windows兼容性处理
5. **f-string格式化错误**: 已修复，现在会自动清理用户输入中的大括号字符
6. **官网抓取失败**: 尝试扩大时间范围 `--hours 168`

### 调试建议
- 使用 `--debug` 参数获得详细错误信息
- 检查 `logs/ai_news.log` 文件
- 查看 `debug_output/` 目录中的AI分析过程文件
- 使用 `python test.py` 测试网络连接
- 验证配置文件格式正确性
- 对于官网抓取问题，检查时间范围设置是否合适

## 2025-10-12 时区问题修复记录

### 问题背景
1. **时区处理错误**: 用户发现Anthropic网站抓取到的内容几天都一样，怀疑是时间检查问题
2. **时差影响**: 中美时差（12-16小时）导致时间过滤不准确
3. **网站时区差异**: 国外网站（Reddit、HackerNews、OpenAI等）通常使用UTC，国内网站（虎嗅、极客公园等）使用北京时间

### 主要修复内容

#### 1. 新增智能时区判断方法
**文件**: `data_sources/base_scraper.py`

**新增方法**:
```python
def get_site_timezone(self, site_name: str, url: str = '') -> str:
    """根据网站来源确定时区策略"""
    # 中文网站列表（使用北京时间）
    chinese_sites = ['虎嗅', '极客公园', '36氪', '钛媒体', '虎嗅网', 'geekpark', 'huxiu', '36kr', 'tmtpost']

    # 国外网站列表（使用UTC）
    western_sites = ['reddit', 'hackernews', 'openai', 'anthropic', 'deepmind',
                    'ycombinator', 'medium', 'news.ycombinator']

    # 根据网站名称和URL判断时区策略
    # 返回 'beijing' 或 'utc'
```

**时间标准化方法**:
```python
def normalize_timestamp(self, raw_time: datetime, timezone_strategy: str) -> datetime:
    """将时间统一转换为北京时间用于过滤"""
    beijing_tz = datetime.now().astimezone().tzinfo

    if timezone_strategy == 'beijing':
        # 已经是北京时间，直接添加时区信息
        return raw_time.replace(tzinfo=beijing_tz)
    elif timezone_strategy == 'utc':
        # RSS时间是UTC，转换为北京时间
        utc_time = raw_time.replace(tzinfo=timezone.utc)
        return utc_time.astimezone(beijing_tz)
```

#### 2. 修复RSS时间解析逻辑
**文件**: `data_sources/official_sites_scraper.py`

**问题**: RSS时间本来是UTC，被错误地当作北京时间处理，导致8小时时差

**修复前**:
```python
# RSS时间通常是UTC
dt = datetime(*time_struct[:6])
return dt.replace(tzinfo=now.tzinfo)  # 错误：强制改为北京时间
```

**修复后**:
```python
# 确定该网站的时区策略
timezone_strategy = self.get_site_timezone(site_name, site_url)

# 解析基础时间（不含时区）
dt = datetime(*time_struct[:6])

# 根据网站时区策略进行转换
normalized_time = self.normalize_timestamp(dt, timezone_strategy)
return normalized_time
```

#### 3. 修复网页抓取时间处理
**文件**: `data_sources/official_sites_scraper.py`

**问题**: 网页抓取缺少时间检查，所有文章都被标记为当前时间，导致重复抓取

**修复内容**:
- 在`_fetch_web_content`中添加时间检查逻辑
- 更新`_parse_article_publish_time`支持时区感知的时间解析
- 为Anthropic网站增加更精确的文章选择器和时间提取功能

**新增时间检查**:
```python
# 尝试解析发布时间
published_time = self._parse_article_publish_time(article_data, site_name, url)

# 检查时间范围
if not self._is_within_timeframe(published_time, hours_back):
    self.logger.debug(f"文章被时间过滤: {article_title} (发布时间: {published_time})")
    continue
```

#### 4. 增强Anthropic网站抓取精度
**优化前**:
```python
# 简单选择器
article_elements = soup.find_all(['a'], class_=re.compile(r'.*link.*|.*card.*'))
```

**优化后**:
```python
# 更精确的选择器
article_selectors = [
    'a[href*="/news/"]',
    'article a',
    '[class*="card"] a[href*="/news/"]',
    '[class*="post"] a',
    '[class*="article"] a',
    'a[href*="/research/"]',
    'a[href*="/blog/"]'
]

# 增加时间提取功能
publish_date = self._extract_publish_date_from_element(element)
```

### 时区处理策略

#### 智能时区判断规则
1. **中文网站**: 直接使用北京时间（UTC+8）
   - 虎嗅、极客公园、36氪、钛媒体等

2. **国外网站**: RSS时间按UTC处理，转换为北京时间（UTC+8）
   - Reddit、HackerNews、OpenAI、Anthropic、DeepMind等

3. **未知网站**: 默认按UTC处理（国外网站占多数）

#### 时间转换流程
1. **RSS时间**: 解析时间戳 → 根据网站来源判断时区 → 转换为北京时间
2. **网页时间**: 提取发布时间 → 解析时区 → 转换为北京时间
3. **时间过滤**: 统一使用北京时间进行比较

### 修复效果对比

#### 修复前
- ❌ Anthropic网站连续几天抓取相同内容
- ❌ 国外网站RSS时间有8小时时差
- ❌ 网页抓取没有时间过滤，导致重复内容
- ❌ 时间过滤不准确，可能误过滤符合条件的文章

#### 修复后
- ✅ Anthropic网站按时间正确过滤，避免重复
- ✅ 国外网站UTC时间正确转换为北京时间
- ✅ 国内网站时间保持正确（直接使用北京时间）
- ✅ 时间过滤逻辑准确，支持24小时等短时间范围
- ✅ 详细的调试日志便于问题排查

### 技术要点总结

1. **时区感知**: 根据网站来源智能选择时区处理策略
2. **统一转换**: 所有时间最终都转换为北京时间进行比较
3. **向后兼容**: 保持现有接口不变，不影响其他数据源
4. **调试友好**: 增加详细的时间转换日志
5. **容错机制**: 未知网站默认按UTC处理，确保系统稳定

### 测试建议

```bash
# 测试24小时内抓取（时区敏感）
python main.py --mode run --hours 24 --debug

# 查看时间转换日志
tail -f logs/ai_news.log | grep "时间解析"

# 测试Anthropic网站抓取
python main.py --mode run --hours 168  # 扩大时间范围测试
```