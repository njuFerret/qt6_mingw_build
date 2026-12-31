"""解析版本配置并生成 versions/ 目录。

版本配置分两处：
1. qt_configs.json：Qt 版本及配套工具链配置（qt / mingw / llvm / openssl / qt_link_prefix），
   通过 "active" 字段选择当前使用的配置名。
2. libraries_version.txt：不随 Qt 版本变化的全局配置（*_link_prefix / mysql / vulkan / install_prefix）。

脚本将最终生效的配置逐项写入 versions/<key>，workflow 侧输出名保持不变。
"""
import json
import pathlib
import re
import sys

base_dir = pathlib.Path(__file__).parent
repo_dir = base_dir.parent
version_file = repo_dir / "libraries_version.txt"
qt_configs_file = repo_dir / "qt_configs.json"
version_folder = repo_dir.joinpath("versions")
version_folder.mkdir(exist_ok=True, parents=True)

# Qt 版本相关的配置字段（由 qt_configs.json 提供）
QT_FIELDS = ("qt", "mingw", "llvm", "openssl", "qt_link_prefix")
# 不允许再写在 libraries_version.txt 中的键
LEGACY_KEYS = QT_FIELDS


def load_qt_config():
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
    missing = [f for f in QT_FIELDS if not str(profile.get(f, "")).strip()]
    if missing:
        sys.exit(
            f"error: {qt_configs_file.name} 中配置 '{active}' 缺少字段: {', '.join(missing)}"
        )

    result = {}
    for field in QT_FIELDS:
        value = str(profile[field]).strip()
        if field == "qt" and not re.match(r"^\d+\.\d+(\.\d+)?$", value):
            sys.exit(
                f"error: {qt_configs_file.name} 中配置 '{active}' 的 qt 版本格式无法识别: "
                f"{value!r}（应类似 6.12.1）"
            )
        result[field] = value
    return active, result


# 1. 读取全局配置 libraries_version.txt
config = {}
for lineno, raw in enumerate(version_file.open("r", encoding="utf-8"), 1):
    line = raw.strip()
    if not line or line.startswith("#"):
        continue
    # 行内注释
    line = line[: line.find("#")].strip() if "#" in line else line
    if not line:
        continue
    if "=" not in line:
        sys.exit(f"error: 第 {lineno} 行格式错误（缺少 '='）: {raw.rstrip()}")
    key, value = (part.strip() for part in line.split("=", 1))
    if not key or not value:
        sys.exit(f"error: 第 {lineno} 行键或值为空: {raw.rstrip()}")
    if key in config:
        sys.exit(f"error: 第 {lineno} 行重复定义键 '{key}'")
    config[key] = value

legacy = [k for k in LEGACY_KEYS if k in config]
if legacy:
    sys.exit(
        "error: libraries_version.txt 中不再支持键 " + ", ".join(legacy)
        + f"；请移至 {qt_configs_file.name} 的 configs 中维护"
    )

# 2. 读取 Qt 配置并合并
active, qt_profile = load_qt_config()
config.update(qt_profile)

# 3. 写出 versions/<key>
for key, value in config.items():
    version_folder.joinpath(key).write_text(value, encoding="utf-8")

print(f"active={active}")
for field in QT_FIELDS:
    print(f"{field}={config[field]}")
