# Shadowbricks 中文说明

[English README](../README.md)

Shadowbricks 把一张正面剪影和一张侧面剪影，转换成可逐层搭建的积木阴影雕塑，并输出：

- LDraw 模型；
- 零件清单（BOM）；
- 自包含 HTML 搭建说明；
- 输入投影 SVG；
- 可独立复验的 `manifest.json`。

![心形与菱形演示输入](../examples/demo-output/projections.svg)

## 五分钟运行

需要 Python 3.11+ 与 [uv](https://docs.astral.sh/uv/)。

```powershell
git clone https://github.com/KanadeK/shadowbricks.git
Set-Location shadowbricks
$env:UV_CACHE_DIR = "$PWD/.uv-cache"
uv sync --all-groups --locked

uv run shadowbricks build `
  examples/front-heart.pbm `
  examples/side-diamond.pbm `
  --output build/heart-diamond

uv run shadowbricks verify build/heart-diamond/manifest.json
```

演示结果包含 568 个目标体素、74 块砖和 12 层搭建步骤。仓库内的
[演示产物](../examples/demo-output) 由同一个 CLI 真实生成，不是占位数据。

## “可搭建”的准确边界

首版保证：

- 每块砖属于七种受支持的 LDraw 常用砖；
- 所有目标格被恰好覆盖，砖之间不重叠；
- 如果提供有限库存，任何零件都不会超用；
- 除底层外，每块砖至少有一个格位与下层占用格重合。

这表示至少存在一个凸点连接，不代表承重、咬合力或跌落测试认证。`verify` 会从
manifest 重新构造三维覆盖与双投影，不依赖 `build` 的成功提示。

## 输入约束

- 正面图表示 X/Z，侧面图表示 Y/Z；深色像素为前景，透明像素为背景。
- 两图高度必须相同。
- 每一行必须同时有前景或同时为空，否则该行不可能得到两个精确投影。
- 每轴最多 64 像素，视觉体最多 50,000 个格。
- 支持 Pillow 可读取的光栅格式；仓库用可直接审阅的 ASCII PBM 做演示。

## 有限库存

库存文件是“零件文件名 → 最大数量”的 JSON 对象；没有列出的零件数量为零：

```json
{
  "3001.dat": 67,
  "3002.dat": 2,
  "3003.dat": 5
}
```

可直接使用 [演示精确库存](../examples/inventory-exact.json) 复现结果。

## 验收

```powershell
uv run ruff check .
uv run mypy src tests scripts
uv run pytest --cov=shadowbricks --cov-report=term-missing --cov-fail-under=90
uv run python -m build
uv run python scripts/release_check.py
```

失败时按 [故障与修复流程](troubleshooting.md) 处理。完整边界见
[v0.1 规格](specification.md)，架构取舍见
[ADR 0001](decisions/0001-visual-hull-and-brick-tiling.md)。

## 商标说明

LEGO® 是 LEGO Group 的商标；本项目未获其赞助、授权或认可。LDraw™ 是社区 CAD
格式。Shadowbricks 是非官方兼容工具，代码与原创文档采用 MIT 许可证。
