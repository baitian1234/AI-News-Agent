# 🚀 GitHub 部署指南

这个指南将帮助你将 AI News Agent 项目成功部署到 GitHub 并开源。

## 📋 部署前检查清单

### ✅ 敏感信息清理
在推送代码前，请确保已完成以下操作：

1. **清理 API 密钥**
   ```bash
   # 检查配置文件中是否包含真实 API 密钥
   grep -r "sk-" config/
   grep -r "api_key" .env

   # 如果发现真实密钥，请替换为占位符
   # 例如: YOUR_MOONSHOT_API_KEY
   ```

2. **使用配置模板**
   - ✅ 已创建 `config/apis.yaml.template`
   - ✅ 已创建 `.env.template`
   - ✅ 真实配置文件已添加到 `.gitignore`

3. **检查其他敏感信息**
   - ✅ 检查是否有密码、令牌等
   - ✅ 确认日志文件不包含敏感信息
   - ✅ 验证调试文件无敏感数据

## 🌐 创建 GitHub 仓库

### 方法一：通过 GitHub Web 界面

1. **登录 GitHub**
   - 访问 [github.com](https://github.com)
   - 登录你的账户

2. **创建新仓库**
   - 点击右上角的 "+" 按钮
   - 选择 "New repository"

3. **填写仓库信息**
   ```
   Repository name: ai-news-agent
   Description: 🤖 一个基于 Python + AsyncIO + AI 的自动化新闻分析系统
   Visibility: Public (选择公开)
   Initialize: ❌ 不要勾选 "Add a README file"
   ```

4. **创建仓库**
   - 点击 "Create repository"

### 方法二：使用 GitHub CLI（如果已安装）

```bash
gh repo create ai-news-agent \
  --public \
  --description "🤖 一个基于 Python + AsyncIO + AI 的自动化新闻分析系统" \
  --clone=false
```

## 📤 推送代码到 GitHub

### 1. 初始化 Git 仓库（如果还没有）

```bash
cd "D:\AI News"
git init
```

### 2. 配置 Git 用户信息（如果尚未配置）

```bash
git config user.name "你的名字"
git config user.email "你的邮箱@example.com"
```

### 3. 添加远程仓库

```bash
# 将下面 URL 替换为你的实际仓库地址
git remote add origin https://github.com/yourusername/ai-news-agent.git
```

### 4. 创建初始提交

```bash
# 添加所有文件
git add .

# 检查状态
git status

# 提交
git commit -m "feat: initial release of AI News Agent v1.0.0

- 🎉 首次发布 AI News Agent
- ✨ 基于 AsyncIO 的异步架构
- 🧠 Moonshot AI 集成进行智能分析
- 📰 支持多数据源抓取
- 🔄 智能去重算法
- 📊 自动生成分析报告
- ⏰ 定时任务调度功能
- 🛡️ 完善的错误处理

🚀 Generated with Claude Code

Co-Authored-By: Claude <noreply@anthropic.com>"
```

### 5. 推送到 GitHub

```bash
# 推送到 main 分支
git push -u origin main

# 如果遇到错误，可能需要强制推送（谨慎使用）
# git push -f origin main
```

## 🔄 后续配置

### 1. 设置仓库主题

在 GitHub 仓库页面：
1. 点击 "Settings" 标签
2. 滚动到 "Features" 部分
3. 可以启用以下功能：
   - ✅ Issues：用于 Bug 报告和功能建议
   - ✅ Projects：项目管理看板
   - ✅ Wikis：文档编写
   - ✅ Discussions：社区讨论

### 2. 配置分支保护

1. 进入 "Settings" → "Branches"
2. 点击 "Add branch protection rule"
3. 设置：
   ```
   Branch name pattern: main
   Require pull request reviews before merging: ✅
   Require approvals: 1
   Dismiss stale PR approvals when new commits are pushed: ✅
   Require status checks to pass before merging: ✅
   ```

### 3. 设置标签

创建以下标签来管理 Issues 和 PR：

- `bug` - Bug 报告
- `enhancement` - 功能增强
- `documentation` - 文档相关
- `good first issue` - 适合新手的问题
- `help wanted` - 需要帮助
- `priority: high` - 高优先级
- `priority: medium` - 中优先级
- `priority: low` - 低优先级

## 📊 监控和分析

### 1. 设置 GitHub Insights

- 查看 [GitHub Insights](https://github.com/yourusername/ai-news-agent/pulse) 了解项目活跃度
- 监控克隆和访客数量
- 分析贡献者活动

### 2. 集成外部工具（可选）

- **GitHub Actions**: 自动化测试和部署
- **Codecov**: 代码覆盖率分析
- **Dependabot**: 自动依赖更新
- **Snyk**: 安全漏洞扫描

## 🎯 推广项目

### 1. 优化 README

确保 README.md 包含：
- ✅ 清晰的项目描述
- ✅ 安装和使用指南
- ✅ 功能特性列表
- ✅ 技术栈说明
- ✅ 贡献指南链接

### 2. 社区推广

- 在相关技术社区分享（如 Reddit、HackerNews、V2EX）
- 在技术博客或公众号介绍项目
- 参与开源活动展示项目

### 3. 建立社区

- 及时回复 Issues 和 PR
- 感谢贡献者
- 定期更新项目状态
- 建立 Discord 或微信群（可选）

## 🔧 维护指南

### 1. 定期维护任务

- **每周**: 检查新的 Issues 和 PR
- **每月**: 更新依赖版本，检查安全漏洞
- **每季度**: 发布新版本，更新文档

### 2. 版本发布流程

```bash
# 创建发布标签
git tag -a v1.0.1 -m "Release v1.0.1: Bug fixes and improvements"

# 推送标签
git push origin v1.0.1

# 在 GitHub 上创建 Release
# 1. 进入 Releases 页面
# 2. 点击 "Create a new release"
# 3. 选择标签，填写发布说明
```

### 3. 处理贡献

1. **代码审查**
   - 检查代码质量和风格
   - 确保测试通过
   - 验证功能正确性

2. **合并 PR**
   - 使用 squash merge 保持历史清洁
   - 更新 CHANGELOG.md
   - 感谢贡献者

## 🚨 故障排除

### 常见问题

1. **推送失败 - 认证错误**
   ```bash
   # 解决方案：使用 Personal Access Token
   # Settings -> Developer settings -> Personal access tokens
   ```

2. **大文件推送失败**
   ```bash
   # 检查是否有大文件
   git count-objects -vH

   # 如果有，考虑使用 Git LFS
   git lfs track "*.large"
   ```

3. **敏感信息意外提交**
   ```bash
   # 移除敏感信息的提交历史
   git filter-branch --force --index-filter \
   'git rm --cached --ignore-unmatch config/apis.yaml' \
   --prune-empty --tag-name-filter cat -- --all
   ```

## 📞 获取帮助

如果遇到问题：

1. **GitHub 文档**: [docs.github.com](https://docs.github.com)
2. **Git 文档**: [git-scm.com/doc](https://git-scm.com/doc)
3. **社区支持**: 在 GitHub Discussions 中提问

---

🎉 恭喜！你的 AI News Agent 项目现在已经成功开源了！

记得在推送前最后一次检查敏感信息是否已完全清理。