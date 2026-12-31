"""解析 qt_configs.json 并生成 versions/ 目录。

所有库版本与下载配置统一在 qt_configs.json 中维护：
- "active"：选择当前使用的配置名；
- "configs"：每个配置为一套完整的环境快照（qt / mingw / llvm / openssl / mysql / vulkan
  及其下载前缀与 install_prefix）。

脚本将 active 指向配置的各项键写入 versions/<key>，workflow 侧输出名保持不变。
"""
import json
import pathlib
import re
import sys

base_dir = pathlib.Path(__file__).parent
repo_dir = base_dir.parent
qt_configs_file = repo_dir / "qt_configs.json"
version_folder = repo_dir.joinpath("versions")
version_folder.mkdir(exist_ok=True, parents=True)

# 每个配置必须包含的全部字段
REQUIRED_FIELDS = (
    "qt",
    "mingw",
    "llvm",
    "openssl",
    "qt_link_prefix",
    "llvm_link_prefix",
    "mingw_link_prefix",
    "openssl_link_prefix",
    "mysql",
    "mysql_link_prefix",
    "vulkan",
    "vulkan_link_prefix",
    "install_prefix",
)


def load_config():
    if not qt_configs_file.exists():
        sys.exit(f"error: 缺少配置文件 {qt_configs_file.name}")
    try:
        data = json.loads(qt_configs_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"error: {qt_configs_file.name} 不是合法的 JSON: {e}")

    if not isinstance(data, dict):
        sys.exit(f"error: {qt_configs_file.name} 顶层必须为对象（包含 active 与 configs）")
    configs = data.get("configs")
    if not isinstance(configs, dict) or not configs:
        sys.exit(f"error: {qt_configs_file.name} 缺少非空的 configs 对象")
    active = data.get("active")
    if not active:
        sys.exit(f"error: {qt_configs_file.name} 未设置 active（当前使用的配置名）")

    available = ", ".join(configs.keys())
    if active not in configs:
        sys.exit(
            f"error: {qt_configs_file.name} 中 active='{active}' 不存在；可用配置: {available}"
        )

    profile = configs[active]
    if not isinstance(profile, dict):
        sys.exit(f"error: {qt_configs_file.name} 中配置 '{active}' 必须为对象")
    missing = [f for f in REQUIRED_FIELDS if not str(profile.get(f, "")).strip()]
    if missing:
        sys.exit(
            f"error: {qt_configs_file.name} 中配置 '{active}' 缺少字段: {', '.join(missing)}"
        )

    result = {}
    for field in REQUIRED_FIELDS:
        value = str(profile[field]).strip()
        if field == "qt" and not re.match(r"^\d+\.\d+(\.\d+)?$", value):
            sys.exit(
                f"error: {qt_configs_file.name} 中配置 '{active}' 的 qt 版本格式无法识别: "
                f"{value!r}（应类似 6.12.1）"
            )
        result[field] = value
    return active, result


active, config = load_config()

# 写出 versions/<key>
for key, value in config.items():
    version_folder.joinpath(key).write_text(value, encoding="utf-8")

print(f"active={active}")
for field in REQUIRED_FIELDS:
    print(f"{field}={config[field]}")
