# Unity 大沙盘首个运行切片

日期：2026-12-07。目标项目：tribe-observer；不是 sailing-mall。

## 已执行

- 用户授权 Rosetta 2 安装；Apple 安装完成。官方地区 Unity 2022.3.62f1c1 ARM64 直接启动成功，Personal 授权可用。CLI 因发布者签名匹配限制未注册，未跳过安全校验。
- UPM 安装 URP 14.0.12、Input System 1.19.0，保留 TMP 3.0.6/uGUI，启用内置 Animation/ImageConversion/ScreenCapture。运行时目前使用 legacy input；新 Input System 分支尚未单独运行验收。
- 正式源码由 Staging 迁入 Unity Assets；Domain/Application/Infrastructure/Presentation 独立程序集。
- 意外将唯一源码移入 Unity Temp，随后被清理。已从本次会话原始写入记录恢复；15 个 C# 文件均与上次 AdapterCompile PDB 的 SHA256 匹配。工程外备份 `.recovery/runtime-restored-20261207.zip`；规则已禁止将唯一源码放入可清理目录。
- 实际 Unity 导入编译通过；`SandboxSceneBuilder.Build` 通过编辑器 API 建立真实地形、灯光、模型、相机、HUD 和持久场景，未手写场景 YAML。

## 实际运行检查

`Assets/Editor/Validation/SandboxPlayCheck.cs` 使用 Editor Play Mode，等待真实 Update 推进固定步长模拟，按钮通过真实 persistent onClick 调用。捕获运行场景到 RenderTexture，临时将 Canvas 改为 Camera 渲染以包含 UI，拍摄后还原。不是浏览器或概念图。

最终记录：`Runtime/checks.txt`，22 项检查通过。开局 36 位居民、4270 棵树，无群落；实际模拟到 120.2 秒形成 5 个群落，29 棵树已经砍倒，5 处木材收集完。具体数字见 `Runtime/simulation.txt`。

覆盖初始无建筑/群落、独立树木、小地图中心定位、缩放、旋转中心、暂停仍可旋转、选择真实居民、3倍速、真实砍伐、群落产生、空树格/木材/劳动进度存档一致、7 个按钮触控区域至少48逻辑像素。

未验证：真实鼠标拖动的端到端输入、手机双指与取消、视口四角边界、跟随角色的实际表现、WebGL、TapTap 真机。仅镜头焦点有地图范围限制，视口仍可能看见边缘。没有将开发机帧率当移动端性能。

## 真实运行发现与修复

- 缺内置 Animation 模块：启用后 Unity 编译通过。
- 自定义小地图 Graphic 缺 CanvasRenderer：显式 RequireComponent，最终日志没有该错误。
- JsonUtility 无法保留 Tree 的 null 状态：在 Infrastructure 保存显式存在数组，恢复空格后再做领域校验。新写入 v3 key，旧 key 保留，无旧档迁移。最终真实 Unity 存档测试通过。
- 批处理手动 Camera.Render 不会保留前次提交的实例绘制：捕获前调用同一资源绘制入口，最终截图包含真实树、树桩、地面木材与观察圆环。

## UI 观察

采用项目既定 uGUI/TMP，中文 Noto Sans CJK。查阅项目包内 UICanvas、CanvasScaler、MultiResolution、UIBasicLayout、EventSystem、InputModules、GraphicRaycaster 文档，以及 create-ui 的 uGUI / visual-design 指引。ui-ux-pro-max 搜索结果偏网页，未套用 Hero/CTA，而取其对比度与清晰层级建议。

功能首次截图发现小地图人口层缺失。第一轮修正 CanvasRenderer，提高纸卡不透明度与文字对比，调整历史卡位置；新运行截图显示人口和视口框。第二轮减少草地黄调、树位置轻微偏移及尺寸变化、加宽历史文字区，复跑并查看 1280×720 与 960×540；没有重叠或截断，地图仍占主要区域。960×540 是渲染尺寸检查，不是手机真机。

## 资产检查

RunningHub overhead-wilderness-004 通过布局/配色参考用途；图偏写实，不是最终材质、背景或模型。后续 oak-resource-kit-001 返回605余额不足、无 taskId，没有重试/充值/继续提交，门禁保持阻塞。树木由已通过的荒野参考制作。

Blender 5.3：Oak 784 三角面，OakFar 168，Stump 140，Timber 84；各一个材质，共用64×64调色板。几何检查全部 pass；FBX 再导入尺寸与原始一致、scale=(1,1,1)。查看了多角度/线框和实际纹理渲染。修复过零面积UV、树桩共面、木材悬空和共面问题。

接受的警告：UV 有意堆叠在调色板色块中，不用于纹理烘焙；Oak 三个重复坐标来自分离枝干的连接端点，已确认无非流形边、重叠面闪烁或悬空，不跨岛焊接破坏闭合枝干。首版森林还需视觉精修。

## 仍未完成

正式 A/B/C 人物、骨骼与劳动动作、倒树动画、背负木材显示、住所/工地模型、食物和石头的可见对象、完整文明/战争。居民当前用观察圆环显示位置；住所统计来自模拟，但画面尚无模型。实例渲染不支持时没有后备路径，需在目标设备检查。

存档仍为 PlayerPrefs 全量 JSON，不能作为最终 TapTap 存储方案。地图使用中心对齐正方形 Terrain。复杂寻路预算、隔水群落判断、住所选址仍需后续修复。


## 本机开发构建

`Builds/TribeObserver-Preview.app`，Unity BuildReport 成功，246736655 字节。已实际打开并查看独立运行窗口，场景、树木、树桩、木材、居民圆环与中文 HUD 正常显示，世界持续推进，Player.log 未找到运行异常。

独立窗口通过 CUA 自动点击暂停/小地图未获得可靠响应，不能将直接 onClick 调用的通过结果称作端到端点击通过。拖动/按键期间镜头画面发生变化，但不能据此宣称所有鼠标操作验收。当前保留开发预览，不标记为完整可玩版本；需继续排查原生鼠标输入或自动化事件兼容性。没有发布、上传或 TapTap 安装包。

补充指针检查：`SandboxPointerCheck` 在 Play 中对 7 个按钮中心执行 Canvas Raycast，全部命中正确最上层按钮；实际 PointerDown→PointerUp→PointerClick 事件链能将模拟暂停，共 8 项检查通过，见 `Runtime/pointer-checks.txt`。这排除了按钮被覆盖和事件绑定失效，仍不替代操作系统鼠标输入确认。

用户随后亲手点击独立预览「暂停」，于 2026-12-07 明确反馈「能正常暂停」。独立构建的真实鼠标暂停记为人工通过；自动化点击不可靠单独记录，不再作为已确认的游戏故障。其他原生操作和手机手势仍按各自验证范围记录。
