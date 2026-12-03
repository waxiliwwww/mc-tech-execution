"""Describe storage ownership without moving data or imposing new case paths."""
from pathlib import Path

from personal_config import location, logs, runtime, workspace


def checks_directory(root):
    return (Path(root) / '.runtime/install-checks').resolve()


def describe(root, active_workspace=None):
    root = Path(root).resolve()
    active = Path(active_workspace).resolve() if active_workspace is not None else workspace(root)
    cfg = runtime(root)
    return {
        'installation': str(root), 'workspace': str(active),
        'personal_config': str(location()), 'service_logs': str(logs(root, active).resolve()),
        'installation_checks': str(checks_directory(root)),
        'managed_runtime': str((root / '.runtime').resolve()),
        'runtime_locations': {key: str((root / Path(cfg[key]).expanduser()).resolve()) for key in ('nuclear_data_root', 'cross_sections', 'depletion_chain') if cfg.get(key)},
        'runtime_executables': {key: cfg[key][0] for key in ('python_command', 'openmc_command', 'cad_python_command', 'office_command') if cfg.get(key)},
        'workspace_change': '仅切换后续连接读取的位置，不搬迁、不合并、不删除原工作区；原作业在原工作区查询。',
        'retention': '输入、未提交成果、作业及失败记录默认保留；运行时与核数据长期复用；临时文件完成后释放，续传缓存在完成校验或明确关闭后释放。',
        'directories': [
            {'path': 'cases/<名称>', 'role': '模型输入与未提交成果的推荐位置；已有自定义相对目录继续有效', 'retention': '保留'},
            {'path': 'inbox/<transfer_id>', 'role': '上传后已发布的原始文件；不是传输缓存', 'retention': '保留'},
            {'path': 'examples/', 'role': '随包示例输入；自定义工作区不会自动复制整份示例', 'retention': '保留'},
            {'path': '.mc-jobs/<job_id>', 'role': '作业记录、日志、work输入快照与计算结果，以及后续图和报告', 'retention': '保留；cleanup.sh预览并按作业关联清理'},
            {'path': '.mc-scans/<scan_id>', 'role': '扫描记录与汇总；引用子作业', 'retention': '保留；与子作业关联清理'},
            {'path': '.mc-examples/<instance_id>', 'role': '已准备的官方例题实例及步骤记录；准备不等于提交', 'retention': '保留；与步骤作业关联清理'},
            {'path': '.mc-slurm/<submission_id>', 'role': '远程提交回执与取回状态', 'retention': '保留；不作为本地缓存清理'},
            {'path': '.mc-plans/、.mc-backups/', 'role': '输入修改计划及原文件备份', 'retention': '保留；普通作业清理不删除'},
            {'path': '.mc-transfers/', 'role': '传输记录及续传中间文件；不包含已发布的inbox输入', 'retention': '客户端成功校验下载后关闭缓存；中断时沿原编号接续或明确close_transfer'},
            {'path': '.mc-logs/', 'role': '默认服务日志；可由log_directory另行指定；旧安装可能仍在mcp/logs', 'retention': '默认保留，无自动轮转清理；不是计算结果'},
        ],
    }


def write_workspace_guide(root, active_workspace):
    """Never overwrite a user's existing README, including a previously edited guide."""
    layout = describe(root, active_workspace)
    target = Path(active_workspace) / 'README.md'
    text = '# OpenMC 工作区\n\n'
    text += '此目录保存输入与成果。未提交计算也会保留模型、几何预览和校核成果；不要当临时目录清空。\n\n'
    text += '同一模型可提交多次，每次得到独立作业号；停止MCP或切换工作区不等于取消作业。\n\n'
    text += '| 目录 | 用途 | 保留与清理 |\n| --- | --- | --- |\n'
    for item in layout['directories']:
        text += '| ' + item['path'] + ' | ' + item['role'] + ' | ' + item['retention'] + ' |\n'
    text += '\n已有自定义模型目录继续使用，不要求移动或改名。所有工具相对路径以当前实际工作区为起点。\n\n'
    text += '工作区可在个人配置的workspace中指定，或由MC_WORKSPACE显式覆盖。切换只改变读取位置，不会迁移旧数据。\n\n'
    text += '运行时、核数据和安装验收材料属于安装位置，不随工作区重复安装。具体位置用openmc_environment查询；完整说明见安装包docs/deployment.html。\n\n'
    text += '清理已结束作业：在安装目录执行 ./cleanup.sh 先预览，再明确选择编号；它不清理原模型、inbox、Slurm回执或修复备份。\n'
    try:
        with target.open('x', encoding='utf-8') as stream:
            stream.write(text)
        return str(target)
    except FileExistsError:
        return None
