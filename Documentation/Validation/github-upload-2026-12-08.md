# GitHub 源码上传检查点 · 2026-12-08

用户指定远端：`https://github.com/JinfanzheQWQ/game.git`。上传范围为当前文明观察沙盘项目 `tribe-observer/` 的内容，作为仓库根目录；同工作区其他项目不包含在内。

## 本轮实际验证

- 本机重新运行 `Tools/dotnet/dotnet run --project Tools/LogicTests/LogicTests.csproj --no-restore`：73 项通过。
- 本机重新运行 `python3 -m unittest discover -s Tools/ArtTests -v`：3 项通过；检查 1K 请求规格与结果不明确时的处理。
- r29 Blender 重建成功，实际打开固定三分之四和侧面图；审美仍失败，保留诊断稿，详见人物 work_state.md。主体50µm检查失败，全装1µm检查通过且有警告，不能称为正式资源完成。
- 本次未重新运行 Unity 编译、Play、WebGL 或 TapTap 真机。既有 Unity 证据保留，README 标明验证范围。
- Git 排除构建包、缓存、下载工具/第三方仓库镜像、私密生成任务、恢复备份、凭据文件及执行日志。资源来源、第三方许可、正式源码和 `.meta` 纳入版本管理。
- 初次导入的 Unity 序列化文件与上游资料存在历史尾随空格；MakeHuman 许可 Markdown 的标题分隔符被 Git 识别为疑似冲突标记。保留其原文，不把这些格式提示当作代码冲突或修改第三方许可。

上传完成状态以远端实际分支及提交检查为准；这份检查点本身不证明已上传。
