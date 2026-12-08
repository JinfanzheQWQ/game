# 交互资源验证记录

2026-12-07，本机 macOS ARM64。

## 纯逻辑

命令：`DOTNET_CLI_TELEMETRY_OPTOUT=1 Tools/dotnet/dotnet run --project Tools/LogicTests/LogicTests.csproj -c Release`

结果：57 项通过，其中新增 14 项砍树与搬运检查：到达目标后劳动；未砍倒不给木材；半砍状态存档；砍倒后留下地面木材；背负容量；多人领取最后一份无重复；离屏耗尽不复活；树桩保存；错误存档；返回聚落才入库。既有无初始聚落、采集建造、选举、粮仓和镜头逻辑仍通过。

本次样本：120×120 网格 / 240 居民 / 100 次预热 / 500 步模拟共 4.80ms、16248 managed bytes；预热后 1000 次寻路 0 managed bytes。仅 .NET 逻辑基准，不代表 Unity、浏览器或手机帧率。

## 外部 Unity API 编译

命令：`Tools/dotnet/dotnet build Tools/AdapterCompile/AdapterCompile.csproj -c Release -p:UnityContents=/Applications/Unity/Hub/Editor/2022.3.62f1c1/Unity.app/Contents --nologo`

结果：0 warnings / 0 errors。直接引用本机 2022.3 编辑器内的 UnityEngine 与 uGUI 程序集，编译 Infrastructure 和 Presentation 的 C#；启用 legacy input 分支。没有在 Unity 内解析 asmdef、导入资产、加载场景或运行 Play，不验证新 Input System 分支与移动手势。

## 未完成

未创建和运行实际 Unity 场景；尚无正式树、树桩、木材模型与人物砍伐/倒树动画。资源渲染和摄像机输入未经过运行验证。WebGL/TapTap 真机未测试。参考游戏仅实际看过官方图集，不曾运行试玩。
