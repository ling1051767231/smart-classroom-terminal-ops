# GitHub Release Checklist

发布前检查清单：

- [ ] 不包含真实单位名称、校区名称、楼栋名称
- [ ] 不包含真实内网 IP、公网 IP、域名、账号、密码、Token
- [ ] 不包含 MeshAgent 安装包
- [ ] 不包含商业软件安装包
- [ ] 不包含真实日志、真实终端名、真实拓扑图
- [ ] `README.md` 已说明这是脱敏后的实现模板
- [ ] `.gitignore` 已排除 `.exe`、`.msi`、日志、私有配置

建议仓库名：

```text
smart-classroom-terminal-ops
```

建议仓库描述：

```text
A sanitized smart classroom terminal operations toolkit built around MeshCentral, Python, C#, and web-based command generation.
```

建议标签：

```text
meshcentral
it-automation
smart-classroom
windows-inventory
software-deployment
ops-tooling
python
csharp
```

首次提交命令：

```bash
git init
git add .
git commit -m "Initial sanitized smart classroom ops toolkit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/smart-classroom-terminal-ops.git
git push -u origin main
```

如果使用 GitHub Desktop：

1. File -> Add local repository
2. 选择本项目目录
3. 点击 Publish repository
4. 仓库名填写 `smart-classroom-terminal-ops`
5. 确认不要勾选任何包含真实文件的外部目录

