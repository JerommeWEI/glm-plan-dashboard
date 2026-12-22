# GLM Plan Dashboard v1.64

GLM + Codex + DeepSeek 悬浮小组件 + OpenGo 订阅用量 + 番茄工作闹钟，深色状态轨贴靠屏幕左/右缘：44px 宽的胶囊中依次显示 GLM、默认 Codex、DeepSeek 账户余额、DeepSeek API 余额、OpenGo 订阅和番茄钟六个图标（v1.53；v1.54 统一四个 LLM 槽外圈几何；v1.55 线宽加倍到 3.6px；v1.58 在 API 鲸鱼之后新增 OpenGo 订阅槽（三档最紧口径）；v1.59 状态轨改瓦片缓存渲染并删除已停用的 MiMo 代码；v1.60 精简代码；**v1.61 独立运行：DeepSeek / OpenGo 凭据改读项目本地 config.json（环境变量兜底），移除 DSH 凭据库与会话日志依赖，DeepSeek / OpenGo 不再有调用呼吸忙闲信号**；**v1.62 OpenGo 订阅槽改为与 GLM 同口径：主环与悬停卡大数字 = rolling 5h 剩余，周额度与重置倒计时同源同格式，monthly 仅解析入 state 不显示**；v1.55–v1.57 的 DSH 调用呼吸、v1.58 的 DSH opengo busy 均随依赖在 v1.61 移除，历史条目保留在更新日志）；**v1.63 进程独立：启动时检测 kill-on-close Job Object，自动以 CREATE_BREAKAWAY_FROM_JOB 脱离宿主重生（失败回退 WMI），DSH 重启不再连坐杀仪表盘**；**v1.64 停用摄像头离座锁屏：移除进程内嵌的 `presence_lock` 启动块，不再打开摄像头做人脸检测，也不会因离座关屏/锁屏，其余额度、余额、番茄功能不变**。额外的 `codex:bili` 账号与已到期的 MiMo 当前停用，不显示槽位，也不参与周期刷新和会话提醒。悬停图标可查看对应详情，空闲时状态轨自动缩成停靠侧 6px 进度细边。

## 预览

![历史版本的深色胶囊状态轨与单项详情卡片](docs/sidebar-preview.png)

![v1.51 状态轨四槽与 DeepSeek 余额档位（实机渲染）](docs/v151-preview.png)
*v1.51 四槽：GLM 换黑白 Z 标；DeepSeek 槽画满环、按余额档位着色，环下显示整数元（>¥50 蓝 / ¥5–50 亮黄 / ≤¥5 亮红），鲸鱼图标恒为品牌蓝*

![v1.51 实机四槽与 DeepSeek 余额悬停卡](docs/v151-live-deepseek.png)
*实机截图：GLM 黑白 Z、Codex、DeepSeek 蓝环余额槽、番茄钟；悬停 DeepSeek 槽弹出「充值余额 + 余额 + 档位词」详情卡*

![v1.52 重启后默认落回主显示器右缘（实机）](docs/v152-primary-restart.png)
*实机截图：重启后状态轨落回主屏右缘（主屏 2560×1440，窗口位于 x=2513,y=620），四槽读数正常*

![v1.53 五槽状态轨与 DeepSeek API 余额悬停卡（实机）](docs/v153-live-deepseek-api.png)
*实机截图（v1.53）：第一只鲸鱼槽后新增第二只鲸鱼槽（U 底 + 敲键盘的鲸鱼宠物，最外围呼吸圈），环下显示 API 余额整数元；悬停卡给精确到分的余额、充值/赠送拆分与档位词*

![v1.53 鲸鱼槽呼吸环三档配色（渲染示意）](docs/v153-balance-states.png)
*最外围呼吸圈按 API 余额档位着色：>¥50 正常蓝环 / ¥5 < 余额 ≤ ¥50 亮黄环 / ≤¥5 亮红环（¥196.58 / ¥37.20 / ¥3.40 三档渲染示意）*

![v1.54 四 LLM 槽外圈几何统一（实机）](docs/v154-live-llm-rings.png)
*实机截图（v1.54）：四个 LLM 槽外圈同为半径 15px、线宽 1.8px；第 4 槽鲸鱼底盘 22→18px，圈内留白增至 4.2px*

![v1.54 外圈统一实渲染（空闲 / busy 峰值 / busy 谷值）](docs/v154-ring-width-preview.png)
*v1.54 渲染示意：GLM / Codex 的 busy 冷白呼吸环复用第 4 槽同一 `_draw_breath_ring`（2.4s、同相位，alpha 55→255）；番茄钟仍为 3.0px 线宽*

![v1.55 DeepSeek 两槽按调用呼吸 · LLM 线宽 ×2（渲染示意）](docs/v155-call-breathing-preview.png)
*v1.55 渲染示意：LLM 槽线宽 1.8→3.6px；DeepSeek 平台鲸鱼 / API 鲸鱼各自的 busy 冷白呼吸环（2.4s、同相位），分别对应 DSH 会话正在用 deepseek-account / deepseek-official 调用*

![v1.55 实机：DeepSeek 平台鲸鱼槽正在 busy 呼吸](docs/v155-live-deepseek-call.png)
*实机截图（v1.55）：本会话正用 deepseek-account 调用，平台鲸鱼槽叠冷白 busy 呼吸环；API 鲸鱼槽仍是蓝色余额呼吸环*

![v1.57 两条鲸鱼各自独立 busy：只亮被调用的那一条](docs/v157-independent-busy-preview.png)
*v1.57 渲染示意：空闲时平台鲸鱼静态蓝环、API 鲸鱼余额呼吸；平台忙只亮平台槽、API 忙只亮 API 槽。被调用时两槽动画同款：余额档位色呼吸环打底 + 冷白 busy 环（同相位 now）*

![v1.57 实机：本会话只走 deepseek-account，平台鲸鱼亮 busy 环，API 鲸鱼保持余额蓝呼吸](docs/v157-live-deepseek-only.png)
*实机截图（v1.57，重启后）：此时活动态仅 `deepseek=busy`、`deepseek_api=idle`；实测平台槽环带亮度随相位峰 154.6 / 谷 54.6（busy 冷白），API 槽谷 28.3 / 峰 93.8（空闲余额呼吸），确认两槽独立*

![v1.62 OpenGo 槽与 GLM 同口径（渲染示意）](docs/v162-opengo-glm-parity-preview.png)
*v1.62 渲染示意（全部走生产渲染函数）：左 = GLM / OpenGo 两槽 4× 与 OpenGo 档位阶梯（100/62/39/19/3/--），右 = 两槽同数值悬停卡 3×，底 = 3% 低额度对照卡。OpenGo 主环恒青绿，仅徽标点 <40% 橙 / <15% 红（同 GLM）；大数字 / 悬停卡结构与 GLM 完全一致*

![v1.62 实机：悬停 GLM 槽](docs/v162-live-glm.png)
*实机截图（v1.62，重启 pid 30128 后悬停 GLM 槽，真实读数）：环下 100%，悬停卡「GLM 用量 / 100% / 周额度 75% / 等待同步」*

![v1.62 实机：悬停 OpenGo 槽](docs/v162-live-opengo.png)
*实机截图（v1.62，同一进程悬停 OpenGo 槽，真实读数）：环下 100% = rolling 5h 剩余，悬停卡「OpenGo 订阅 / 100% / 周额度 62% / 重置 4h59m」——排版、字段、单位、重置文案与 GLM 同构；monthly 81% 仅保留在 `ui_state.json` 中不显示*

![v1.58 历史：OpenGo 订阅槽与三窗口详情卡（渲染示意，口径已被 v1.62 替换）](docs/v158-opengo-preview.png)
*v1.58 历史渲染（示意值 3% / 62% / 81%）：当时的石墨圆底 + OpenCode 方框字标 + 青绿订阅环；环与环下数字取三窗口最紧一个、<20% 转红、详情卡逐行列三窗口——v1.62 已改为 GLM 同口径，此图仅留档*

![v1.58 历史：OpenGo 槽（3%，红）与三窗口悬停卡](docs/v158-live-opengo.png)
*历史实机截图（v1.58，真实读数）：OpenGo 槽 3%（最紧 5h 窗口，环转红）与三行详情卡；该显示口径已被 v1.62 替换*

![v1.61 实机：去除 DSH 依赖后的六槽状态轨](docs/v161-live-independent.png)
*实机截图（v1.61，清空全部 `DSH_*` 环境变量后启动，pid 35732）：读数为真实值 GLM 100% · Codex 26% · DeepSeek 平台余额 ¥271 · DeepSeek API 余额 ¥176 · OpenGo 3% · 番茄钟 14%；DeepSeek / OpenGo 凭据来自项目 `config.json`，后三槽不再有调用 busy 呼吸环*

![v1.33 呼吸灯闲忙指示与柔光彗星额度环](docs/v133-breathing-preview.png)
*历史预览（v1.33 三槽时期）；busy=整环白色呼吸灯（左峰值/右谷值）· 琥珀柔光=等你输入 · 彗星渐隐额度环无端点*

## 功能

**外观与交互（v1.27）**
- **深色胶囊 + Acrylic 详情卡片**：主轨使用近黑色自绘底与等宽端帽裁切，保证任何壁纸上都有稳定的半圆外形；局部详情卡片继续使用 Acrylic 暗色材质
- **平滑边缘**：主轨以 4 倍超采样绘制后缩小，完整展开态由逐像素 alpha 形成圆弧，避免 Win32 硬区域裁切造成的锯齿；6px 收边态仍保留独立命中区域
- **数值缓动动效**：刷新后百分比数字与进度条 30fps 指数趋近新值（ease-out 观感），收敛即停，平时零开销
- **正弦调光闪烁**：阶段切换提示由开关式闪烁改为 6 秒 3 次正弦淡入淡出
- **左右贴边自动隐藏**：卡片左/右缘进入所在屏对应竖边 24px 内（两边都够到取更近者）松手，空闲 1.2 秒滑入该侧屏缘，露出 6px **竖向番茄进度条**（水位式：满格齐顶、随剩余时间自上而下回落，落空即到点；剩余 >50% 绿 / 20–50% 黄 / <20% 红）；鼠标触及该侧屏缘即滑出（启动后 5 秒宽限期不隐藏；拖离屏缘后不启用）。左/右停靠全对称：细边热区、region 裁剪、所在屏判定锚点、hover 面板展开方向（左停靠向右展开）随停靠侧镜像，跨屏拖动到哪块屏就贴哪块屏，停靠侧与位置记忆在 `ui_state.json`（旧文件无 `side` 字段按右停靠兼容）
- **启动默认落在主显示器**（v1.49，v1.52 收紧）：首启（无 `ui_state.json`）、记忆位置在副屏、或所在屏已拔掉/改布局时，卡片贴主屏右缘悬空 8px、竖直居中；只有仍落在主屏内的记忆位置才恢复（`ui_state.json` 的 `x`/`y`/`side`）。运行期仍可拖到任意屏并贴该屏边缘停靠，重启回到主屏。该启动需求同时写在 `main.py` 文件头与多屏定位段
- **hover 详情面板**：悬停单个图标 0.3 秒，在其靠屏内一侧展开 168×64 的局部详情卡片；切换图标只更新对应项，离开轨道和卡片 0.3 秒后收起

**状态轨（当前六槽）**
- 44px 宽的胶囊内依次显示 GLM 短期额度、默认 Codex 周预算、DeepSeek 账户余额、DeepSeek API 余额、OpenGo 订阅短期（rolling 5h）剩余和番茄阶段剩余（44×372）。`DISABLED_SOURCES = ("codex:bili",)` 同时关闭对应槽位、周期刷新与闲忙通知；保留本地账号目录（MiMo 代码已于 v1.59 删除）。
- GLM / Codex 的平台主色不随额度变化，低于 40% 时用橙色小点提示，低于 15% 时用红色小点提示；精确百分比、重置时间、Codex 周绝对值（$已用/$上限）与今日消耗保留在 hover 详情中（GLM 周额度一并显示）。**DeepSeek 槽例外**（v1.51）：不显示百分比，环画满、整圈按余额档位着色，环下写整数元——只有外环随预警变色，蓝盘白鲸鱼图标恒为品牌蓝。
- **DeepSeek API 余额槽（v1.53）**：第一只鲸鱼槽后的第二只鲸鱼，底盘为蓝紫渐变圆角方块 + 半透明大写 U 水印 + 敲键盘的鲸鱼宠物；价格是 DeepSeek API 余额（人民币）。最外围一圈呼吸灯按同一档位口径变色：>¥50 蓝 / ¥5<余额≤¥50 亮黄 / ≤¥5 亮红，周期 2.4s。
- **四个 LLM 槽外圈几何统一（v1.54，线宽 v1.55 ×2）**：GLM / Codex / DeepSeek 平台余额 / DeepSeek API 余额的外圈统一为半径 15px、线宽 1.8px（原 3.0px；v1.55 按用户「加粗一倍」改为 3.6px）；GLM / Codex 的 busy 冷白呼吸环改为直接复用第 4 槽的 `_draw_breath_ring`（2.4s、同相位、alpha 55→255、柔光 0.6→2.8×，原 2.2px / alpha 40→140）；第 4 槽鲸鱼底盘 22→18px、U 水印与宠物等比缩小，圈内留白 2.2→4.2px（线宽翻倍后 2.4px）。DeepSeek 两个鲸鱼槽不走本地会话闲忙信号（v1.55–v1.60 曾接 DSH 会话日志，v1.61 已移除）：平台鲸鱼空闲为静态档位环，API 鲸鱼按余额档位呼吸；番茄钟（非 LLM）保持半径 15px / 线宽 3.0px。
- **DeepSeek 两槽按调用呼吸（v1.55，历史机制，已于 v1.61 移除）**：曾用 `_dsh_session_paths()` 只读 `$DSH_HOME/sessions/**/session.v4.jsonl.zstd`，`_dsh_session_turn_state()` 解压后看最后一个 `turn/start` 是否已有 `turn/end`；未结束即按本轮 `request/header.config.provider` / `assistant/message.source.provider` 判：`deepseek-account` → 平台鲸鱼槽，`deepseek-official` 或 llm-pi-ai 的 `deepseek` 路由 → API 鲸鱼槽；busy 时叠冷白 `_draw_breath_ring`（2.4s、同相位 `now`）。只覆盖 DSH 发起的调用。v1.61 删除该扫描代码与 busy 信号。
- **DeepSeek 两鲸鱼独立调用态（v1.57，修正 v1.56 的联动；v1.61 起随 DSH 依赖一并移除）**：曾撤掉 `ds_call_busy` 联动，两槽各自按 `activity.get(key)` 判 busy——只有实际在跑的那个 provider 对应的鲸鱼槽亮冷白 busy 环，另一条保持空闲样式。现在 `activity` 里已没有 `deepseek` / `deepseek_api` / `opengo` 键，`_draw_activity_overlay` 收到 None 直接返回；余额环照旧。GLM / Codex 的 busy 动画自 v1.54 起同源一致（仍有效）。
- **OpenGo 订阅槽（v1.58 接入；v1.62 起与 GLM 同口径）**：紧跟在 DeepSeek API 鲸鱼槽之后、番茄钟之前。图标 = 石墨圆底 + OpenCode 方框字标（白色方框 + 上镂空 / 下灰内芯）+ 青绿订阅环 `#2BC7B4`，与蓝鲸鱼的 U 底鲸鱼、GLM 黑白 Z、Codex 洋红终端符清楚区分。**环的填充、环下百分比、悬停卡大数字都只取 rolling(5h) 窗口的剩余**（`_opengo_display(windows)` → `remaining / reset_ts / weekly`，与 GLM 主环 = 短期额度剩余同义）；环色恒为品牌青绿，不再因低额度整环转红，仅在 `<40%` 画橙点、`<15%` 画红点（与 GLM 共用 `_draw_quota_badge` 与阈值）。悬停详情卡 168×64 与 GLM 完全同构：标题 `OpenGo 订阅` + 大数字（= rolling 剩余，青绿）+ 右列 `周额度 62%` / `重置 4h59m`（倒计时或时钟制可切换，等待同步/无数据时的回退也与 GLM 共用 `_quota_detail_lines`）；tooltip 两行 `OpenGo 短期剩余: x%（… 后重置）` / `OpenGo 周额度剩余: y%`（与 GLM 共用 `_quota_tooltip_lines`）。`monthly` 仍解析并保存在 `ui_state.json` 的 `readings.opengo.{rolling,weekly,monthly}` 中，但不参与主环、大数字、tooltip 与告警（`_apply_opengo_usage` 只按 rolling 设目标与 `_check_alert('opengo', 'OpenGo 短期', rolling)`）。v1.58 曾按三档最紧显示、`<20%` 全环转红并画三行卡，并在 v1.58 由 DSH provider `opengo` 驱动 busy 冷白呼吸环（v1.61 起无 busy）；这些历史口径均已被 v1.62 的 GLM 对齐替换。
- GLM 图标（v1.51）改为黑白 Z 标：深色圆角方块 + 白色 Z 字标，取自 z.ai 官方 logo 的三块白色形状（顶横杠 / 斜主干 / 右下钩），在 12px 图标尺寸下与洋红终端符、蓝底鲸鱼、沙漏形成明确区分。
- Codex 中转不可用时显示灰色虚线占位环，真实额度耗尽仍是红色警示点；番茄非工作时段使用灰色沙漏环，不把它误报为额度耗尽。
- 主轨只在状态变化时重绘：番茄钟每秒一帧、额度刷新后的缓动才 30fps，保留原有离屏 Pillow + Win32 分层窗口路径，无额外运行时依赖。v1.59 起每槽渲染为 44×72 瓦片并按状态签名缓存（LRU 420）、底板按槽数缓存，整轨只做缓存合成；实测单帧 26.4ms → 0.08ms。
- GLM 走平台用量接口、默认 Codex 走中转站 `/v1/usage`、DeepSeek 账户余额走平台账户接口、DeepSeek API 余额走 `api.deepseek.com/user/balance`（v1.53）、OpenGo 订阅走 `opencode.ai/zen/go/v1/usage`（v1.58）；各源独立线程拉取与落地，任一源超时不拖慢其余源的 UI 更新。活跃时每 5 分钟刷新，空闲时每 10 分钟刷新。

**Codex 用量源（v1.28）**
- 数据来自 Codex CLI 所配中转站（`~/.codex/config.toml` 顶层 `model_provider` 指向供应商的 `base_url`，白名单 `uapi.ccwu.cc`；key 为 `~/.codex/auth.json` 的 `OPENAI_API_KEY`，Bearer 鉴权），请求 `GET {base}/v1/usage`
- 额度为 USD 计价订阅，无 5h 窗口：环语义取**周预算剩余比例**（如 (300-17.4)/300），hover 详情给「周 $17.4/$300 · 6天9h 后预计重置 · 今日 $17.4」；`daily_limit_usd=0` 且 `mode=unrestricted` 表示无日限额，今日已用只以文字呈现、绝不折算成比例
- 周重置时刻由 `weekly_window_start + 7 天` 推算（服务端无显式 reset 字段），窗口起点在未来或已越过推算点时显示「等待窗口」而非编造倒计时；安全策略沿用 GLM 源（https + 域名白名单 + DNS 后私网阻断 + 禁重定向 + 响应体 64KB 上限）

**DeepSeek 余额源（v1.51）**
- 数据来自 DeepSeek 开放平台账户接口 `GET https://platform.deepseek.com/api/v0/users/get_user_summary`（`x-dsh-auth-token` 头 + 常规浏览器 UA；缺 UA 会被回 429），返回 `normal_wallets`（充值余额）与 `bonus_wallets`（赠送余额），两者 CNY 钱包之和即可用余额。
- **凭据来自项目本地 `config.json`（v1.61 独立运行）**：读 `deepseek.account_token`（平台账户 token），环境变量 `DEEPSEEK_ACCOUNT_TOKEN` 兜底；每次抓取现读，token 不打印、不进异常日志。`config.json` 已被 `.gitignore` 忽略，不随仓库外流。v1.51–v1.60 曾复用 DSH 登录态（`$DSH_HOME/.credentials.yaml`），v1.61 已移除该依赖；token 过期后需从 DeepSeek 平台重新获取并更新 `config.json`，最迟一个刷新周期生效。
- 档位阈值：`> ¥50` 正常（DeepSeek 品牌蓝环 `#4D6BFE`）/ `¥5 < 余额 ≤ ¥50` 亮黄环 / `≤ ¥5` 亮红环。**判定与显示共用同一个整数元**（四舍五入、≥0.5 进位），不会出现「显示 ¥50 却是红环」。
- 轨道只显示 `¥306` 这样的整数元，不显示百分比；悬停详情给精确到分的总额 + 充值/赠送拆分 + 档位词（状态词着色，大数值保持品牌蓝）。跌破黄色/红色阈值各弹一次 Windows 通知，充回余额后自动复位，下次再跌破再提醒。
- 未配置 token（找不到凭据）时是「未接入」而非故障：槽位保持挂载，显示 `--`、tooltip 写明原因，不计入无响应；接口/网络失败才计入 `DEAD_AFTER=12` 轮无响应，之后整槽摘牌，周期探测成功一次即挂回。
- 点击 DeepSeek 槽单刷余额，与其它源同一退避/告警/读数持久化机制（`ui_state.json` 的 `readings.deepseek`）。

**DeepSeek API 余额源（v1.53）**
- 第二只鲸鱼槽的数据来自 `GET https://api.deepseek.com/user/balance`（`Authorization: Bearer <DEEPSEEK_API_KEY>`），取 `balance_infos` 中 `currency == "CNY"` 的那一项：`total_balance`（总余额）、`topped_up_balance`（充值余额）、`granted_balance`（赠送余额）。只读项目 `config.json` 的 `deepseek.api_key`（v1.61 起，环境变量 `DEEPSEEK_API_KEY` 兜底），每次抓取现读，Key 不打印、不进异常日志；缺失时槽位保持挂载显示 `--`。
- 图标 = U 底圆角渐变方块 + 敲键盘的鲸鱼宠物（`assets/deepseek-api-whale.svg/.png`）；**价格为人民币的 API 余额**。最外围加一圈呼吸灯（周期 2.4s，与活动呼吸同频），颜色按同一档位口径：`> ¥50` 正常蓝环 / `¥5 < 余额 ≤ ¥50` 亮黄环 / `≤ ¥5` 亮红环；环下显示整数元，精确金额放 hover 卡（总额 + 充值/赠送拆分 + 档位词）。
- 环色判定、档位词与轨道显示共用四舍五入的整数元；跌破黄/红阈值各弹一次 Windows 通知，充回自动复位。它和第一只鲸鱼槽（v1.51 DeepSeek 账户余额，凭据读 `deepseek.account_token`）是**两个独立余额源**，各走各的凭据与刷新；点击 API 槽单独刷新，读数存 `ui_state.json` 的 `readings.deepseek_api`。


**OpenGo 订阅源（v1.58 接入；v1.62 口径对齐 GLM）**
- **计费逻辑（2026-12 官方文档与实测）**：OpenCode Zen Go 是**共享配额的三层滚动限流**，不是三个独立余额——`rolling` 5 小时窗口（从当轮第一次用量开始计时、5 小时后重置；可用额度 = 月额度的 20%）、`weekly` 周窗口（月额度的 50%，每周一 00:00 UTC 重置）、`monthly` 月额度（100%，按订阅周期重置，以接口返回的 `resetsAt` 为准）。三档共用同一份额度：哪一档先到限，哪一档就先卡住；月额度最大，通常 5h 窗口最紧。其「5h 滚动 + 周」结构与 ZCode GLM Coding Plan 相同，因此显示口径以 GLM 为准。
- **数据来源**：`GET https://opencode.ai/zen/go/v1/usage`，`Authorization: Bearer <OPENGO_API_KEY>`，只读项目 `config.json` 的 `opengo.api_key`（v1.61 起，环境变量 `OPENGO_API_KEY` 兜底；每次抓取现读，不打印、不进异常日志；缺失时槽位保持挂载显示 `--`，悬停卡 `-- / 周额度 -- / 等待同步`，tooltip 写明未找到 API Key）。响应形如 `{"usage":{"rolling":{"status":"ok","percent":69,"resetsAt":"2026-12-17T06:42:10.000Z"},"weekly":{...},"monthly":{...}}}`：**`percent` 是「已用」百分比（0–100 整数）**，`remaining = 100 − percent`；`resetsAt` 是各窗口自己的 ISO-8601 UTC 重置时刻；`status: "rate-limited"` 表示该窗口已到限。解析时逐窗口校验 `percent` 必须是 0–100 有限数字、`resetsAt` 必须带时区；坏值跳过该窗口，三个都坏才算一次失败（与其它源同走 `DEAD_AFTER=12` 摘牌与点击单刷）。
- **显示口径（v1.62，以 GLM 为准）**：`_opengo_display(windows)` 把响应整理为 `{remaining: rolling.remaining, reset_ts: rolling.reset_ts, weekly: weekly.remaining}`。主轨环填充、环下数字、悬停卡大数字 = **rolling(5h) 短期额度剩余**；悬停卡与 GLM 同一布局：第 1 行 `周额度 62%`（weekly 剩余），第 2 行 `重置 4h59m`（rolling 重置于现在起的倒计时；时钟制为 `重置 HH:MM`；无重置时刻显示 `等待同步`），文字由两槽共用的 `_quota_detail_lines()` 生成。tooltip 同样两槽共用 `_quota_tooltip_lines()`：`OpenGo 短期剩余: 100%（1h02m 后重置）`、`OpenGo 周额度剩余: 62%`。主环恒为青绿品牌色，低额度只在徽标点提示（`<40%` 橙 / `<15%` 红，共用 `_draw_quota_badge`），不再整环转红。**monthly 仍解析并落盘 `readings.opengo.{rolling,weekly,monthly}.{remaining,reset_ts}`，但不再参与主环、大数字、tooltip 与告警**——`_apply_opengo_usage` 只把 rolling 送入 `_set_targets(opengo=…)` 与 `_check_alert('opengo', 'OpenGo 短期', …)`；重启后 `reset_ts` 已过期的窗口不恢复为有效读数。v1.58 的三档最紧 `min(rolling, weekly, monthly)` / `<20%` 全环红 / 三行详情卡口径已作废，历史图表见预览区留档。
- **凭据与计费备注**：`OPENGO_API_KEY` 与 DeepSeek 的 key 是两把独立凭据，查询只消耗该接口本身、不影响配额；`percent` 是整数（可能四舍五入），与网页控制台可能存在 ±1 的显示差。免费模型（如 `big-pickle`、`deepseek-v4-flash-free`）不计入此配额；到限后可切免费模型或改用 workspace 余额（`useBalance`）继续、余额消耗另计。
- **验证（v1.62）**：离线自测 `docs/opengo-v158-selftest.py`（v1.62 已扩展）与 `docs/v161-independent-selftest.py` 全部 PASS：解析坏值跳过、无 key 守卫、鉴权头、坏响应、本地凭据、6 槽 44×372 渲染、OpenGo 主环恒青绿 + 徽标点 <40% 橙 / <15% 红、3% 详情卡零红色像素、`_opengo_display` 忽略 monthly=1、tooltip/详情文本与 GLM 同构、`_apply_opengo_usage` 只用 rolling 设目标与告警。实机重启 pid 30128 后悬停真实截图 `docs/v162-live-glm.png`（GLM 100% / 周额度 75% / 等待同步）与 `docs/v162-live-opengo.png`（OpenGo 100% / 周额度 62% / 重置 4h59m；`readings.opengo` 为 rolling 100、weekly 62、monthly 81）。渲染示意 `docs/v162-opengo-glm-parity-preview.png`（脚本 `docs/opengo-v162-preview.py`）；图标候选稿 `docs/opengo-icon-preview.png`。

**MiMo 槽（已停用；代码已于 v1.59 删除，以下为历史记录）**
- 停用前只显示会话状态：环画暗色轨道，hover 详情卡报告忙 / 等待 / 空闲；不显示用量。
- 呼吸灯曾以 `mimocode.db` 主库及 `-wal` 的 mtime 判断活动；现在不扫描 MiMo 会话，也不显示这个槽位。
- **用量抓取在 v1.48 停用**：v1.43 曾接通官方平台接口 `GET platform.xiaomimimo.com/api/v1/tokenPlan/usage`（cookie 鉴权，与控制台逐位一致），但平台会话 cookie 是浏览器静默续期的短命凭证、拷出来约一天就过期，反复补 cookie 不划算。v1.59 删除了整套 MiMo 抓取、活动与绘制代码（`fetch_mimo_usage`、`_fetch_mimo_local`、`_fetch_mimo_remote`、`_draw_mimo_mark` 等，约 500 行）。
- `config.json` 的 `mimo` 段（`url` / `token` / `auth` / `budget` / `baseline_*`）现在**不会被读取**，留着只是历史配置；介意的话可以整段删掉。

**番茄工作闹钟（下段）**
- 锚定作息表：工作日 9:00–11:30、13:30–18:00 两个时段内连续跑「45 分钟工作 ↔ 15 分钟休息」；时段尾自然截断（上午 11:00–11:30、下午 17:30–18:00 为 30 分钟收尾工作段，倒计时递减到 0 正好落在午休/下班边界）
- 节假日 / 调休自适应：chinese-calendar 判定中国法定节假日与周末补班，调休补班的周末照常计时，假期显示「假日」不计时；库缺失或数据超范围时退回「周一~周五」近似
- 状态由墙钟每秒推导（非累计计时）：任意时刻启动即对位、睡眠/挂起后自动恢复、阶段边界不随运行时长漂移
- 时段外显示「待机 / 午休 / 下班 / 假日」+ 下次开工时刻；阶段切换、上/下午开工、午休、下班均弹 Windows 通知并闪烁提示
- 阶段圆点（工作=专注紫 / 休息=teal / 非工作=灰）+ 粗体阶段词（思源黑体）+ 等宽倒计时（冒号每秒呼吸）+ 5px 胶囊进度条（按标准 45/15 分钟归一，与倒计时严格同比例递减，归零即切阶段）

**通用**
- 右键菜单：立即刷新 / 保持展开 / 重置时间显示时刻 / 开机自启 / 退出
- 单击槽位：只刷新对应源；点击展开的详情卡：钉住 / 解除
- 可拖拽移动位置（拽着隐藏态细边拖动，松手处就地恢复整卡；松手时就近更新停靠侧）
- 圆角半透明悬浮窗口
- 支持开机自启动（登录后启动）

## 实施方案

- **语言**: Python 3
- **GUI**: tkinter（无边框置顶窗口 + Win32 分层窗口实现逐像素透明）
- **图像**: Pillow（PIL）绘制电池图标与番茄图标，支持圆角和抗锯齿
- **番茄钟**: `root.after` 每秒驱动倒计时状态机
- **通知**: winotify（WinRT toast）+ 注册表注册应用 AUMID，显示番茄图标与应用名
- **API**: 优先实时读取 ZCode 配置（`~/.zcode/cli/config.json` 当前供应商 + `~/.zcode/v2/config.json` 的 apiKey/baseURL），调用 GLM 配额接口获取用量；详见下方「API 配置来源」
- **刷新**: 后台线程请求 API，主线程更新 UI；会话活跃时每 5 分钟、空闲时每 10 分钟轮询

## 安装与运行

```bash
pip install -r requirements.txt
python main.py             # 在 DSH 等命令 Job 中会自动脱离重生；或双击 start.bat（pythonw 无窗口启动）
```

**API 配置来源（优先级从高到低）**：

> **GLM 源已恢复（v1.46）**：当前生效凭证是项目 `config.json` 里同账户的 bigmodel API key（仅用于查用量，gitignore 覆盖不外流）。注意 ZCode 的 OAuth coding plan 凭证存在加密凭据库（`enc:v1:`），仪表盘读不到，所以第 1 级「ZCode 当前配置」现在实际回落到第 2 级 `config.json`——这正是 v1.46 清空 `~/.zcode/v2/config.json` 里失效的 `builtin:bigmodel` 明文 key 的原因（它会以最高优先级遮住 config.json 的新 key）。

1. **ZCode 当前配置（默认生效，自动跟随更新）**：`~/.zcode/cli/config.json` 的 `model.providerId` 记录 ZCode 当前选中的供应商，其 `apiKey` / `baseURL` 明文存于 `~/.zcode/v2/config.json` 的 `provider[<id>].options`。仪表盘每次刷新（5 分钟）都现读这两个文件，**在 ZCode 里换 key、换供应商后无需任何手动操作**，最迟一个刷新周期自动生效。若活动供应商无可用 key（如切换到 OAuth 类套餐），自动改用配置中任一已启用且带 key 的供应商。
2. **项目 `config.json`**（已被 `.gitignore` 忽略，不会上传 key）：ZCode 不可用时的独立兜底，由 `setup_config.py` 固化。
3. **环境变量** `ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN`。
4. **`~/.claude/settings.json`** 的 `env` 字段（兼容 Claude Code）。

> **刷新兜底 key**：兜底 `config.json` 里的 key 过期后，重跑 `python setup_config.py` 即可——它会跳过已有 `config.json`，从 ZCode / 环境变量 / `~/.claude/settings.json` 读取最新配置写入（只覆盖 `base_url` / `token`，`mimo` 等手工段原样保留）。

> **MiMo 槽已停用（v1.48）**：不显示图标，也不扫描会话。`config.json` 的 `mimo` 段目前不会被读取，保留作历史配置。

> **摄像头离座锁屏已停用（v1.64）**：仪表盘进程不再嵌入 `E:\GIT_Space\safety-precautions\presence_lock.py`，启动时不会导入它、不创建 `presence-lock` 线程、不打开摄像头，也不会因离座 60 秒调用锁屏 / 关屏。独立运行的 `presence_lock.py` 与计划任务 `PresenceLockWatchdog`（已禁用）不在本项目内，本项目也不再拉起它们；需要恢复时把 v1.63 的启动块加回 `main.py` 的 `__main__` 即可。

> **DeepSeek / OpenGo 凭据（v1.61 起独立于 DSH）**：不走上面的 GLM 兜底链，也不读 DSH 凭据库或会话日志。三个凭据直接写在项目本地 `config.json`（已被 `.gitignore` 忽略，不随仓库外流；备份在 `config.json.bak-v160`）：
>
> ```json
> {
>   "base_url": "https://open.bigmodel.cn/api/anthropic",
>   "token": "GLM 用量查询 key",
>   "deepseek": { "account_token": "DeepSeek 平台账户 token（get_user_summary 用）", "api_key": "sk-...（api.deepseek.com 余额用）" },
>   "opengo": { "api_key": "OpenCode Zen Go 的 API Key" }
> }
> ```
>
> 也可用环境变量 `DEEPSEEK_ACCOUNT_TOKEN` / `DEEPSEEK_API_KEY` / `OPENGO_API_KEY` 兜底（`config.json` 优先）。凭据缺失时对应槽位显示 `--`（tooltip 写明原因），不计故障；补上凭据后最迟一个刷新周期自动出数。账户 token / API Key 过期后需要从各自平台重新获取并改 `config.json`，程序不再代你从 DSH 登录态取。GLM 槽的凭据链（ZCode → config.json → 环境变量 → ~/.claude/settings.json）保持不变。

**开机自启**：悬浮窗上右键 →「开机自启（点击切换）」，开启后登录 Windows 自动后台启动；对应注册表项 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 的 `GlmDashboard`。

**从自动化 / 沙盒环境重启（重要）**：部分自动化工具（如 DSH 等）的沙盒把每条命令放进带 `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` 的 Windows Job Object，命令一结束整棵进程树（含 `wscript` 拉起的 pythonw）会被强制回收——表现为"启动成功、几秒后无声消失、无任何日志"。

**v1.63 起自动脱离**：`main.py` 启动时先查自身 Job 的 `LimitFlags`（`IsProcessInJob` + `QueryInformationJobObject(JobObjectExtendedLimitInformation)`）：若带 `KILL_ON_JOB_CLOSE`，就在 `_ensure_single_instance()` 之前用 `CREATE_BREAKAWAY_FROM_JOB` 把自身以 `pythonw.exe main.py --detached-child` 重生，父进程立即 exit 0；新进程不带该标志、不在 Job 内，DSH 退出/重启不再连坐。宿主不允许 breakaway 时自动回退 `WMI Win32_Process.Create`（新进程父为 WmiPrvSE）；两条路都失败才原位运行。`--no-detach` 可禁用自动脱离，`--detached-child` 是内部标志，不影响整轨单实例互斥。正常在桌面双击 `start.bat` / `launch-dashboard.vbs` 不在 Job 内，行为不变。

因此在 DSH 的 pwsh 工具里直接 `python main.py`（或 `Start-Process python.exe -ArgumentList 'main.py'`）即可，不必再绕 explorer。日志会有 `detach: 已用 CREATE_BREAKAWAY_FROM_JOB 启动独立进程`（或 WMI 回退那一行），随后是子进程的 `start: pid=<新 pid>`。若需手动兜底，仍可让 explorer 代为启动：`C:\Windows\explorer.exe "E:\GIT_Space\glm-plan-dashboard\launch-dashboard.vbs"`（从 Git Bash 直接调 explorer 传中文路径可能因参数编码丢失而不触发，改用 `powershell Start-Process explorer.exe -ArgumentList "<vbs 路径>"`）。在沙盒里直接 `wscript launch-dashboard.vbs` 或 `schtasks` 仍不可行（前者被 Job 连坐回收，后者被沙盒拦截）。进程在跑但看不到悬浮窗时，先检查它是否缩成了屏缘 6px 细条（鼠标触及该侧屏缘即滑出），位置记忆在 `ui_state.json`。

## 更新日志

### v1.64
- **需求**：用户要求「把插件中关于相机检测人脸, 然后关闭屏幕的那一部分功能禁了, 然后更新 README 和版本, 再独立重启这个项目」。
- **改动**：`main.py` 的 `__main__` 入口删除 8 行 `presence_lock` 嵌入块（原 2666–2673 行）：去掉 `_presence_dir = 'E:\\GIT_Space\\safety-precautions'` 的 `sys.path.insert`、`import presence_lock as _presence` 与 `threading.Thread(target=_presence.run_service, kwargs={'camera': None}, name='presence-lock', daemon=True).start()`。启动流程变为：Job 自脱离检查 → `_ensure_single_instance()` → 直接进入 `GLMWidget().run()`。`main.py` 文件头与模块版本号升到 v1.64；其余刷新、凭据、渲染、番茄钟、单实例互斥逻辑一行未改，`requirements.txt` 不变（`presence_lock` 的 cv2 / numpy / psutil 从未在本项目声明）。`E:\GIT_Space\safety-precautions` 目录及其文件未改动；系统计划任务 `PresenceLockWatchdog` 检查时为 `Disabled`。
- **效果**：仪表盘进程内不再有摄像头采集、YuNet 人脸检测 / SFace 识别、无人 1 分钟锁屏或熄屏（`ES_DISPLAY_REQUIRED`）代码路径；独立运行时也不会拉起 `presence_lock` 服务。
- **验证**：`python -m py_compile main.py` 通过；`main.py` 可执行代码检索无 `presence_lock` / `safety-precautions` / `cv2` 引用（仅文件头 v1.64 历史说明提及）；`docs/v161-independent-selftest.py` 与 `docs/opengo-v158-selftest.py` 全过（ALL OK）。重启：停掉旧 pid 31492 后在 DSH pwsh 中直接 `python main.py`，日志 `detach: 已用 CREATE_BREAKAWAY_FROM_JOB 启动独立进程`，新进程 `pythonw.exe main.py --detached-child` pid 7144、SessionId=1、父 pid 40332 已退出；跨进程 `IsProcessInJob(7144)` 返回 `in_job=0`；`dashboard.log` 记 `[2026-12-22 17:25:05] start: pid=7144`，`ui_state.json` mtime 17:25:06，窗口句柄 9638978（tk）Responding=True；`Get-Process -Id 7144 -Module` 无 opencv / cv2 / onnx / numpy / psutil 加载，`Win32_Process` 无 `presence_lock` 相关进程。

### v1.63
- **需求与根因**：用户要求"独立运行插件, 不要被 DSH 的重启影响"。上一版是从 DSH 的 pwsh 工具里 `Start-Process pythonw main.py` 拉起的（v1.62 的 pid 30128）：实测 DSH 命令进程处于带 `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` 的 Job Object（`LimitFlags=0x2800`，含 `0x2000` KILL_ON_JOB_CLOSE 与 `0x800` BREAKAWAY_OK），Job 关闭/DSH 重启时整棵进程树被回收，`dashboard.log` 没有退出记录。v1.61 去掉的是凭据与会话依赖，没有处理进程归属。
- **自脱离**：新增 `_job_kill_on_close()`：`IsProcessInJob` + `QueryInformationJobObject(JobObjectExtendedLimitInformation)` 读 `LimitFlags`（256 字节 buffer offset 16，掩码 `0x2000`）。`__main__` 把自脱离放在 `_ensure_single_instance()` 之前：argv 不含 `--detached-child` / `--no-detach` 且命中 kill-on-close Job 时，`_relaunch_detached()` 以 `pythonw.exe main.py --detached-child` + `CREATE_BREAKAWAY_FROM_JOB` 重生并 `sys.exit(0)`；breakaway 被拒（OSError）时 `_relaunch_via_wmi(args, root)` 用 `powershell -Command Invoke-CimMethod Win32_Process.Create` 回退（`CommandLine` / `CurrentDirectory` 经环境变量传参）；都失败才原位运行并写日志。
- **边界**：新进程不在任何 Job 中；`--detached-child` 跳过自脱离检查但照常走 `Global\GlmDashboard_SingleInstance` 互斥，重复启动第二次仍被单实例吞掉；`--no-detach` 留给调试。未改刷新、凭据、渲染、开机自启（Run 键仍指向 `pythonw main.py`）；README 顶部与「从自动化 / 沙盒环境重启」小节已同步为「DSH shell 里直接 `python main.py` 即可，自动脱离；explorer 仅作手动兜底」。
- **验证**：`python -m py_compile main.py`；`docs/v161-independent-selftest.py` 与 `docs/opengo-v158-selftest.py` 全过（ALL OK）。DSH pwsh 工具里 `Start-Process anaconda\python.exe main.py`：launcher pid 14756 立即 exit 0，日志 `detach: 已用 CREATE_BREAKAWAY_FROM_JOB 启动独立进程`，新进程 `pythonw.exe main.py --detached-child` pid 46832、SessionId=1、跨进程 `IsProcessInJob=False`；`dashboard.log` `[2026-12-18 09:25:27] start: pid=46832`，`ui_state.json` mtime 09:25:27。已有实例 pid 50608 在跑时重复启动，pid 50608 保持存活、进程数仍为 1。WMI 回退用带空格路径的探针单独实跑：pid 38448、`in_job=0`、argv 与 cwd 保真。
- **规模**：main.py 2613 → 2688 行（+75），115729 → 119981 bytes；已提交 main 分支。

### v1.62
- **需求与依据**：OpenCode Go 套餐与 ZCode GLM 计费规则同构（滚动 5h 短期窗口 + 周额度），用户要求「鼠标悬停展示的结果应该是一样的，光圈剩余量表示的结果是一样的，以 GLM 的结果为准」。此前 OpenGo 槽（v1.58）自成一套：环与数字取 rolling / weekly / monthly 三档最紧值、`<20%` 整环转红、悬停卡三行罗列三窗口并把标题右侧标成「最紧 5h/周/月」——与 GLM 的「环 = 5h 短期剩余、卡 = 大数字 + 周额度 + 短期重置」语义不一致，故重做为 GLM 同口径。
- **主环 / 环下数字**：`_opengo_display(windows)` 只取 `rolling.remaining` 作为主值与告警值；`_draw_slot_tile` 删除 OpenGo 专有分支，与 GLM 共用「品牌色环 + `_draw_quota_badge` + 数值」绘制路径：主环恒青绿 `#2BC7B4`（低额度不再转红，与 GLM 蓝环恒蓝一致），仅徽标点在 `<40%` 橙 / `<15%` 红；`create_widget_image` 的 values 里 `opengo` 取 `disp.get('opengo', opengo_view['remaining'])`。
- **悬停卡 / tooltip**：抽出两槽共用的纯函数 `_quota_short_tooltip(label, remaining, reset_ts, now=None)`、`_quota_tooltip_lines(label, short_remaining, short_reset_ts, weekly_remaining, now=None)` 与 `_quota_detail_lines(weekly_remaining, short_reset_ts, clock_mode, now=None)`。GLM 与 OpenGo 的卡片同为 168×64：大数字 = 5h 剩余、右列第 1 行 `周额度 {weekly}%`、第 2 行 `重置 {h}h{mm}m`（时钟制 `重置 HH:MM`，无重置时刻 `等待同步`）；OpenGo 工具提示改为两行 `OpenGo 短期剩余: 100%（… 后重置）` / `OpenGo 周额度剩余: 62%`（无数据时 `--`，未配置 Key / 等待同步仍能区分）。删除 `_opengo_reset_text`、`_draw_opengo_detail_card`、`GLMWidget._opengo_tightest` 及 `create_detail_image` 里 OpenGo 提前返回的旧分支。
- **数据与告警**：`_apply_opengo_usage` 在写入三窗口原始读数后只把 rolling 送入 `_set_targets(opengo=…)` 与 `_check_alert('opengo', 'OpenGo 短期', …)`；`monthly`（及 weekly 的 state）仍解析、仍落 `ui_state.json` 的 `readings.opengo.{rolling,weekly,monthly}`，便于回溯与后续产品再变口径，但不再影响任何显示或提醒。`_save_state` / 重启恢复未改；无 key、接口失败、摘牌、点击单刷等失败路径未改。
- **验证**：① `docs/opengo-v158-selftest.py` 更新并全过（ALL OK）：布局断言 OpenGo 在任何 >0 额度时青绿环像素恒在、3% 时无红色环像素且仍有青绿、红仅出现在徽标点（<15%）、15–39% 为橙点、≥40% 无徽标点；详情卡 3% 零亮红像素且青绿存在；新增 `_opengo_display` / `_quota_tooltip_lines` / `_quota_detail_lines` 与 GLM 文本逐字等价断言；`_apply_opengo_usage` 桩测试确认仅 rolling 触发目标与告警、monthly=1 被忽略、缺 rolling 不设目标。② `docs/v161-independent-selftest.py` 全过（无 DSH 符号、本地凭据、activity 仅 glm/codex、6 槽 44×372）。③ 实机重启（`pythonw main.py`，pid 30128）无异常，悬停截图：GLM 槽 `100% / 周额度 75% / 等待同步`（`docs/v162-live-glm.png`），OpenGo 槽 `100% / 周额度 62% / 重置 4h59m`（`docs/v162-live-opengo.png`，真实 `readings.opengo` rolling 100 / weekly 62 / monthly 81；monthly 未显示）；对照渲染板 `docs/v162-opengo-glm-parity-preview.png`（`docs/opengo-v162-preview.py`，旧 `docs/opengo-v158-preview.py` 已重命名并重写为 v1.62，v1.58 历史图保留）。
- **规模**：main.py 2658 → 2613 行（v1.61 的两处旧 OpenGo 渲染分支与多余 helper 移除，净减约 45 行）；已提交并推送到 GitHub `main` 分支。

### v1.61
- **独立运行，去除 DSH 依赖**：`main.py` 不再读 `$DSH_HOME/.credentials.yaml`（也不再去猜 `~/.dsh-home` / `~/.dsh` / `~/.dsh-headless`），不再扫 `$DSH_HOME/sessions/**/session.v4.jsonl.zstd` 判断 DeepSeek / OpenGo 忙闲。删除 `_deepseek_credentials_path`、`_dsh_credential_ref`、`DSH_PROVIDER_TO_SLOT`、`_dsh_activity_cache`、`_dsh_session_entries`、`_dsh_parse_events`、`_dsh_session_turn_state`、`_dsh_session_full_scan`、`_dsh_session_hot_entries`、`_scan_deepseek_activity` 等约 174 行（main.py 2883 → 2658 行，225272 → 117141 字节）；`scan_activity_states()` 只保留 GLM / Codex 的会话文件信号，`_apply_activity` 去掉 DeepSeek / OpenGo 的免 toast 特例。`zstandard` 不再是运行时依赖。请求头 `x-dsh-auth-token` 是 DeepSeek 平台接口自己的字段名，保留不动。
- **凭据改读项目本地 `config.json`**：新增 `_local_credential(section, key, env_name)`（每次抓取现读、`config.json` 优先、环境变量兜底）；`deepseek.account_token` ← 原 DSH `records."deepseek-account-platform/default".payload.token`，`deepseek.api_key` ← 原 DSH `refs.DEEPSEEK_API_KEY`，`opengo.api_key` ← 原 DSH `refs.OPENGO_API_KEY`。已把三个凭据迁入本项目 `config.json`（迁移前副本 `config.json.bak-v160`，被 gitignore 覆盖）；报错文案与 tooltip 不再写 DSH。GLM 的 ZCode → config.json → 环境变量 → `~/.claude/settings.json` 凭据链、Codex 的 `~/.codex` 数据源、`presence_lock` 嵌入均保持原样（它们不是 DSH）。
- **行为变化（有意）**：DeepSeek 平台鲸鱼 / API 鲸鱼 / OpenGo 槽不再出现「调用中」冷白 busy 呼吸环，只保留余额档位环（API 鲸鱼照常余额呼吸）与订阅环；GLM / Codex 的 busy / blocked / 会话结束 toast 不变。现有 `ui_state.json` 的 `readings.deepseek` / `deepseek_api` / `opengo` 直接沿用，不会因升级丢读数。
- **验证**：`DSH_HOME=Z:\no-such-dsh-home` 下（无 DSH 凭据文件）运行自检 `docs/v161-independent-selftest.py` 全过；实调三个接口返回：DeepSeek 平台余额 ¥270.95（normal 270.95 + bonus 0）、DeepSeek API 余额 ¥176.13（topup 176.13 + granted 0）、OpenGo 三窗口 rolling / weekly / monthly 齐全，总耗时 1.2s；`scan_activity_states()` 只返回 `glm` / `codex` 两键。另用清空全部 `DSH_*` 环境变量的临时启动器（经 WMI 启动后即删）实机拉起 `pythonw` pid 35732：`dashboard.log` 记 `[2026-12-17 14:08:06] start: pid=35732`，`ui_state.json` 14:08:07 写入三源新读数（DeepSeek 270.95440844 / API 176.13 / OpenGo rolling 3.0 · weekly 62.0 · monthly 81.0）；实机截图 `docs/v161-live-independent.png`：六槽 GLM 100%、Codex 26%、DeepSeek ¥271、DeepSeek API ¥176、OpenGo 3%、番茄钟 14%。

### v1.60
- **代码精简**：用 `ast.parse` → 去 docstring → `ast.unparse` 重新生成 main.py（保留一份精简模块头注释），v1.58 的 4628 行 → **2883 行**（-37.7%），225272 → 122077 字节；相对 v1.57 基线 4323 行 = 66.7%，未达「压到 50%」目标。删除了重复空行、注释、冗余括号与 docstring；行为不变：`docs/opengo-v158-selftest.py` 全过，与 v1.59 的 `create_widget_image` 全相位像素对比 0 diff。
- **重启实测（v1.60 / pid 34976）**：25s 窗口 CPU 0.453s → **1.8% 单核**；RSS 90.3MB、USS 67.8MB；实机六槽 + OpenGo 悬停卡截图 `docs/v160-live.png`（5h 剩 3% / 周 62% / 月 81%）。

### v1.59
- **会话活动扫描增量解析**：`_dsh_activity_cache` 按 path 记 `{mtime_ns, size, pos, pending, provider, turn_open}`；`_dsh_session_turn_state` 只在文件变化时从上次解压字节位置继续（`zstd` 流式解压增量），新增 `_dsh_parse_events` / `_dsh_session_full_scan`；新 size 小于已读位置时视为截断重扫。每 15s 才做一次全目录枚举（`_DSH_FULL_SCAN_TTL = 15.0`，`_dsh_session_hot_entries`），其余轮次只 `os.scandir` 16 个 workspace 目录（约 1.2ms）；`_newest_mtime` 改用 scandir 递归。
- **渲染瓦片缓存**：`_draw_slot_tile` 每槽 44×72 RGBA 瓦片（3× 超采样后 LANCZOS），`_slot_tile_key` 状态签名 + 动画 step → `_SLOT_TILE_CACHE` LRU 420 张；底板 `_rail_background` / `_rail_background_big` 按槽数缓存；`create_widget_image` 只做底板拷贝 + 槽瓦片 paste。实测单帧 26.4ms → 0.08ms（busy 中位），输出与 v1.58 逐像素一致（全相位 0 diff）。
- **删除 MiMo 死代码**（v1.48 起停用）：`_fetch_mimo_local` / `_fetch_mimo_remote` / `fetch_mimo_usage` / `_draw_mimo_mark` / `_mimo_*` 及 GLMWidget 的 mimo 分支，`DISABLED_SOURCES` 只剩 `codex:bili`；main.py -585 行 → 4237 行（提交 1566109）。
- **实测**：CPU 34% → 1.8% 单核（约 17×）；磁盘读 2.3MB/s → 368B/s；RSS 140MB → 95MB。presence_lock 仍在进程内嵌入（内存目标 ≤70MB 未达成）。

### v1.58
- **新增 OpenGo 订阅槽（第 5 个 LLM 槽）**：插在 DeepSeek API 鲸鱼槽之后、番茄钟之前；状态轨 44×312 → 44×372（槽距 60，顺序 GLM / Codex / DeepSeek / DeepSeek API / OpenGo / 番茄）。`_SLOT_KEYS` 加 `"opengo"`，`DSH_PROVIDER_TO_SLOT` 加 `opengo → opengo`，`_scan_deepseek_activity` 初始状态补 `opengo: idle`，`_apply_activity` 不为其 busy→idle 弹 toast。
- **图标（用户选定 A1）**：石墨圆底（46,46,52）+ OpenCode 方框字标（白色方框 + 上镂空露底 / 下灰内芯 110,110,118）+ 青绿订阅环 `OPENGO_AQUA=(43,199,180)`；`_draw_opengo_mark(d,cx,cy,size)` 按 size 等比绘制，圆盘半径 `size*0.75`、方框高 `size*1.16`。
- **三档共享额度口径**：`fetch_opengo_usage()` 读 `https://opencode.ai/zen/go/v1/usage`，Bearer 取 `$DSH_HOME/.credentials.yaml` 的 `refs.OPENGO_API_KEY`（`_dsh_credential_ref()` 抽取出来与 DeepSeek API 余额共用）。响应 `usage.{rolling,weekly,monthly}` 的 `percent` 是已用百分比（0–100），`remaining = 100 − percent`，`resetsAt` 为各自的 ISO-8601 UTC 重置时刻。环填充 / 环下数字 / tooltip 取三档中 **剩余最紧** 的一个；`<20%` 环与数字转红（与 GLM / Codex 阈值一致），环上继续按 `_draw_quota_badge` 画橙/红点。
- **详情卡**：悬停 OpenGo 槽仍是 168×64，标题 `OpenGo 订阅` + 右上 `最紧 5h/周/月`（未配置时 `未配置 Key`），三行 `5h 剩余 3% · 1h02m 后重置` / `周 剩余 62% · 3天21h 后重置` / `月 剩余 81% · 30天22h 后重置`，最紧那行着色（<20% 红，否则青绿），时钟制切换为 `HH:MM 重置` / `MM-DD HH:MM 重置`。
- **数据与失败口径**：解析逐窗口校验 `percent`（有限数、0–100）与 `resetsAt`（带时区 ISO-8601），坏窗口跳过、三个全坏才算失败；无 key 时走「未配置」不计故障（槽位保持挂载，`--` + 等待同步），接口/网络失败计入 `DEAD_AFTER=12` 摘牌。`readings.opengo` 存 `{window: {remaining, reset_ts}}`，重启后已过期的 `reset_ts` 不当作有效读数。`_check_alert("opengo", "OpenGo 订阅", 最紧剩余)` 接入既有 40/15 阈值通知。
- **验证**：`docs/opengo-v158-selftest.py` 离线自测全过（解析 3/62/81 与坏值跳过、无 key 守卫、鉴权头、坏响应、活动态映射、6 槽渲染 44×372 与颜色阈值、详情卡倒计时/时钟/未配置/部分缺失、重置文案）；实机 `fetch_opengo_usage()` 0.80s 返回 rolling 剩 3.0（+3.95h）、weekly 剩 62.0（+93.25h）、monthly 剩 81.0（+742.87h）。示意板 `docs/v158-opengo-preview.png`；实机悬停截图 `docs/v158-live-opengo.png`。
- **顺带修复读数补写**：`_save_state(throttle=True)` 在 60 秒窗口内原本只置 `_state_dirty=True` 却没人补写（导致启动后各源读数落盘不全）；`_pomo_tick_once` 每秒 tick 在窗口过后补写一次。实测重启 68s 后 `ui_state.json` 的 `readings.opengo` 三窗口读数均为实值（此前为 `null`）。

### v1.57
- **两槽恢复独立（修正 v1.56 的联动误读）**：删除 `ds_call_busy`；两槽的 `_draw_activity_overlay` 恢复 `activity.get(key)`，各看自己的 provider。只有实际在跑的那一路亮冷白 busy 环，另一条保持空闲样式。`scan_activity_states()` 的判定口径不变。
- **被调用时的动画同款**：保留 v1.56 的底环改动——被调用时两槽都走“余额档位色 `_draw_breath_ring` + 冷白 `_draw_activity_overlay(busy)`”，同相位 `now`。合成验证：`{"deepseek":"busy"}` 时 API 槽与空闲帧逐像素相同；`{"deepseek_api":"busy"}` 时平台槽与空闲帧相同；两槽 busy 时环带（r≥14px）逐像素一致。
- **说明**：空闲时 API 鲸鱼仍按 v1.53 的余额档位做蓝/黄/红呼吸（余额指示，不是调用态）；平台鲸鱼空闲为静态档位环。当前 DSH 若确有多个 workspace 同时跑 DeepSeek（例如 account 与 official 各一轮），两槽会同时 busy，这是实际并发而非联动。
- **验证与图**：渲染示意 `docs/v157-independent-busy-preview.png`；合成活动态断言通过（仅变动本槽行段、空闲对比、环带一致）。

### v1.56
- **DeepSeek 两鲸鱼共享调用态**：`create_widget_image` 里新增 `ds_call_busy = activity.get("deepseek") == "busy" or activity.get("deepseek_api") == "busy"`。任一 provider 在调用，平台鲸鱼槽和 API 鲸鱼槽一起做第二条的同款动画：余额档位色 `_draw_breath_ring` 打底 + `_draw_activity_overlay(busy)` 冷白环（2.4s、同相位 `now`）；平台鲸鱼在 busy 时临时改为呼吸环，空闲沿用静态余额档位环，API 鲸鱼空闲仍按原设计呼吸。`scan_activity_states()` 的判定口径不变。
- **GLM / Codex busy 动画一致（复核）**：两者都走 `_draw_activity_overlay(busy)` → `_draw_breath_ring`（r15、3.6px、冷白 `(222,238,255)`、2.4s、相位 `now`、alpha 55→255），v1.54 起已同源，本次无需改。
- **验证**：合成活动态下 `{"deepseek": "busy"}` 与 `{"deepseek_api": "busy"}` 的渲染帧 `numpy.array_equal` 为 True（两条鲸鱼同相位逐像素一致）；空闲时平台鲸鱼静态环不随相位变化；实机重启后本会话（deepseek-account busy）两条鲸鱼同时亮冷白 busy 环。渲染示意 `docs/v156-shared-busy-preview.png`。

### v1.55
- **线宽 ×2**：四个 LLM 槽统一线宽 `WHALE_API_RING_STROKE` 1.8 → 3.6px（半径仍 15px；番茄钟 3.0px 不动），busy 冷白呼吸环与 API 余额鲸鱼环同用该值。
- **DeepSeek 两槽按调用呼吸**：新增 `_dsh_session_paths()` / `_dsh_session_turn_state()` / `_scan_deepseek_activity()`，只读 DSH 会话日志 `$DSH_HOME/sessions/**/session.v4.jsonl.zstd`（zstandard），按最后一个 `turn/start` 是否已有 `turn/end` 判断本轮是否在跑；由 `request/header.config.provider` / `assistant/message.source.provider` 映射 `deepseek-account` → 平台余额鲸鱼槽、`deepseek-official` 或 llm-pi-ai `deepseek` 路由 → API Key 余额鲸鱼槽。判断结果并入 `scan_activity_states()` 的 `activity` 字典（新增 `deepseek` / `deepseek_api` 两个 key）。busy 时在余额环上叠冷白 `_draw_breath_ring`（2.4s、相位 `now`）；平台鲸鱼空闲时无呼吸，API 鲸鱼仍按余额档位呼吸。只读本地、不新增网络请求、不读 Key 明文；只覆盖 DSH 发起的调用，其它客户端直接用同一把 Key 测不到。busy→idle 不弹会话结束 toast。
- **缓存与边界**：解压结果按 `(mtime_ns, size)` 缓存；只扫描 15 分钟内有写入的会话日志；`turn/start` 后 provider 重置为 None 等待本轮 `request/header`，解压/半截日志异常沿用上次结果。新增 `DSH_PROVIDER_TO_SLOT` 映射表。
- **验证**：合成 DSH 日志测试（official / account / pi-ai deepseek 映射、turn/end 回 idle、>15 分钟忽略、同轮最后 provider 生效）通过；实机重启后本会话 `deepseek-account` 正在跑，平台鲸鱼槽显示冷白 busy 呼吸环（`docs/v155-live-deepseek-call.png`），切至 idle 路径经合成日志验证；渲染示意 `docs/v155-call-breathing-preview.png`。

### v1.54
- **线宽统一（外径仍 15px）**：GLM / Codex / DeepSeek 平台余额 / DeepSeek API 余额四个 LLM 槽外圈统一为半径 15px、线宽 1.8px（原 3.0px）；番茄钟非 LLM，维持 3.0px 不动。DeepSeek 平台余额的整圈与 GLM / Codex 的额度弧都按新线宽绘制。
- **busy 呼吸灯与第 4 槽同源**：GLM / Codex 运行态 `_draw_activity_overlay` 的 busy 分支改为直接调用 `_draw_breath_ring`（半径 15px、线宽 1.8px、冷白 `(222,238,255)`、2.4s、相位 `now`）：环芯 alpha 55→255、柔光 0.6→2.8×（原 2.2px / alpha 40→140 / 柔光 0.7→3.3×）。同相位下两条路径逐字节一致；blocked 的琥珀外脉冲不变。
- **第 4 槽鲸鱼整只缩小**：底盘边长 22→18px（−18%）、圆角 7→5.7、U 字号 18→14.7 / 上移 3.6→2.95、宠物高 15→12.3 / 下移 2.5→2.05；鲸鱼环沿用半径 15px / 线宽 1.8px，圈内留白 2.2→4.2px，三档颜色语义不变。
- **验证**：`_draw_activity_overlay(busy)` 与 `_draw_breath_ring` 在四个相位逐字节相等；实测 `create_widget_image` 空闲 / busy 峰值 / 谷值三帧正常（`docs/v154-ring-width-preview.png`），实机截图 `docs/v154-live-llm-rings.png`；当前实扫 GLM / Codex 均为 idle，DeepSeek 两槽无闲忙信息源。

### v1.53
- **新增 DeepSeek API 余额鲸鱼槽**：状态轨由四槽扩到五槽（44×252 → 44×312，槽距仍 60，顺序 GLM / Codex / DeepSeek / DeepSeek API / 番茄）。图标 = 蓝紫渐变圆角方块 + 大写 U 底 + DSH 右下角敲键盘的鲸鱼宠物（`assets/deepseek-api-whale.svg/.png`）；环下显示 API 余额整数元，悬停卡给精确到分的总额 + 充值/赠送拆分 + 档位词。
- **呼吸圈与档位色**：在第二只鲸鱼槽最外围画一圈呼吸灯（半径 17.5、线宽 1.8、周期 2.4s），颜色沿用同一档位函数：`> ¥50` 蓝 `#4D6BFE` / `¥5 < 余额 ≤ ¥50` 亮黄 `#FFD60A` / `≤ ¥5` 亮红 `#FF453A`；无数据时用灰色占位呼吸环。跌破阈值弹一次通知，充回自动复位。
- **数据源**：`GET https://api.deepseek.com/user/balance`，Bearer 取 `$DSH_HOME/.credentials.yaml` 的 `refs.DEEPSEEK_API_KEY`，解析 `balance_infos` 中 CNY 钱包的 `total_balance` / `topped_up_balance` / `granted_balance`。它与 v1.51 的 DeepSeek 账户余额槽相互独立，读数分别落 `readings.deepseek` 与 `readings.deepseek_api`。

### v1.52
- **启动默认回主显示器**：`_restore_pos` 只恢复仍落在主显示器上的记忆位置；首启、上次停在副屏或所在屏已拔/改布局时，重启直接贴主屏右缘默认落点（悬空 8px、竖直居中），不再被副屏记忆带走。运行期跨屏拖动/贴边停靠不变。启动主屏需求已写入 `main.py` 文件头与多屏显示器感知段。

### v1.51
- **新增 DeepSeek 余额槽**：状态轨由三槽扩到四槽（高 192 → 252，槽距仍 60，顺序 GLM / Codex / DeepSeek / 番茄）。DeepSeek 槽画满环、整圈按余额档位着色（>¥50 `#4D6BFE` / ¥5–50 亮黄 / ≤¥5 亮红），环下写整数元而非百分比；悬停卡给精确到分的余额、充值/赠送拆分与档位词。凭据只读 DSH 登录态 `$DSH_HOME/.credentials.yaml`（`deepseek-account-platform/default`），未登录时槽位保持挂载显示 `--`，接口失败才按 `DEAD_AFTER=12` 轮摘牌。
- **GLM 图标换黑白 Z 标**：弃深蓝晶体，改为 z.ai 官方 logo 形制的深色圆角方块 + 白色 Z（顶横杠 / 梯形斜主干 / 右下折钩），12px 下与洋红终端符、蓝底鲸鱼、沙漏区分明显；GLM 环色保持不变。
- **预警口径**：DeepSeek 图标恒为品牌蓝盘 + 白鲸，只有外环变色（用户定稿）；余额数字不染预警色，档位词在悬停卡内着色。跌破阈值弹一次通知，充回后自动复位。

### v1.50
- **修复启动 crash-loop（`reset_ts` 为 null 时 TypeError）**：GLM 短期窗口未启用时用量接口不返回 `nextResetTime`，`_apply_glm_usage` 旧写法 `result.get("short_term_reset_ts", 0)` 把 `None` 存进读数并落盘 `ui_state.json`（`readings.glm.reset_ts: null`）；下次启动恢复时 `glm_saved.get("reset_ts", 0) > now` 对显式 null 不走默认值 → `None > float` TypeError，连续崩 5 次后放弃重启，悬浮窗消失。
- 三处修正：恢复侧（glm / mimo 两处同型隐患）改为「值真值 + 比较」双保险（与 codex 恢复同款，`None`/过期一律归 0.0=无重置点）；写入侧 `_apply_glm_usage` 改 `result.get("short_term_reset_ts") or 0` 源头拦截，null 不再落盘。现存 `ui_state.json` 里的 null 由恢复侧容错归 0，文件自愈，无需手改。

### v1.49
- **默认落点改为主显示器**：首启（无 `ui_state.json`）或记忆位置所在屏已离线时，卡片贴**主显示器**（`EnumDisplayMonitors` + `MONITORINFOF_PRIMARY`，新增 `primary_monitor_rect()`）右缘悬空 8px、竖直居中；此前按「鼠标所在屏」定位，多屏/远控虚拟屏把光标留在副屏时首启卡片会落到第二块屏（实测贴到 x=5066 的副屏右缘，主屏上什么都看不到）。记忆位置仍优先于默认值，拖到哪块屏就记哪块。
- `ui_state.json` 的 `x`/`y` 已归位到主屏右缘（`1996, 544`，主屏 2048×1280、三槽高 192）。

### v1.48
- 默认状态轨改为 GLM、Codex、番茄钟三槽：停用与默认账号使用同一凭证、同一用量接口的 `codex:bili` 槽，以及套餐到期的 MiMo 槽。相关账号目录和代码保留。
- 周期刷新现在会跳过已停用的 Codex 账号；会话扫描沿用现有停用过滤，不再对这两个槽位触发提醒。

### v1.47
- **Kimi 源整体移除**：Kimi Code 套餐已取消、后续不会再用——与 GLM（v1.40 停用保留代码）、MiMo（v1.45 停抓保留代码）的「停用留尸」不同，这次按需求把通道删干净：`fetch_kimi_usage` / `_kimi_server_targets` / `KIMI_*` 常量 / `KIMI_GREEN` / `_draw_kimi_mark`（绿色星芒图标）/ 状态轨与详情卡的 kimi 分支 / tooltip 与读数持久化（`_apply_kimi_usage`、`readings.kimi`）/ 闲忙 watcher（`~/.kimi-code/server/events` 会话信号）全部删除。`_SLOT_KEYS` 回三源，状态轨 glm/codex/mimo/pomo 四槽、`WIDGET_H` 312 → 252（`SLOT_LAYOUT` 单一派生，自动重排）
- **删除即验证**：`grep -i kimi main.py` 零残留；import 冒烟（`SLOT_KEYS=('glm','codex','mimo','pomo')`）+ GLM 抓取实测正常；重启后 `ui_state.json` 的 readings 只落 glm/codex/mimo。要找回 Kimi 代码看 v1.46 及之前的 git 历史

### v1.46
- **GLM 槽恢复**：v1.40 因 key 失效停用的 GLM 源重新启用——使用者回归 GLM Coding Plan（bigmodel 个体版，OAuth 登录 ZCode），另提供同账户 API key（仅用于查用量）写入项目 `config.json`。`DISABLED_SOURCES = ()` 恢复五槽（44×312，`SLOT_LAYOUT` 自动推导）
- **用量接口兼容积分口径**：coding plan 的用量接口不再返回 `TOKENS_LIMIT` 而是 `CREDIT_LIMIT`（积分额度，字段同构：unit=3 短期窗口、unit=6 周窗口、percentage=已用百分比、nextResetTime=毫秒时间戳）。解析过滤从单收 `TOKENS_LIMIT` 扩为两种都收，其余逻辑（剩余=100−已用、重置倒计时、阈值告警）原样复用。实测短期 12000 积分已用 56、周 60000 积分已用 56，环 99%、倒计时正常
- **凭证链修正**：`~/.zcode/v2/config.json` 里 `builtin:bigmodel` 的失效明文 key 清空（备份 `.bak.20261025`）——它属于配置链最高优先级，不清空会一直遮住 `config.json` 的新 key，GLM 槽永远拿死 key 撞 `Authentication Failed`。已确认 ZCode 的 OAuth coding plan 凭证（`oauth:bigmodel:access_token` 等）在加密凭据库（`enc:v1:`）中、无明文副本，仪表盘读不到；会话进程环境里的 `ANTHROPIC_API_KEY` 是 zcode.z.ai 网关专用 key，对 open.bigmodel.cn 无效——「零配置读当前套餐用量」没有路径，key 是唯一解
- **launch-dashboard.vbs 修正**：删掉硬编码的旧 E 盘路径（本机不存在，explorer 代启静默失败），改为运行时推导——脚本目录取 `WScript.ScriptFullName`、pythonw 走 PATH（`D:\ProgramData\anaconda3` 在 PATH 上）；文件保持纯 ASCII 并注明原因：**wscript 按 ANSI 读 .vbs，UTF-8 写入的中文路径会变乱码**（实测踩坑：wscript 弹错误框、pythonw 不启动）
- **MiMo 槽改为纯会话指示**：需求方明确「不要显示用量和相关的信息，确保用的时候有呼吸灯就行」——环只画暗色轨道（不画额度弧）、环下不写百分比、不弹额度小点，hover 详情卡只报会话状态（忙 / 等待 / 空闲）。图标与呼吸灯（忙=白色 2.4s 呼吸、等你输入=琥珀脉冲）保持不变
- **停掉 MiMo 的用量抓取**：`_do_refresh` 不再拉它、`_refresh_source("mimo")` 改为仅重绘（与 pomo 同）、删掉 10 秒快刷链。好处是不再每 10 秒打一次 401（平台会话 cookie 一天就过期）
- **用量代码保留不删**（`fetch_mimo_usage` 一整段：官方平台接口 + 本机账本 + 官方基线），与 GLM 停用同一种「留着等要用」的做法；`config.json` 的 `mimo` 段同样不再被读取

### v1.44
- **兜底态在界面上自证**：配了官方端点却回落到「基线 + 本机账本」时，hover 详情卡第一行直接写 **`cookie 过期`**（替代「预算 11.0B」），一眼看出当前不是官方真值。判据不加新状态——远端成功时 `baseline_used` 为空、失败回落才带上基线值，`配了 url 且 baseline_used 非空` 即可判定。顺带发现 `root.tooltip_text` 只写不读（v1.x 一直没渲染），所以提示必须放在看得见的详情卡上

### v1.43
- **接通官方用量接口（决定性一步）**：`GET platform.xiaomimimo.com/api/v1/tokenPlan/usage` + 平台会话 cookie（`api-platform_serviceToken` 等，`config.json` 的 `mimo.token` + `auth: cookie`）。此前试过的 `tp-` key、`sk-` key、`mimo-server-cn/api/user/usage` 全部不通——平台 key 只授权 `/v1/models` 与对话，账号级接口只认小米会话；而**平台控制台自己的 `/api/v1/*` 认 `api-platform_*` cookie**
- 新增 `_mimo_quota_items()`：响应是 `data.usage.items = [{name, used, limit, percent}]`，按 `plan_*` 优先取 `used` / `limit` 现算剩余（`percent` 是两位小数取整值，不信它）；`month_*` 项给详情卡副行。官方真值 10 秒一刷，实测已用 1,250,057,051 → 1,299,299,491 分钟级递增，与控制台逐位一致
- **修远端解析里潜伏的 NameError**：代码写的是小写 `_mimo_REMAIN_KEYS`，定义是大写 `_MIMO_REMAIN_KEYS`——因为一直没配过远端 url，这条分支从没跑过，错误一直没炸出来
- **月额度不再被兜底冲掉**：扁平字段兜底原本无条件 `monthly = _mimo_find(...)`，会把 items 算好的月额度覆盖成 `None`；改成找到才写回
- 详情卡文案：有 `budget` 时显示「预算 11.0B」而不是与大数字重复的「月额度 88%」
- 基线 + 本机账本降级为**兜底**（cookie 过期自动接管）；已知边界不变：本机账本只覆盖官方口径约 15%

### v1.42
- **修 MiMo 读数严重滞后**：账本查询用了 `mode=ro&immutable=1`——该参数的语义是「文件不可变，忽略锁与 **WAL**」，于是整个跳过 `mimocode.db-wal`，只读主库的旧快照；而主库几十分钟才 checkpoint 一次（实测主库 mtime 落后 45 分钟）。同刻对比：`immutable` 读到的最新记录距今 **250s**、账本少算 **462,375 token**，`mode=ro` 是 **106s**。改为优先 `mode=ro`（看得见 WAL 的最新写入），WAL 打不开（没有 `-shm` / 库被非 WAL 方式持有）才退回 `immutable` 兜底
- **MiMo 呼吸灯接上了**（此前从未工作）：会话闲忙靠 `_activity_watchers()` 给信号，而 v1.35 加 MiMo 槽位时没给它加 watcher，`activity.get("mimo")` 恒为 `None`，v1.33 那套柔光呼吸灯从没画过。现补上：信号取 `mimocode.db` 主库 + `-wal` 的 mtime（`_newest_mtime` 新增**单个文件目标**支持 + `endswith` 多后缀），进程关键字 `xiaomi mimo`；忙 / 阻塞语义与其它源一致（90s / 15min）。实测环带亮度 80.1 → 73.0 → 66.4 → 83.6 周期起伏（2.4s 正弦），截图见峰值柔光与谷值裸环
- 会话结束 toast 对 MiMo **抑制**：MiMo Desktop 自己就弹「任务完成」（设置里的 `taskNotifications.completion`），每轮对话结束再弹一条是重复；呼吸灯与刷新节奏不受影响

### v1.41
- **MiMo 快刷到 10 秒**：本机账本是纯本地 sqlite（约 600 行、毫秒级），没有网络也没有配额成本，却跟着 5 分钟的全源周期走，已用量看起来「不更新」。新增 `MIMO_FAST_INTERVAL = 10` 的独立 `after` 链（`_mimo_fast_tick`，自愈守护同 `_poll_hover`），只在**本机账本模式**下启用、`schedule=False` 不并入全局刷新链；配了远端端点就交回全源周期，不空发网络请求。实测 70 秒内 `ui_state.json` 被重写（5 分钟链那次还没到）
- **MiMo 环下百分比改一位小数**：总额度 11B，涨 1% 要 1.1 亿 token ≈ 20 小时，整数 `94%` 长期不动，等于「没有动态」。改显 `93.7%`（一位小数 ≈ 1100 万 token 一格）+ 详情卡大数字同步；宽度顶到胶囊内侧（`100.0%` 六字符）自动回退整数，Kimi/Codex/番茄仍是整数
- 数据本身此前其实一直在更新（基线 664.75M → 687.5M，本机增量 23M），只是 5 分钟一轮 + 整数取整把它遮住了

### v1.40
- **GLM 源暂时停用**：key 失效后接口恒回 `Authentication Failed`，连续 3 轮就摘牌、重启又挂回来，日志被刷满，而使用者暂时不用 GLM。新增 `DISABLED_SOURCES = ("glm",)`——**一处开关同时关掉状态轨槽位、周期刷新与闲忙通知**（停用 ≠ 故障摘牌：摘牌仍会周期探测、成功一次就复活并刷日志，停用是彻底不碰）。状态轨由五槽回四槽（Kimi / Codex / MiMo / 番茄，`WIDGET_H` 312 → 252，仍由 `SLOT_LAYOUT` 单一派生）。**fetch、图标、详情卡、告警代码全部保留**，删掉元组里的 `"glm"` 即恢复；README 的「API 配置来源」加了停用说明

### v1.39
- **MiMo 改成「官方基线 + 本机增量」，环终于和官网对上**：v1.37 只用本机账本，官网显示 `664,754,691 / 11,000,000,000 已用 6.0%`（剩 94%）时环却是 100%。两处差距——① 口径少了 `cache.read`（旧口径本机 4.2M，含缓存读才 109.5M，量纲差到 150 倍）；② 本机账本只覆盖「装机之后、这台机器」，官网是整个套餐周期 + 所有设备。现改为 `已用 = 官方基线 + (本机装机以来 − 基线时刻本机值)`，`baseline_used` / `baseline_local` / `baseline_at` 由使用者从官网抄一次写进 `config.json`，起点与增量都是真值
- **口径补上缓存读**：`input+output+reasoning+cache.read+cache.write`（引擎的 `total`），与官方量纲一致；tooltip 文案按是否套了基线分别写「套餐已用（官网基线 + 本机增量）」/「本机本月已用（未套基线）」
- **配基线后改用「装机以来」而非自然月窗口**：官网套餐是「11-12 到期」这种 13 号对 12 号的滚动周期，按自然月切会让基线在月初失效、已用量凭空掉回基线
- 实测：基线 `664,754,691` 写入后环显示 **94%**，与官网「已使用 6.0%」一致（已验真）

### v1.38
- **token 缩写补 B 档**：`_fmt_tokens` 增加十亿档（`11000000000 → 11.0B`）——Token Plan 的月预算是十亿级，只有 M 档会显示成「预算 11000.0M」，详情卡右列 ~74px 根本放不下
- **写清本机账本的覆盖边界**：`mimocode.db` 是 MiMo Desktop 安装当天才建的，安装前、以及别的设备上的消耗记不进来——「已用」是下界、剩余是上界，总额度大时环会长期贴 100%，要看的是 hover 里的已用绝对值（功能小节已补这条说明）
- 本机账本 + `mimo.budget` 组合现已实测跑通：`已用 3.5M / 预算 11.0B → 环 100%`，读数落盘 `ui_state.json` 的 `readings.mimo`

### v1.37
- **MiMo 改读本机账本（默认零配置）**：官方额度接口走不通——Token Plan 网关 50 多个候选路径全 404，账号级 `/api/user/usage` 只认小米账号会话 cookie（MiMo Desktop 运行时那份库被独占锁死）。改为只读打开 `~/.local/share/mimocode/mimocode.db`，按 assistant 消息的 `tokens.{input,output,reasoning}` 统计**本机本月已消耗**（`input+output+reasoning`，不含 `cache.read`；provider 只取 `mimo-desktop` / `xiaomi*`），hover 与详情卡如实显示「已用 2.9M」这类事实读数
- **预算可配**：`config.json` 的 `mimo.budget`（月度 token 预算）是套餐总量——唯一没有公开接口可查的数字，只有使用者知道。配了环就画 `(预算 − 已用) / 预算`，没配就保持虚线空环，**绝不拿猜的分母算百分比**；`mimo.url` 降级为可选远端端点，配了优先于本机账本
- 远端端点解析逻辑与安全策略不变（字段名浅查找兼容 `percent` / `usedRatio` / `remaining`，仅 https + 私网 IP 阻断 + 禁重定向 + 64KB 上限）

### v1.36
- **MiMo 未配置不再摘牌**：v1.35 把「`config.json` 里没有 `mimo` 段」当成抓取失败去计数，连续 3 轮后整个槽位被摘掉——刚加进去的 MiMo 图标反而永远看不见（日志里那句 `mimo 连续 3 次抓取无响应` 就是这个）。改为**未配置时保持挂载**（灰色虚线空环 + `--`，hover 详情写明原因），只有**配了端点却拉不到**才计入无响应、3 轮后摘牌；已在摘牌态的会在下一轮刷新自动挂回

### v1.35
- **新增 MiMo 第 5 槽**：番茄钟之前插入 MiMo 用量槽位，橙色圆环显示**套餐剩余比例**（剩余递减，与全卡一致），下方百分比、hover 详情（套餐名 / 月额度 + 重置倒计时）、点槽单刷、429 退避、告警带、跨启动保留读数全部对齐既有三源；槽距与总高仍由 `SLOT_LAYOUT` 单一派生（44×252 → 44×312 五槽）
- **MiMo 图标**：橙色圆盘 + 白色「对话气泡 + 四角火花」剪影——气泡尾巴刻意做宽做短，12px 下不会读成一面旗；与 GLM 晶体 / Kimi 星芒 / Codex ❯_ 同属高对比简洁剪影，火花与气泡之间留 0.3×半径缺口，缩图后仍读得出是两个元素。盘色取小米橙 `#FF6900` 并深一档压底盘，避开额度告警橙的相似度
- **用量端点可配置**：MiMo 侧没有「装好即可读」的额度接口（Token Plan 网关只有 `/v1/models`，账号级 `/user/usage` 要小米账号会话 cookie，MiMo Desktop 运行时该库被独占锁住），改由 `config.json` 的 `mimo` 段提供 url/token/auth，字段名浅查找兼容 `percent` / `usedRatio` / `remaining` 等常见写法；未配置走虚线空环，不伪造读数
- `setup_config.py` 改为只覆盖 `base_url` / `token` 两个字段，重跑不再抹掉 `config.json` 里手工加的 `mimo` 段
- 顺带补记：GLM 用量接口 HTTP 200 但业务层失败（如 key 过期）时打印 `msg` 留痕，不再只返回静默 None（此前排查时日志一片空白）

### v1.34
- **源无响应自动摘牌**：连续 `DEAD_AFTER=3` 轮抓取失败的源整体移出状态轨（窗口高度随可见槽数收缩、竖直中心保持不变），周期刷新仍照常探测，任一源恢复成功一次即自动挂回；点击槽位刷新、hover 详情、告警带对摘牌态同样生效

### v1.33
- **会话闲忙改呼吸灯**：busy 态弃用环内细弧旋转，改为整环冷白柔光以 2.4s 周期正弦呼吸（待机指示灯观感，环芯亮度与光晕强度同步起伏）；blocked 琥珀脉冲同样走柔光管线；动画帧率 200/500ms → 100/120ms 保证呼吸平滑，相位取墙钟帧率无关
- **额度环去端点（彗星画法）**：进度弧不再画前后两个圆头端点——尾部 smoothstep alpha 渐隐融入暗色轨道，头部收成一颗向白提亮的发光核心，接近满环时整圈无缝闭合成完整圆环
- **柔光质感对齐参考图**：每枚状态环改为「宽柔光 halo + 近距辉光 + 清晰环芯」三层合成（环层两级高斯模糊后垫底），任意壁纸下都有柔和发光轮廓；无数据虚线环、额度告警小点语义不变（预览见 `docs/v133-breathing-preview.png`）

### v1.32
- **详情卡弹出动画重做**：弃用从屏幕右侧滑入，改为 macOS popover 式——从被悬停槽位的圆环位置以 0.82→1.0 缩放 + 淡入直接弹出（锚定槽位中心、贴轨一侧边缘，约 110ms ease-out；与停靠侧无关，左/右停靠均自然），切换槽位同样从新槽位弹出
- **右键菜单重做为自绘 macOS 风**：弃用系统 tk.Menu，改用与详情卡同管线的 PIL + 分层窗口自绘——圆角暗色卡片 + 发丝描边 + 顶部内高光 + 高斯柔和投影，悬停项苹果蓝圆角高亮条，思源黑体；开关项文案随状态切换（保持展开⇄恢复隐藏、显示时刻⇄显示倒计时）；弹出于插件与详情卡外侧（水平错开不遮挡二者）、垂直方向夹取在屏幕可见区内；悬停/点击/Escape/焦点外点击关闭全套交互（预览见 `docs/menu-preview.png`）
- **详情卡钉住与 hover 共存修复**：v1.31 引入的钉住在启用后 hover 其他槽位不再弹出详情，现改为 hover 新槽位时钉住自动让位、详情卡切换过去，不挡正常浏览
- 修复右键菜单「一闪就关」：菜单在右键按下瞬间弹出，而点击外关闭兜底（物理按键轮询）在右键仍按住时就判定「菜单外按下」把菜单关掉——改为先检测到一次按键全松开后才武装外关判定，之后的按下才算一次新点击

### v1.31
- **会话闲忙可视化（借鉴 Codenotch）**：后台线程每 2 秒扫描本机 CLI 会话文件信号（GLM 看 `~/.claude/projects/**/*.jsonl`、Kimi 看 `~/.kimi-code/server/events/session_*.jsonl`、Codex 看各账号 `sessions/**/rollout-*.jsonl`）——90 秒内有写入为**忙**（环内白色细弧旋转），停写 15 分钟内进程仍在为**阻塞等待**（环外琥珀脉冲环），其余空闲；只读 stat 不读文件内容。忙→闲跳变时主轨临时滑出 5 秒 + 系统提示音 + toast（「会话结束 / 在等你输入」）。进程快照走 Toolhelp32 W 版 API，5 秒缓存
- **额度阈值告警**：各源主额度已用跨越 80% / 100% 时推 Windows 通知，每次跨越只提醒一次；用量明显回落（窗口滚动）后自动复位。告警带持久化在 `ui_state.json`
- **点击槽位刷新对应源**（借鉴 Codenotch 点环重拉该 provider）：按下-松开位移 <5px 判定为点击，只重拉该源并重置刷新周期；拖拽行为不变
- **详情卡钉住（Keep open）**：点击展开的详情卡钉住（右上角出现小圆点），不再随鼠标离开收起，再点解除；右键菜单新增「保持展开」开关，开启后状态轨不再自动贴边隐藏
- **重置时间双模式**：右键菜单切换倒计时（`重置 3h05m`）⇄ 时刻（`重置 14:30`，Codex 跨天为 `09-29 09:00`）
- **跨启动保留最后读数**：各源读数成功刷新即落盘 `ui_state.json`（60s 节流），启动即显示上次读数，不再有几分钟空轨道；已过期的 reset_ts 不恢复
- **Codex 多账号**：启动时发现 `~/.codex-<slug>`（带 auth.json）目录，每个账号独立槽位（默认在前、slug 按字母序、位置固定），各自独立 fetch / 告警 / 详情卡（标题 `Codex·slug`）；槽位布局由 `SLOT_LAYOUT` 单一派生，总高随槽数自适应
- **空闲降频 + 429 退避**：全部源无会话活跃时轮询 5→10 分钟，任一源 busy/blocked 即恢复 5 分钟；某源返回 429 时 60s 起步指数退避封顶 15 分钟，退避期内跳过该源
- 修复进程名匹配永远落空的问题：Toolhelp32 缺省解析到 ANSI 版 `Process32First`，宽字符字段读出乱码，显式改用 W 版

### v1.30
- **修复运行期「静默死亡」**：`after` 回调链（hover 轮询 / 番茄钟秒循环）此前在一轮中途抛异常即永久中断——hover、贴边滑出、详情面板全部失灵但拖拽仍可用，且无任何日志；现拆出单轮实现，外层 try/except 记日志 + finally 照常续跑，单轮异常不再拖死整条链
- **日志常开**：stdout/stderr 改由 `_Tee` 同时扇出到原输出与 `dashboard.log`，写入永不抛异常；此前仅在 `sys.stdout is None`（pythonw 无窗口）时接管日志，终端启动场景下管道失效后 `print` 抛 `BrokenPipeError` 还会杀死抓取线程，对应数据源（如 Kimi）永远停在初始值
- **抓取线程兜底**：`_do_refresh` 的拉取线程加异常捕获，fetch 抛错也正常走 `apply(None)` 落地流程，不再静默丢失该轮刷新

### v1.29
- **左右双缘贴边**：贴边隐藏从右缘专属扩展为左/右对称——卡片左/右缘进入所在屏对应竖边 24px 内即视为停靠（两边都够到取更近者），空闲滑入该侧；细边唤出热区、region 裁剪、所在屏判定锚点、hover 详情面板展开方向（左停靠向右展开）全部随停靠侧镜像；跨屏拖动照常生效（边沿按窗口所在屏判定）；停靠侧与位置一并记忆于 `ui_state.json`（旧文件无 `side` 字段按右停靠兼容）
- **细边进度条改水位式**：竖向番茄进度条由顶部锚定（时间越少从底部上缩）改为水位自上而下回落——满格齐顶、随剩余时间下降，落空即到点，方向与「倒计时流逝」直觉一致；口径不变（当前番茄阶段 45/15 分钟归一，非工作时段空轨道）
- 拽着隐藏态细边拖动后松手：就地恢复整卡视觉（此前 6px 细条会悬在屏中间既唤不出也不贴边）；拖拽期间不再触发滑出动画，落点统一由松手决定；松手时就近更新停靠侧

### v1.28
- **新增 Codex（中转 GPT 订阅）第 4 槽**：洋红终端符 ❯_ 图标圆环显示周预算剩余（USD 计价无 5h 窗口，环语义仍为剩余递减）；hover 详情给「周 $已用/$上限 · N天Mh 后预计重置 · 今日 $消耗」，无日限额只以文字标注不折算比例。方案经 Codex/DS/Kimi 三方圆桌评审定稿（纪要见 `docs/codex-slot-roundtable.md`）
- **布局紧凑化**：44×232 → 44×252 四槽（槽距 75→60）；槽位常量合并为单一 `SLOT_SPECS` 派生（此前加槽需同步 5 处）
- **刷新链改每源独立线程**：GLM/Kimi/Codex 各自拉取、各自 `root.after` 落地，任一源一次 10s 超时不再连带推迟其余源 UI 更新（旧实现顺序 fetch）
- **数据健壮性**：tomllib 读 config.toml（供应商名跟顶层 `model_provider` 走不写死）、auth.json key 容错（Bearer 前缀剥离）；SSRF 校验沿用 GLM 策略并加响应体 64KB 上限；周重置推算带合理性校验（窗口起点在未来/已过期均不推算）

### v1.27
- **44px 深色胶囊状态轨**：主轨收窄为上下半圆端帽的近黑色胶囊；GLM、Kimi 与番茄阶段均以「品牌色底盘 + 进度圆环 + 下方剩余百分比」呈现。
- **按项 hover 详情**：悬停图标只显示对应的 168×64 局部详情卡片，切换项目时原卡片直接更新定位，不再展开整条状态轨的汇总面板。
- **边缘质量**：完整状态改为逐像素 alpha 圆弧，并以 4 倍超采样后缩小，移除 Win32 硬区域裁切导致的端帽锯齿；绘制约 2.4ms/帧。

### v1.26
- **窄幅状态轨**：140px 横向胶囊卡改为 56px 三槽轨道；GLM 深蓝晶体、Kimi 绿色星芒和番茄沙漏外圈展示短期额度或当前阶段剩余，悬停详情继续承载精确读数与重置/周/月信息。
- **状态语义**：低额度使用橙/红警示点，不覆盖平台品牌色；Kimi 无数据、真实额度耗尽和番茄非工作状态采用不同图形，避免把空态误报为低额度。
- **渲染负载**：删除主卡内不再呈现的重置进度动画和长周期数值缓动，主轨只平滑更新两类短期额度。

### v1.25
- **上段改版为 macOS 用量监控式横向胶囊条**：弃用 v1.21 的「TOKEN 竖排 + GLM/KIMI 各三根竖条」三列布局，改为每个平台一组标题 + 三行「左标签（5h / 重置 / 周、月）+ 右数值 + 下方横向胶囊进度条」——标签与百分比在条上方、深灰轨道 + 分级色填充，贴参考图样式。卡片 140×192 → 140×232 加高容纳六行，番茄钟下段整体下移。顺带改进：周/月剩余条由恒红改为与 5h 条一致的分级色；重置行新增 `H:MM` 倒计时数字（此前竖条无数字）；删除不再使用的 `_draw_vertical_capsule` / `_draw_column_header`

### v1.24
- **修复贴边隐藏在多屏环境下的两处越界**：① 细边唤出热区右界越出屏缘 8px 落在邻屏左缘上，鼠标在邻屏左缘移动就把卡片拽出再缩回，表现为卡片在两屏间反复弹跳——热区收紧为严格在本屏内（`px < sw`，屏缘内侧 16px 仍可正常唤出）；② 隐藏态漏撤 DWM 圆角偏好，DWM 按窗口矩形（身体伸在邻屏上）描出一圈整卡轮廓线——细边模式切换时同时改 DONOTROUND，邻屏彻底干净，严格只在本屏边缘显示一条竖向番茄进度条

### v1.23
- 多屏贴边修复：所在屏按可见锚点判定 + 停靠位置记忆（`ui_state.json`）；隐藏改原地缩边（region 裁窄 + 关 Acrylic，邻屏无残影）；悬空带计入热区消除贴边弹跳；DWM 圆角偏好让毛玻璃底真正圆角

### v1.22
- **苹果风改版 · 材质**：Win11 Acrylic 真毛玻璃背景（`SetWindowCompositionAttribute` + 暗色 tint），替代 PIL 自绘卡片底；圆角改用 `SetWindowRgn` 裁剪 12px（`DWMWA_WINDOW_CORNER_PREFERENCE` 与分层窗口渲染冲突会致窗口不可见，故弃用）；发丝描边与顶部内高光保留；API 不可用的老系统自动回退 PIL 自绘卡片
- **苹果风改版 · 动效**：用量数字/进度条刷新后 30fps 指数缓动到新值（`_set_targets` / `_animate_tick`，收敛即停零开销）；番茄钟阶段切换闪烁改为 6 秒 3 次正弦调光；抓取结果改由 `_apply_usage` 在 UI 线程统一应用，顺带消除后台线程直改状态的隐患
- **苹果风改版 · 交互**：贴边自动隐藏——停靠右缘且空闲 1.2 秒滑出屏幕只留 6px 微光细边（`_create_strip_image` 竖向光条提示位置），指针触及右缘滑回，启动 5 秒宽限；hover 0.4 秒从卡片左缘滑出 Acrylic 详情面板（`create_detail_image`，精确百分比 / 重置时刻 / 番茄钟 / 上次刷新），指针离开收回；拖拽时自动收起面板且不触发隐藏
- **分层窗口渲染顺序约束**：Acrylic / SetWindowRgn 必须在首次 `UpdateLayeredWindow` 之后应用，否则渲染通道不生效、窗口整体不可见（主卡片与详情面板共用此顺序）
- 排版微调：列顶数字 11→12px；详情面板中文走中文字体（Segoe 无 CJK 字形）
- **修复番茄钟进度条与剩余时间不符**：时段尾截断段（11:00–11:30 / 17:30–18:00 的 30 分钟收尾段）进度按截断后时长归一，导致「剩 24 分钟却显示 82%」；改为始终按标准阶段时长（45/15 分钟）归一，进度条读数与倒计时严格同比例，截断段从 67% 起步
- **贴边细边升级为竖向番茄进度条**：隐藏后露出的 6px 细边显示当前阶段剩余比例——顶部锚定向下流干、到底为空，颜色按剩余比例分级（>50% 绿 / 20–50% 黄 / <20% 红），收起状态也能一眼看出还能撑多久
- **渲染性能**：`_update_layered_window` 的 premultiply 由 Python 逐字节循环改为 `ImageChops.multiply`（C 层逐像素），消除每秒重绘与 30fps 动画时的卡顿
- **中文换思源黑体**：`ZH_FONT` 首选 NotoSansSC-VF（思源黑体可变字体，wght=700；`_load_font` 新增 weight 参数支持可变字体轴），缺失时回退微软雅黑/黑体；数字保留 Segoe UI 等宽步进

### v1.21
- **上段重排为三列双平台布局**：第一列竖排「TOKEN」标识（竖发丝线分组）；第二列「GLM」三条竖向进度条（短期剩余 / 5h 重置倒计时 / 周剩余，原三条横条全部竖向化）；第三列「KIMI」三条竖向进度条（短期剩余 / 5h 重置倒计时 / 月额度剩余）。列顶各带短期剩余小数字（无数据显示「--」）。卡片 84→140px 加宽，番茄钟下段不变
- **新增 Kimi 用量源**：读 Kimi Code CLI 本地 daemon（`~/.kimi-code/server/instances/*.json` 动态端口按心跳取最新 + `server.token` 鉴权），请求 `/api/v1/oauth/usage` 解析 `limit5h` 与 `monthTotal` 的 `usedRatio/resetAt`；实测该账号无 `limit7d`（周窗口），长周期额度按月度显示。daemon 未跑时保持空轨道不伪造读数
- **修复网络读取超时未捕获**：`urlopen` 只把连接阶段超时包成 `URLError`，读响应阶段的裸 `TimeoutError` 不在捕获列表，网络抖动会让刷新线程带 traceback 崩一轮；两处 fetch 补 `OSError` 兜底
- 通用化重置倒计时逻辑（`_reset_frac` / `_reset_pulse`），GLM 与 Kimi 黄竖条共享整分心跳与满刻度校准

### v1.20
- **黄条整分心跳脉冲**：5h 满刻度摊在 56px 条宽上每分钟只收缩约 0.2px（5 分钟才挪 1 像素），窗口重置倒计时条视觉上"不走字"。新增 `_quota_pulse()`——每分钟第 0 秒达峰、6 秒内线性衰减，黄条填充色向白混合（峰值 60%）后渐回，借每秒重画帧形成整分心跳，用颜色节律代替不可见的位移。无 `nextResetTime`（空轨道）与番茄钟闪烁（dim）期间不脉冲。

### v1.19
- **短期与周额度分离**：主 `TOKEN` 数字与黄色重置条只读取 `TOKENS_LIMIT unit=3` 的 5 小时窗口；此前按 `nextResetTime` 选择时，短期窗口缺少重置时间会误选周窗口，造成主数值显示周额度剩余。短期响应不含 `nextResetTime` 时，黄色条保持空轨道而不伪造倒计时。周窗口（`unit=6`）改由右缘红色竖条展示剩余比例，额度下降时从上向下收缩；tooltip 同时给出两种额度的明确文字。

### v1.18
- **番茄钟进度条统一为倒计时语义**：由「已进行比例从空涨满」改为「剩余比例从满缩空」，与倒计时数字同向递减，也与 Token 剩余条、窗口重置条的全卡「剩余递减」语义统一；阶段开始满格、归零切换下一阶段（`_pomo_state` 的 `progress` 字段相应改为剩余比例）

### v1.17
- **新增短期额度窗口重置倒计时进度条**：Token 剩余胶囊条正下方加 3px 细条，显示最先重置的 TOKENS_LIMIT 窗口距重置（额度回满）的剩余比例——黄色（iOS systemYellow）填充 + 亮白轨道，满=刚重置、空=即将重置，配合剩余量判断「趁重置前冲掉剩余额度 / 等回满再爆量」。满刻度按 5 小时起步，每次拉取用实际跨度动态上调校准；`fetch_usage` 相应返回 `reset_ts`，tooltip 增加「窗口 XhXXm 后重置」
- **用量请求加固（SSRF 防护）**：新增 `_validated_usage_url()`——仅允许 https + 平台白名单域名，DNS 解析后逐 IP 阻断私网/环回/链路本地/保留地址；禁用 HTTP 重定向跟随（`_NoRedirect`）；拉取失败时保持上次读数不再误显满电

### v1.16
- **番茄钟锚定工作作息表**：由「任意时刻启动的自由 50/10 循环」改为按工作日 9:00–11:30、13:30–18:00 两个时段跑 45 分钟工作 + 15 分钟休息；状态每秒从墙钟推导（`_pomo_state()`），启动即对位、睡眠恢复不漂移。时段尾自然截断成 30 分钟收尾工作段，倒计时归零恰落在午休/下班边界
- **节假日/调休自适应**：新增 `chinese-calendar` 依赖，`_is_workday()` 判定法定节假日与周末补班（每年国务院安排），补班周六/日照常计时，假期显示「假日」；缺库或数据超范围退回周一~周五
- **时段外状态**：显示「待机（9:00 前）/ 午休（11:30–13:30）/ 下班（18:00 后）/ 假日」+ 下次开工时刻；开工、午休、下班、阶段切换均弹通知并闪烁；非工作时段阶段点用 iOS systemGray
- 通知文案随新节奏更新（45/15、上/下午开工、午休/下班）

### v1.15
- **API 配置与 ZCode 保持一致并自动跟随**：配置读取最高优先级为 ZCode 来源——`~/.zcode/cli/config.json` 的 `model.providerId` 定位当前供应商，`~/.zcode/v2/config.json` 的 `provider[<id>].options` 取 `apiKey` / `baseURL`。每次刷新（5 分钟）现读文件，ZCode 里换 key / 换供应商后无需任何手动同步。活动供应商无可用 key（如 OAuth 类套餐）时自动改用任一已启用且带 key 的供应商；ZCode 配置缺失时依次落回项目 `config.json` > 环境变量 > `~/.claude/settings.json`（v1.9 层级整体后移一位）。`setup_config.py` 同步更新为固化 ZCode 当前配置作兜底。

### v1.14
- **视觉层级微调**：`TOKEN` 标签由 10px 提升为 14px 粗体，与「工作 / 休息」阶段词同级；字距收窄为 1px，保留窄卡片的左右留白
- **进度条统一**：番茄钟进度条由 3px 加粗至 5px，与 Token 胶囊进度条使用相同的视觉厚度
- **低余量告警完整性**：Token 低于 15% 时，`%` 单位随数字使用系统红，避免单位保留白色而削弱告警语义

### v1.13
- **竖版 Apple 风格重设计（与 cc cli 研讨定稿）**：悬浮窗从 121×73 横条改为 **84×192 竖版卡片**，默认停靠屏幕右缘（悬空 8px、竖直居中），不再是顶部横条
- **配色升级为 iOS 暗色系统色**：卡片 `#1C1C1E` @75% 半透明 + 1px 白色发丝描边 + 顶部内高光（伪玻璃质感）；Token 分级色改为绿 `#30D158`（≥40%）/ 橙 `#FF9F0A`（15-40%）/ 红 `#FF453A`（<15%，大数字同步染红）
- **版式重排**：上段「TOKEN」粗体字距标签（10px Segoe UI Bold）+ 26px Segoe UI Semibold 大数字（`%` 缩小上标）+ 5px 胶囊进度条；发丝分隔线（两端内缩）；下段阶段圆点（工作=专注紫 `#BF5AF2` / 休息=teal `#64D2FF`，刻意避开电量三色）+ 粗体阶段词（14px 微软雅黑粗体）+ 20px 等宽倒计时 + 3px 细进度条（随秒缩减）
- **数字细节**：倒计时逐字符等宽步进绘制（伪 tabular，秒针跳动零抖动），冒号每秒呼吸（alpha 255↔150）
- 抗锯齿改为 3 倍超采样（252×576 画布 → LANCZOS 缩小）

### v1.12
- **用量 API 调用方式对齐 cc cli**：`fetch_usage` 的 base_domain 提取从 `base_url.split("/api/anthropic")` 改为标准 `urlparse`（取 `scheme://host`），与 glm-plan-usage 插件 `query-usage.mjs` 的 `new URL()` 等价，不再依赖 URL 必须含 `/api/anthropic` 子串；新增已知平台校验（`api.z.ai` / `open.bigmodel.cn` / `dev.bigmodel.cn`），未识别域名直接跳过请求并记录，不再发出注定失败的调用；请求头 `Accept-Language` 由 `zh-CN,zh` 改为 `en-US,en`。端点（`/api/monitor/usage/quota/limit`）与认证方式（裸 token）不变，解析逻辑（取 `TOKENS_LIMIT` 中 `nextResetTime` 最小的短期窗口）不变。

### v1.11
- **修复 `setup_config.py` 无法刷新 token 的问题**：此前 `read_raw_config` 优先读取项目 `config.json`，导致 `config.json` 已存在时重跑 `setup_config.py` 只会把旧 token 读出再写回、永远同步不到 `~/.claude/settings.json` 的新值（v1.9 引入该配置层级时的副作用）。为 `read_raw_config` 新增 `skip_local_config` 参数（默认 `False`，仪表盘运行时的 `load_config` 行为不变、仍优先读 `config.json`），`setup_config.py` 调用时传 `True`，强制从「环境变量 → `~/.claude/settings.json`」读取后写入 `config.json`。今后换 token 直接重跑 `setup_config.py` 即可，无需手动编辑或删除 `config.json`。

### v1.10
- **运行日志落盘便于故障定位**：pythonw（任务计划程序 / 开机自启）无控制台环境下，原先把 `sys.stdout/stderr` 重定向到 `os.devnull`，运行期错误无处可查；改为写入项目内 `dashboard.log`（append），API 错误与未捕获异常的 traceback 均会落盘。`dashboard.log` 已加入 `.gitignore`，不会上传。

### v1.9
- **彻底脱离 Claude Code 独立运行**：新增项目本地 `config.json`，配置读取优先级改为 `config.json > 环境变量 > ~/.claude/settings.json`；提供 `setup_config.py` 一键把当前配置固化进项目，卸载 cc 或更换其配置均不影响仪表盘
- **补齐开机自启**：右键菜单新增「开机自启（点击切换）」，写入 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 注册表项，登录后用 `pythonw` 无窗口自动启动（v1.4 仅修复了被自启调用时的 stdout 崩溃，并未真正实现注册自启，本次补全）

### v1.8
- **修复 Python 3.13 升级后悬浮窗不可见的问题**：Python 3.13 自带的新版 Tk 中，`Tk().winfo_id()` 返回的是 `TkChild` 子窗口句柄，而非真正的顶层窗口句柄，导致 Win32 分层窗口（`WS_EX_LAYERED` + `UpdateLayeredWindow`）渲染失效、悬浮窗全透明不可见（进程仍在后台静默运行）。新增 `_toplevel_hwnd()` 沿 `GetParent` 上溯到真正的顶层窗口句柄后再渲染，兼容新旧 Tk 版本

### v1.7
- **番茄钟时长调整**：工作时长由 45 分钟延长至 50 分钟，休息时长由 5 分钟延长至 10 分钟（每个周期合计 1 小时），同步更新阶段切换通知文案

### v1.6
- **修复内存 / GDI 泄漏**：字体对象改为按字号缓存（`_FONT_CACHE` + `_load_font`），修复每秒重复 `ImageFont.truetype` 加载导致 GDI 字体对象阶梯式增长、长时间运行内存膨胀的问题
- **默认位置调整**：悬浮窗默认位置从屏幕右下角改为屏幕1 顶部水平居中（`x=(屏宽-窗口宽)//2`、`y=10`）

### v1.5
- **集成番茄工作闹钟**：悬浮窗改为上下双行布局，上行电池图标 + Token 剩余百分比，下行番茄钟倒计时（45 分钟工作 ↔ 5 分钟休息自动循环）
- 倒计时改用 `root.after` 每秒驱动（替代阻塞式 `time.sleep`），事件循环不再卡顿
- 阶段结束时弹出 Windows 通知，倒计时区域闪烁变色
- **通知美化**：改用 winotify（WinRT toast）+ 注册表注册应用 AUMID，通知显示番茄图标与应用名「GLM 仪表盘」，解决默认 PowerShell 图标问题
- 新增 `tomato.ico` / `tomato.png` 番茄图标资源；`requirements.txt` 新增 `winotify`

### v1.4
- 电池图标尺寸调整：长度（水平）加长 50%、宽度（垂直）加宽 10%，百分比文字保持居中
- 新增开机自启动支持：修复 `pythonw` 在无控制台环境（任务计划程序 / 开机自启）下 `sys.stdout` 为 `None` 导致 `print` 崩溃的问题，输出重定向至 `os.devnull`

### v1.3
- 使用 Win32 分层窗口（`UpdateLayeredWindow`）替代 `transparentcolor` 方案，实现真正的逐像素 Alpha 透明
- 圆角背景现在具有平滑的抗锯齿边缘，不再有毛边或倒角
- 背景卡片圆角半径增大（radius=30），外观更圆润
- 调整整体透明度为 92% 不透明度，背景更扎实

### v1.2
- 百分比文字嵌入电池图标内部，取代原有的右侧文字布局
- 电池图标上下左右居中于背景卡片
- 背景卡片高度增加 30%、宽度缩小 20%，整体比例更紧凑
- 整体放大 20%，提升可读性
- 百分比文字使用加粗字体（Arial Bold）

### v1.1
- 使用 `pythonw` 替代 `python` 启动脚本，隐藏 CMD 黑窗口

### v1.0
- 初始版本：GLM 套餐用量悬浮小组件
