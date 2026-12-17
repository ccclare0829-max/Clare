# 后端拆分检查记录

实验分支 refactor/legacy-pages-switch。AION_SERVE_LEGACY_PAGES=0 仅控制 main.py 中的旧网页及两处静态挂载。它不会停止后台工作，也不保证其他路由没有页面。

| 入口 | 观察到的行为 | 迁移时的处理建议 |
|---|---|---|
| main.py lifespan 初始化 | init_db 还调用多个业务模块，随后有图片迁移、音频归档、历史点歌补录和记忆胶囊迁移 | 使用副本测试，保留原库和原素材 |
| _auto_digest_loop | 每 30 分钟检查最近活动，满足空闲条件才执行 auto_digest | 外接记忆前核对写入归属 |
| memory_compression_scheduler、persona_evolution | 创建日历压缩和人设演化任务，演化另受世界书设置控制 | 分开控制，停用时同步处理退出清理 |
| routes/chat.py | 多处 instant_digest 与 recall_memories | 统一请求内的记忆提供方，禁止重复注入 |
| schedule.py | 同一调度器处理到期日程与主动陪伴，还会调用 recall_memories | 保留普通闹铃，单独验证主动消息的领取、召回和发送 |
| autonomy、board_patrol、post_sentinel、kitchen_sentinel | 生命周期启动对应管理器，启动不等于实际调用模型 | 分别核对设置和触发条件 |
| cam、activity | 摄像头按 monitor_enabled 决定是否启动监控，两个 PC 跟踪器都会尝试启动 | 无设备环境跳过硬件初始化，保留手动接入选择 |
| HA、微信、更新任务 | 生命周期启动监听、分发、运行时和更新任务 | 联调前禁用外部副作用 |
| SecurityAccessMiddleware、security_access_service | 访问控制和广播服务 | 保留鉴权，不能随设备或后台任务一并关闭 |

## 隔离测试

在 aion-chat 下安装 fastapi、httpx、aiosqlite 后运行 python test_schedule_isolated.py。使用实际日程路由、存储和历史模块，临时 SQLite 文件与进程内 HTTP。替换数据库连接入口、来源显示和广播，读取建表 SQL 与主用户筛选条件，未启动 main、真实推送或调度器。测试覆盖空内容、重复提交、修改后重新读取、取消、历史与已结束项目。此测试无法证明原服务整体可以在 Linux 独立启动。

下一步将后台任务按用途配置，分别测试正常启动、部分禁用和启动失败后的资源释放。检查数据库初始化的跨模块依赖后再删除模块。
