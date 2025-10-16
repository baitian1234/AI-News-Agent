# 更新日志

本文件记录了 AI News Agent 项目的所有重要变更。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
并且本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [未发布]

### 新增
- 开源项目结构优化
- GitHub 模板和工作流
- 完整的贡献指南

### 变更
- 重构 CLAUDE.md 为中文文档
- 优化项目配置文件结构

## [1.0.0] - 2025-01-16

### 新增
- 🎉 首次发布 AI News Agent
- ✨ 基于 AsyncIO 的异步架构
- 🧠 Moonshot AI 集成进行智能分析
- 📰 支持多数据源抓取（Reddit、HackerNews、官方博客）
- 🔄 智能去重算法（sentence-transformers + FAISS）
- 📊 自动生成 Markdown 格式分析报告
- ⏰ 定时任务调度功能
- 🌍 智能时区处理
- 🛡️ 完善的错误处理和重试机制
- 🐍 Windows 平台兼容性

### 数据源支持
- Reddit 抓取器（支持多个 subreddits）
- HackerNews 抓取器
- 官方博客抓取器（OpenAI、Anthropic、DeepMind 等）
- RSS 订阅源支持

### AI 分析功能
- 深度新闻摘要（150-300字）
- 多维度分析（商业影响、市场前景、技术细节等）
- 智能分类和趋势识别
- 每日汇总和周报生成

### 技术特性
- 异步批量处理
- 信号量控制并发
- 指数退避重试
- 详细调试日志
- 结构化 JSON 输出

## [0.9.0] - 2025-01-15

### 新增
- 项目原型开发
- 基础数据抓取功能
- 简单的文本处理

### 修复
- f-string 格式化安全问题
- 时区处理错误

## [0.8.0] - 2025-01-10

### 新增
- 官网抓取优化
- 反爬虫机制处理
- RSS 链接更新

### 修复
- OpenAI 403 错误处理
- DeepMind RSS URL 修复
- 时间过滤问题修复

### 变更
- 简化日志输出格式
- 扩展 AI 关键词匹配

## [0.7.0] - 2025-01-09

### 新增
- AI 分析深度优化
- 调试信息自动保存
- 原文链接功能

### 修复
- 分析内容过于单薄的问题
- f-string 格式化错误

### 变更
- 系统提示词升级
- API 参数优化
- 分析字段扩展

## [0.6.0] - 2025-01-08

### 新增
- 基础时区处理功能
- 网页抓取时间检查

### 修复
- Anthropic 网站重复抓取问题
- RSS 时间解析错误

## [0.5.0] - 2025-01-05

### 新增
- 基础项目结构
- 简单的新闻抓取功能
- 配置文件管理

---

## 版本说明

### 版本号格式
本项目遵循语义化版本：`MAJOR.MINOR.PATCH`

- **MAJOR**: 不兼容的 API 更改
- **MINOR**: 向后兼容的新功能
- **PATCH**: 向后兼容的 Bug 修复

### 变更类型
- `新增` - 新功能
- `变更` - 对现有功能的更改
- `弃用` - 即将删除的功能
- `移除` - 已删除的功能
- `修复` - Bug 修复
- `安全` - 安全相关的修复

### 贡献指南
如果你想为项目做出贡献，请查看：
- [CONTRIBUTING.md](CONTRIBUTING.md)
- [GitHub Issues](https://github.com/yourusername/ai-news-agent/issues)
- [项目主页](https://github.com/yourusername/ai-news-agent)