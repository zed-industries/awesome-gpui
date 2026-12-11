# 添加你的 GPUI 项目

**语言：** [English](CONTRIBUTING.md) | 简体中文

在 `projects/` 下添加一个 JSON 文件，参考现有文件。使用小写字母、数字和连字符按项目命名（例如 `projects/my-app.json`）。要更新已有条目，请编辑它对应的文件。

至少提供一个规范的 HTTPS 链接：`repo_url` 指向源代码仓库（或仓库中的项目目录），`website_url` 指向主页或资源页面。README 会优先把项目名称链接到 `repo_url`，没有时回退到 `website_url`。GitHub 星标和活跃度来自 `repo_url`。

使用 `icon` 表示方形项目图标，使用 `screenshot` 表示项目使用中的图片（用于网页目录预览）。两个字段都是可选的，需填写稳定的 HTTPS 图片 URL。

使用 [uv](https://docs.astral.sh/uv/) 校验并预览你的更改：

```sh
uv run scripts/project_catalog.py
uv run scripts/generate_readme.py
```

查看生成的 `README.md`，然后运行 `git restore README.md`，并只提交你的项目文件更改来发起拉取请求。生成器会自动为你排序条目。

如果你未关闭的 PR 仍在修改旧的 `projects.json`，你无需自行解决冲突。维护者会在审核时把条目移动到独立的文件中。