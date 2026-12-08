# 人物建模 skills 已安装并使用

2026-12-07，用户授权：ok按你说的做把这几个skill下载下来用吧。

安装路径：`/Users/jinfanzhej/.codex/skills/`。9 个入口均通过官方 skill-creator 的 quick_validate；该检查只验证技能文件结构，不验证美术水平。代码与参考配套文件已一并下载；本轮已显式读取并应用，后续轮次可自动发现。

| 来源 | 安装入口 | 当前用途 |
| --- | --- | --- |
| ifBars/blender-agent-studio | blender-character-workflow、blender-iterative-refinement | 连续人体网格、分项审查、固定相机和保留失败版本 |
| grapeot/gpt_3d_skill | grapeot-character-modeling（本地 Codex 入口适配） | 授权基础头、参考校准与对照模板；保留原仓库 skills/templates |
| codepawl/creator-generalist | model-characters | 按本项目选风格化/基础网格路线 |
| 同上 | sculpt-models、use-3d-software、3d-generalist、rig-characters、animate-characters | 配套参考、检查和后续绑骨/动作；这次未声称已完成动画 |

版本和 SHA256 详见 installed-manifest.json；结构验证结果见 skill-validation.json。grapeot 来源 d35e84ab193258e802c690c42dc39d90324a1e52，增加的 SKILL.md 是本地适配，并非声称上游自带标准入口。codepawl 的 ~/.claude/skills 路径通过 local.md 映射到本机实际安装目录。ifBars 未安装的 animation-workflow/asset-validation 属于可选后续路线；本轮用已安装的 blender-asset-qa 执行实际检查，没有调用不存在的工具。

不启用上游文档示例的并行代理、并行付费生图、额外付费账号或默认高面数游戏导出。本项目继续海外 Seedream 5.5、1K、单资源顺序检查；本次复用参考图，新增生图费用为 0。

已使用结果位于 `ArtSource/CH_EastAsianHeadStudy/`，独立于被用户否定的完整人物。连续脸/颈/肩来自已保存许可的 MakeHuman CC0 资源；没有把基础网格自称原创。最终视觉结论和未通过项见 `Documentation/Validation/east-asian-head-study-2026-12-07.md`。
