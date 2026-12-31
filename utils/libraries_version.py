"""解析 libraries_version.txt，按 Qt 次版本自动选择工具链配置并生成 versions/ 目录。

libraries_version.txt 为平铺 key=value 格式；随 Qt 版本变化的工具链配置按 Qt 的
major.minor 以 `qt_<major.minor>_<字段>` 形式预置（字段：mingw / llvm / openssl /
qt_link_prefix）。脚本读取 `qt` 后自动挑选对应前缀的配置，写出 versions/mingw、
versions/llvm、versions/openssl、versions/qt_link_prefix，workflow 侧输出名保持不变。
"""
import pathlib
import re
import sys

base_dir = pathlib.Path(__file__).parent
version_file = base_dir.parent / "libraries_version.txt"
version_folder = base_dir.parent.joinpath("versions")
version_folder.mkdir(exist_ok=True, parents=True)

PROFILE_FIELDS = ("mingw", "llvm", "openssl", "qt_link_prefix")
PROFILE_KEY_RE = re.compile(r"^qt_(\d+\.\d+)_(" + "|".join(PROFILE_FIELDS) + r")$")
LEGACY_KEYS = ("mingw", "llvm", "openssl", "qt_link_prefix")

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
        "error: 不再支持全局键 " + ", ".join(legacy)
        + "；请改为按 Qt 次版本配置 qt_<major.minor>_<字段>（字段: "
        + ", ".join(PROFILE_FIELDS) + "）"
    )

profiles = {}
for key, value in config.items():
    m = PROFILE_KEY_RE.match(key)
    if m:
        profiles.setdefault(m.group(1), {})[m.group(2)] = value

qt = config.get("qt")
if not qt:
    sys.exit("error: 'qt' 未配置或为空")
if not re.match(r"^\d+\.\d+(\.\d+)?$", qt):
    sys.exit(f"error: 'qt' 版本格式无法识别: {qt!r}（应类似 6.12.1）")
qt_minor = ".".join(qt.split(".")[:2])

available = ", ".join(sorted(profiles)) or "(无)"
if qt_minor not in profiles:
    sys.exit(
        f"error: 未找到 Qt {qt_minor} 对应的工具链配置（qt_{qt_minor}_*）；"
        f"当前已配置的 Qt 次版本: {available}；请在 libraries_version.txt 中补充"
    )

profile = profiles[qt_minor]
missing = [f for f in PROFILE_FIELDS if not profile.get(f)]
if missing:
    sys.exit(
        f"error: Qt {qt_minor} 的配置缺少字段: "
        + ", ".join(f"qt_{qt_minor}_{f}" for f in missing)
    )

# 用 profile 解析结果补齐 Qt 相关工具链字段
for field in PROFILE_FIELDS:
    config[field] = profile[field]

# 写出 versions/<key>（排除 qt_<minor>_* 原始 profile 键）
for key, value in config.items():
    if PROFILE_KEY_RE.match(key):
        continue
    version_folder.joinpath(key).write_text(value, encoding="utf-8")

print(f"qt={qt} (profile {qt_minor})")
for field in PROFILE_FIELDS:
    print(f"{field}={config[field]}")
