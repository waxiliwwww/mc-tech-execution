# 项目开工与进展

- 开始或恢复本项目工作时，先核对 Git 提交与本地修改，再读 [合同功能与代码工具进展](docs/project-progress.html) 中相关 RF 项；[开发计划](docs/验收导向开发计划.md) 提供安排和历史背景。
- 进展用同一张直接展开的表对应合同中文功能、中文操作与实际代码名、输入输出、合同开发及验收期限、已测范围、证据和缺口；例题提到操作时使用中文名加代码名。区分代码存在、历史已测、本轮实跑、目标环境联调与正式验收；不以接口或测试数量计算合同完成率。
- 固定模板/官方例题生成不能顶替合同的微调模型输入生成；公开例题不能顶替指定基准，辅助操作不新增合同功能。
- 本轮实质变化写回该进展入口，保留原失败与历史证据。对外或会议导出的快照用版本后缀，并注明对应实现基线。
- 开发者总览以[MC工具包架构设计](docs/toolkit.html)为入口：总图节点只留职责摘要，复杂核心节点独立展开机制/流程，常见使用场景映射同一模块；接口、格式与源码细节可折叠，关键边界常显。面向使用者的完整操作、结果含义与文件说明集中放[使用手册](docs/toolkit-usage.html)，部署和宿主连接集中放[部署与接入](docs/deployment.html)。当前实现与目标验证（如真实HPC尚待联调）明确区分；总图与子图保持编号和职责一致。依据技术指引核对实现，合同进展另放执行对照；图文与导航变化用tests/manual-browser.mjs检查。

- 模型准备图文以用户自然语言或支持文件为输入，区分宿主组织参数与包内Python生成/接入输入，再说明case_dir交M2；已有用户Python脚本只作可选接入，不放主线。原生XML可直接导入，CLI可直传参数，文件路径不等于上传；保留已知物理条件与能力范围。
- 给用户确认的计划先展示简明目标、主要工作、状态和下一步；接口、源码与测试细账放到链接的实施补充，当前入口为docs/development-plan.html。用户2026-11-04明确要求，作用范围为本项目交付沟通。
- 开发/测试结束检查工作区、构建缓存与产物占用。使用隔离测试目录，清理本任务可再生成临时内容；原输入、核数据、运行时、首次失败和必要验收证据保留。业务记录复用cleanup.sh的预览/关联保护及维护窗口，不用自动删除兜底空间不足，不停止其他会话或用户服务。

- 当前专家试用按自有Linux服务器部署、专家连接准备，清单入口docs/expert-trial.html；本地指MCP服务器计算。目标部署/模型/参考和资源需现场验证，文档不是部署回执，Slurm适配已有受控工程实现，真实HPC仍待目标条件联调。

- 文档按读者任务维护五个稳定主入口：总览、使用手册、部署与接入、架构设计、接口参考。新讨论优先补入对应章节，不为每个追问新增正文页；同一事实只保留一份完整说明，其他位置简述并直达引用。官方清单/独立MCP封装作附录，合同进展、计划和历史实测从docs/project-records.html进入；旧URL/hash保留兼容跳转，不维护两套正文。用户2026-11-05明确反馈的本项目整合约束。

- 交付源码包前必须在源码与文档定稿后重新打包，分别核对归档自洽及包内文件与定稿源码一致，记录提交和归档SHA256；后续改手册不能只推源码而沿用旧包。`verify-package.sh`默认只验证归档自洽，不是当前源码一致性证明。

- 安装/工作区/保留规则统一维护于docs/deployment.html的storage-layout；安装验收复用scripts/check-install.py，不在安装目录外再造脚本和环境。新任务默认cases/名称/，既有相对路径兼容；不提交也保存成果，不创建假作业。缓存关闭沿原传输协议；旧实例与数据只在核对引用后按明确范围整理。

## 价值、必要性与文档可用性

- 新功能或大改前先写“价值假设”：用户问题、现有替代、不做会怎样、核心价值、非目标、成功判据；没有这段不进入实现。
- 每次交付前做“新用户文档测试”：只读文档，能否说清①为什么存在②该走哪条输入路线③每个参数怎么填④怎么验证成功；不能则文档不算完成。
- 进展记录必须回答“这轮改变了用户哪一步”，不能只列工具数量、测试数量或例题通过数。
- 术语分开：“输入生成”指把显式参数编码成OpenMC输入；“物理设计”指决定参数本身；不得混写。
- 用户手册按“初学者/熟手”双路径写：每节先给熟手速查（命令与关键约束），再给第一次用的步骤；精确约束不删，放折叠区或边界，不用简化换准确。
## 测试与能力基线

- 测试不只证明接口能调用；按 `docs/测试与验收说明.md` 的四层检查：契约/单元、集成/旅程、真实/科学、人的可用性。默认统计设置、低统计警告和真实用户闭环属于必测项。
- 断言用户可观察的承诺，不从当前输出倒抄；关键测试要能用旧缺陷/错误实现证明会变红。skip 不计通过，真实用例未启用时只能写“未验证”。
- 发布前运行 `MC_TEST_OPENMC_CONFIG="$PWD/config/openmc.local.json" MC_TEST_CAD_CONFIG="$PWD/config/openmc.local.json" ./verify.sh --release`；关键真实用例被跳过或缺失时脚本直接失败。普通 `./verify.sh` 不冒充发布验收。
- 能力基线在 `config/capability-baseline.json`，由 `tests/test_capability_baseline_contract.py` 校验。新增硬拒绝、白名单、必填项或删除旧格式时，必须登记能力、影响、override/迁移/用户决定；兜底修复不能悄悄收窄合法输入。
- 实现者自测不是独立验收；关键路径由非实现者按用户旅程复测，并写明版本、环境、真实/模拟、skip 与未证明边界。

| 规则 | 由什么拦住 |
|---|---|
| 个人配置安装自动沿用、读写同源，本机/HTTP改目录后保留原任务；不加工具、确认或拦截 | `tests/test_personal_config.py`、`tests/test_personal_config_startup.py`、`tests/test_local_install.py`；真实MCP入口与受控作业，真实HPC另验 |
| 本机/HTTP启动沿同一保存工作区找回原任务，显式覆盖优先、旧默认保留；安装位置/复用不动，无新确认或拦截 | `tests/test_workspace_startup.py`：真实两个入口及重连、原记录/日志和输入指纹；旧源码同旅程负对照 |
| 集群先查材料/站点、队列按需查，原任务列表不冒充实时；断线沿原回执、到期无重投/取消，资源不默默忽略 | `tests/test_slurm_context.py` + `tests/test_slurm_client.py` + `tests/test_slurm_mcp.py`；真实MCP与受控丢回复，真实HPC/Agent行为分别取证 |
| 正常setup默认准备cadquery/cad_to_dagmc，显式跳过和旧标志兼容；MCP普通启动不安装 | `tests/test_local_install.py` 的实际Shell分派反例 + `tests/test_install_cad.py`；新装/复用默认、skip及旧with-cad六组合，旧默认必须变红 |
| 可选执行说明须核对当前条件与复制快照，过期不得启动；原提交兼容，回执不冒充人工同意 | `tests/test_execution_preview.py` + `tests/test_execution_preview_real.py` |
| 关键测试须有真实执行记录与成功终态，名字出现在正文不算执行 | `tests/test_release_evidence_gate.py` + `scripts/check-release-evidence.py` |
| 选择参数须适用，已发现error不得在提交/扫描/修复重算消失，正常日志不得误报 | `tests/test_mesh_selection.py` + `tests/test_semantic_submission.py` + `tests/test_submission_semantic_real.py` + `tests/test_diagnostic_attribution.py` |
| 复测不复用旧服务；版本/完整工具定义不符不得执行；正常/失败/超时/中断清理自有进程 | `scripts/test-mcp.sh` → `scripts/mcp_test_session.py` + `tests/test_mcp_test_session.py`；真实MCP会话复用check_discovery |
| 关键真实用例不得被 skip 后冒充通过 | `verify.sh --release` → `scripts/check-release-evidence.py` |
| 独立安装入口须自行定位随包模块，不能依赖调用者或测试父进程的导入路径 | `test_install_cad.CadInstallPublication.test_standalone_installer_resolves_personal_configuration_without_parent_imports` 的隔离 Python 进程 |
| 不得悄悄收窄能力 | `tests/test_capability_baseline_contract.py` + `config/capability-baseline.json` |
| k 摘要不得在 Combined 非有限或零标准差时改报替代估计器；燃耗值不得混时间步 | `tests/test_keff_summary_fallback.py` |
| 源批次不足时不得把 σ 当工程结论 | `tests/test_statistical_source_gate.py` |
| 导入不得搬运生成的 views | `tests/test_import_generated_views.py` |
| 二维网格读回与默认报告不越界，源码预览按需展开 | `tests/test_mesh_points_2d.py` + `tests/test_selected_report_real.py` + `tests/test_openmc_preview.py` |
| 计分变更后派生/扫描不得丢计分，拒绝时不得改源输入；发布失败须回滚 | `tests/test_tally_workflow_real.py` + `tests/test_workflow_boundaries.py` |
| 完成态状态和读结果使用同一StatePoint与k策略，摘要不得隐藏非有限/零标准差告警 | `tests/test_domain_mcp_real.py` + `tests/test_keff_summary_fallback.py` |
| 科研图的数据、坐标和误差不得被样式更改；下载的JSON/脚本可在包外重画 | `test_plot_reproduction.PlotReproduction` + `test_selected_report_real.SelectedReportReal` + `test_file_transfer_mcp.FileTransferMCP` |
| 结果包交付摘要保留完整服务器路径、原始单位和不确定警告，下载与原文一致，不替宿主声称已取回 | 发布关键项`tests/test_result_bundle_real.py` + `tests/test_result_bundle_delivery.py`（既有作业回放及实际MCP下载） |
| 结果包不得重算、覆盖旧报告、丢失计分选择或发布半成品；图/报告/数据与来源一致，原工具继续可用 | `test_result_bundle_real.ResultBundleReal` |
| 单次改参与扫描共用落盘读回；更新器未写入不得启动子作业，参数验证不冒充专业正确性 | `test_openmc_scan_real.RealScanReports.test_scan_rejects_update_that_did_not_reach_disk_before_any_submission` + `test_openmc_prepare_diff` |

| 普通作业等待超时不取消/重投；材料歧义不自动选取；下载失败沿原成果续传，本机已保存与清理待确认分开 | `tests/test_agent_workflow_support.py` + `tests/test_agent_workflow_real.py` + `tests/test_file_transfer_client.py` |
| 同一原网格追加须进入实际计算快照；准备不算、歧义不写盘、重复目标不重投；宿主固定入口与旧客户端同源 | `tests/test_agent_workflow_real.py` + `tests/test_file_transfer_client.py`；客户端安装/真实下载另保留回执 |
| score/nuclide分轴、原始单位和源收敛证据边界同源；保留total合法计分，阈值不冒充收敛诊断 | `tests/test_result_semantics.py` + `tests/test_statistical_source_gate.py` + 发布关键项 `tests/test_result_value_rows_real.py` / `tests/test_result_bundle_real.py` |

- 2026-11-08稳定化范围以docs/development-plan.html及同一capability-baseline为准：六能力族的合法变化/连续操作不能缩为五条固定例题；合同缺项独立记录。证据复用须核对源码影响、输入/依赖、终态和原始产物；缺证不报完整稳定。收口后集中发布/解压验证，新增功能或重要取舍先确认。

| 每源归一化不混同工程换算；旧回执必须重验本机字节，路径与SHA完整，暂存失败不撤销已交付文件 | `tests/test_result_semantics.py` + `tests/test_file_transfer_client.py`（实际字节与损坏反例）；真实Agent最终答复另需预算复测 |

| 所有引用来源指纹完整；零估计不推断事件/径迹或统计不足成因，查询/图/报告同源 | `tests/test_result_facts.py` + `tests/test_result_semantics.py` + `tests/test_mesh_zero.py` + `tests/test_result_bundle_delivery.py`；错误摘要负对照、既有StatePoint回放与真实Agent预算复测分别取证 |

| 反应估计不作实际事件计数；RegularMesh输入1基/offset0基且不当全数组序号；未做专业验收不解释为失败，规则首次连接可见 | `tests/test_result_semantics.py` + `tests/fixtures/result_value_rows_check.py` + `tests/test_result_bundle_delivery.py` + `tests/test_workflow_guidance.py`；三项错误含义负对照与实际握手验证 |

| 批次总数/非活跃/活跃正向同源，设置不混同realizations/代数，未知不补数，固定源不套分解 | `tests/test_result_semantics.py` + `tests/test_result_bundle_delivery.py` + `tests/test_workflow_guidance.py`；旧矛盾括号负对照及既有StatePoint/真实Agent验证 |

| stdio交接无需HTTP、断线沿原传输续传且SHA一致；能谱固定其他维度后保留能量上下界；固定源成功不误报缺k，取消后不等待 | `test_file_transfer_stdio` + `test_energy_selection` + `test_selected_report_real` + `test_keff_summary_fallback` + `test_stdio_service`；受控协议/原生SDK/真实求解分别核验 |
| Windows中文契约/回执在非UTF-8宿主仍可下载、接续和离线核验；MCP阶段通知先于结果到达、请求隔离且通知失败不重做业务 | `tests/test_transfer_encoding.py` + `tests/test_progress_reporting.py`；实际Windows stdio另取回执 |
