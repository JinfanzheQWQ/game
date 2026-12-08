# 文明观察沙盘 · 开发版

一个从荒野起步、居民自主采集搬运与建造聚落的 Unity 沙盘原型。玩家通过俯视镜头平移、旋转、缩放，观察人物、群落和文明的发展。

## 打开项目

使用 Unity **2022.3.62f1c1** 打开 `UnityProject/`，加载 `Assets/TribeObserver/Scenes/Wilderness.unity` 后进入 Play。包声明位于 `UnityProject/Packages/manifest.json`；首次打开需恢复依赖和重建 Library。

电脑操作：拖动平移；右键拖动或 Q/E 旋转；滚轮缩放。暂停世界时仍可移动镜头。手机触摸方案已经编写，尚未完成真机验证。

## 当前实现

- 600×600 连续地形，36 位居民，开局无建筑。
- 4270 棵持久树木；砍伐、地面木材拾取、搬运和入库连接模拟与画面。
- 工地现场送材、劳动建造、四阶段草棚和两档 LOD。
- 简化的群落形成、首领推举与共同储粮规则。
- 中文观察面板、暂停与变速、人物跟随、历史事件、保存与读取。

现有记录为 73 项逻辑检查、97 项 Unity Play 检查，以及草棚导入和存档迁移检查；详见 `Documentation/tooling-status.json` 与 `Documentation/Validation/shelter-integration-2026-12-07.md`。这些是已有运行证据，不代表每次克隆后已重新测试。

## 美术与交付状态

`ArtSource/` 保存概念、Blender 可编辑源、修订历史和检查图。当前人物头肩研究仍在精修，尚未获得最终审美认可；游戏中圆环仍是居民观察标记，正式人物、动作和 ABC 外观尚未接入。人物高模不能直接用于移动端。

目标是 **TapTap 小游戏**，目前已验证的可运行交付仅为本机 macOS 开发预览。WebGL 和 TapTap 真机尚未验证；完整外交、战争、制度演化和更多资源互动仍待实现。

## 目录与依赖

- `UnityProject/`：工程、分层 C# 源码、场景及引擎资产。
- `ArtSource/`：美术源文件、参考与检查证据；第三方来源许可随资产保留。
- `Tools/`：逻辑检查、资源处理与本地工具脚本。
- `Documentation/`：设计、验证和工具状态。
- `AGENTS.md`：用户要求、性能约束与开发规则。

下载的工具、SDK 和技能镜像不纳入 Git；来源和版本记录在 `Documentation/tooling-status.json` 及 `Documentation/Research/`。构建产物、Unity 缓存、执行日志、恢复备份和私密生成任务记录同样排除。

RunningHub 使用本机私密配置，仓库不含密钥。项目规则要求海外 Seedream 5.5、1K、单资源顺序生成与检查；正常打开 Unity 工程不需要生成服务凭据。
