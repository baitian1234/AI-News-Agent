# 贡献指南

感谢你对 AI News Agent 项目的关注！我们欢迎所有形式的贡献，包括但不限于：

- 🐛 报告 Bug
- 💡 提出新功能建议
- 📝 改进文档
- 🔧 提交代码修复
- ✨ 开发新功能
- 🧪 编写测试用例
- 🌍 翻译和本地化

## 🚀 开始贡献

### 环境准备

1. **Fork 项目**
   ```bash
   # 在 GitHub 上 Fork 项目，然后克隆到本地
   git clone https://github.com/yourusername/ai-news-agent.git
   cd ai-news-agent
   ```

2. **设置开发环境**
   ```bash
   # 创建虚拟环境（推荐）
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # 或
   venv\Scripts\activate  # Windows

   # 安装依赖
   pip install -r requirements.txt

   # 安装开发依赖
   pip install -r requirements-dev.txt  # 如果存在
   ```

3. **配置开发设置**
   ```bash
   # 复制配置模板
   cp config/apis.yaml.template config/apis.yaml
   cp .env.template .env

   # 编辑配置文件，填入你的 API 密钥等
   ```

### 开发流程

1. **创建分支**
   ```bash
   # 从 main 分支创建新的特性分支
   git checkout main
   git pull origin main
   git checkout -b feature/your-feature-name
   # 或修复分支
   git checkout -b fix/bug-description
   ```

2. **开发与测试**
   - 编写代码时请遵循项目的代码风格
   - 确保代码有适当的注释和文档
   - 运行测试确保功能正常
   - 使用 `python main.py --mode run --debug` 测试你的更改

3. **提交更改**
   ```bash
   # 添加更改
   git add .

   # 提交（使用清晰的提交信息）
   git commit -m "feat: add new data source support"
   # 或
   git commit -m "fix: resolve timezone handling issue"
   ```

## 📝 提交规范

我们使用 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

- `feat:` 新功能
- `fix:` 修复 Bug
- `docs:` 文档更改
- `style:` 代码格式化（不影响功能）
- `refactor:` 代码重构
- `test:` 添加或修改测试
- `chore:` 构建过程或辅助工具的变动

**示例**：
```
feat: add support for Twitter API v2
fix: resolve timezone conversion for RSS feeds
docs: update installation instructions
```

## 🐛 报告 Bug

在报告 Bug 前，请：

1. **搜索已有 Issues**：确保 Bug 未被报告
2. **检查最新版本**：确认问题在最新版本中仍然存在
3. **准备复现信息**：提供详细的复现步骤

**Bug 报告模板**：
```markdown
## Bug 描述
简要描述 Bug 的具体情况

## 复现步骤
1. 运行 `python main.py --mode run --hours 24`
2. 查看生成的报告
3. 发现 ...

## 期望行为
描述你期望发生的正确行为

## 实际行为
描述实际发生的情况

## 环境信息
- OS: [e.g. Windows 11 / macOS 13.0 / Ubuntu 22.04]
- Python 版本: [e.g. 3.9.7]
- 项目版本: [e.g. v1.0.0]

## 额外信息
- 相关日志文件
- 错误截图
- 其他有助于解决问题的信息
```

## 💡 功能建议

提出新功能建议时，请：

1. **搜索已有 Issues**：避免重复建议
2. **描述使用场景**：说明为什么需要这个功能
3. **提供设计方案**：如果有想法，可以描述实现方案

**功能建议模板**：
```markdown
## 功能描述
简要描述建议的功能

## 使用场景
描述这个功能的使用场景和价值

## 解决的问题
说明这个功能解决了什么问题

## 设计方案
如果有具体的实现想法，请描述

## 替代方案
是否考虑过其他实现方式
```

## 🔧 代码贡献指南

### 代码风格

- **Python**: 遵循 PEP 8 规范
- **命名**: 使用清晰的变量和函数名
- **注释**: 为复杂逻辑添加注释
- **文档**: 更新相关文档

### 代码审查标准

- ✅ 代码能正常运行
- ✅ 有适当的错误处理
- ✅ 不引入新的安全问题
- ✅ 代码风格一致
- ✅ 有必要的测试
- ✅ 文档已更新

### 测试指南

在提交代码前，请进行以下测试：

```bash
# 基本功能测试
python main.py --mode run --hours 1

# 配置验证测试
python main.py --mode status

# 调试模式测试
python main.py --mode run --debug --hours 1
```

## 📖 文档贡献

我们欢迎以下类型的文档贡献：

- 📚 改进 README 和指南
- 🏷️ 添加代码注释
- 📝 编写教程和示例
- 🌍 翻译文档到其他语言

### 文档风格指南

- 使用清晰简洁的语言
- 提供具体的代码示例
- 包含必要的截图和图表
- 保持文档与代码同步

## 🏷️ 发布管理

### 版本号规范

我们遵循 [Semantic Versioning](https://semver.org/)：

- `MAJOR.MINOR.PATCH`
- `MAJOR`: 不兼容的 API 更改
- `MINOR`: 向后兼容的新功能
- `PATCH`: 向后兼容的 Bug 修复

### 发布流程

1. 更新版本号
2. 更新 CHANGELOG.md
3. 创建 Release Tag
4. 发布 Release Notes

## 🤝 社区准则

### 行为准则

我们致力于为每个人提供友好、安全和欢迎的环境。请：

- 🤗 尊重不同观点和经验
- 💬 使用包容和友好的语言
- 🎯 专注于对社区最有利的事情
- 🤝 对其他社区成员表示同理心

### 沟通渠道

- **GitHub Issues**: Bug 报告和功能建议
- **GitHub Discussions**: 一般讨论和问答
- **Pull Requests**: 代码审查和讨论

## 🙏 致谢

感谢所有为项目做出贡献的开发者！你的贡献会让这个项目变得更好。

### 贡献者

- [贡献者列表](https://github.com/yourusername/ai-news-agent/graphs/contributors)

### 特别感谢

- 所有提交 Bug 报告的用户
- 提出功能建议的社区成员
- 帮助改进文档的贡献者

## 📞 联系方式

如果你有任何问题或建议，可以通过以下方式联系：

- 📧 Email: [your-email@example.com]
- 💬 GitHub Issues: [创建新 Issue](https://github.com/yourusername/ai-news-agent/issues/new)
- 🐦 Twitter: [@your-twitter](https://twitter.com/your-twitter)

---

再次感谢你的贡献！🎉