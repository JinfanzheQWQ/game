# 角色美术失败后的 GitHub skill 筛选

2026-12-07。用户明确指出当前人物建模太丑，要求查找 GitHub 上适合的 skill。本轮是资料核读和方案筛选，没有安装或执行第三方新脚本，也没有继续付费生图。

## 结论

优先采用 `ifBars/blender-agent-studio` 中的 `blender-character-workflow` 与 `blender-iterative-refinement`：它们具体处理脸/发/手脚和服装贴合，要求固定视角、分项失败记录、修复后重开证据。`character-construction.md` 强调连续手掌/手指、肩和骨盆，不把交叉的封口管当完成的人体。数字或导出成功不能覆盖形象差距。

补充参考 `grapeot/gpt_3d_skill` 的 `skills/character_modeling.md`：明确拒绝用变形球体加平面五官做可信人脸，采用授权基础头网格、按设计图校准五官、必要时纹理重绘，再检查独立角度。该路径本身是静态未绑骨角色；示例导出仍约70万三角面，不能直接当本项目移动端预算。它有并行生图建议，与本项目单并发冲突，必须以用户规则覆盖；任何付费重绘仍用指定海外Seedream5.5、1K、逐资源验收。

`codepawl/creator-generalist` 的 `model-characters` 作为备选：按低模/风格化雕刻/基础网格/写实生成源/手绘风格分别选方法，风格化光滑角色先雕刻再做适合变形的拓扑。依赖同仓库的 `sculpt-models`、`use-3d-software`、`rig-characters` 等资源，不能只复制一份SKILL.md就称为完整安装。

`donk569/blender-ai-character-skill` 暂不优先：主要组织可插拔的图生3D后端、骨架、蒙皮和步态；它不自带生成模型，默认WorkBuddy通道依赖额外凭据，换其他后端也需接入和计费。直接断开metallic/roughness贴图的兜底策略可能损失已认可材质，需按本项目材质合同改用逐图检查。不能把安装流水线当作保证出模审美。

`arjun988/blender-skills` 查看了README，覆盖面广并依赖Blender MCP；本项目已经有多数雕刻/材质/导出技能，仅为了数量再装全套不针对当前问题。

## 已有技能对照

`blender-image-to-3d` 已从 `majidmanzarpour/blender-game-skills` 安装；`blender-sculpting`、`blender-texturing`、`blender-texture-baking`、`blender-lighting-lookdev` 已从 `EL4CTEO/blender-skills` 安装。当前失败不能全部归因于缺少skill：人体与参考吻合度没通过，就继续加针脚/材质，后来替换基础头仍未解决脸型、发束、颈部连接和整体风格。

下一次建模的优先顺序：从有许可、适合角色比例的完整人体基础网格开始；先只做头肩与手部样板，按东亚修订参考调整具体形象；在固定正/侧/三分之四视角下通过无贴图形体检查，再扩展衣物、毛发、材质、拓扑和动作。已有授权无需逐阶段重复问许可；审美未通过时保留失败状态和差距，不进入成品接入。

## 来源与核读范围

- https://github.com/ifBars/blender-agent-studio ：已读character-workflow、art-direction-intake、iterative-refinement、character-form-review和character-construction。
- https://github.com/grapeot/gpt_3d_skill/blob/master/skills/character_modeling.md ：已读完整角色建模流程与已观察到的失败案例。
- https://github.com/codepawl/creator-generalist/blob/main/plugins/3d-generalist/skills/model-characters/SKILL.md ：已读完整主skill。
- https://github.com/donk569/blender-ai-character-skill ：已读主skill，核对外部图生3D依赖。
- https://github.com/arjun988/blender-skills ：已读README；未验证其角色生成结果。

原文快照在本目录。以上是适配性评估，未实际运行这些新技能完成角色；不宣称它们已在本工程、Unity或TapTap验证，也不把仓库自述当作审美保证。
