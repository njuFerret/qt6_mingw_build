"""解析 qt_configs.json（JSONC，支持注释）并生成 versions/ 目录。

所有库版本与下载配置统一在 qt_configs.json 中维护：
- "active"：选择当前使用的配置名；
- "configs"：每个配置为一套完整的环境快照（qt / mingw / llvm / openssl / mysql / vulkan
  及其下载前缀与 install_prefix）。

文件为 JSONC 格式：在标准 JSON 基础上允许 `//` 行注释与 `/* */` 块注释（字符串内部
的 `//` 不受影响）；不支持尾随逗号。脚本将 active 指向配置的各项键写入 versions/<key>，
workflow 侧输出名保持不变。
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


def strip_json_comments(text):
    """剥离 JSONC 中的 // 与 /* */ 注释，保留字符串字面量内的内容。"""
    out = []
    i, n = 0, len(text)
    in_string = False
    while i < n:
        c = text[i]
        if in_string:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_string = False
            i += 1
            continue
        if c == '"':
            in_string = True
            out.append(c)
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            # 行注释：跳到行尾，保留换行符以维持行号
            i += 2
            while i < n and text[i] not in "\r\n":
                i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            # 块注释：跳过，保留其中的换行符以维持行号
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            if i + 1 >= n:
                sys.exit("error: qt_configs.json 存在未闭合的 /* 块注释")
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def load_config():
    if not qt_configs_file.exists():
        sys.exit(f"error: 缺少配置文件 {qt_configs_file.name}")
    raw_text = qt_configs_file.read_text(encoding="utf-8")
    try:
        data = json.loads(strip_json_comments(raw_text))
    except json.JSONDecodeError as e:
        sys.exit(f"error: {qt_configs_file.name} 不是合法的 JSON/JSONC: {e}")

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
