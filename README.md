# 自动化网页报告生成脚本

本脚本用于遍历并处理指定文件夹下的所有文件内容，将其转化为结构完整、样式统一的网页报告。

## 功能特点

- **自动扫描数据**: 遍历指定文件夹，自动识别CSV数据文件和PNG图片
- **数据可视化**: 将CSV数据转换为HTML表格展示
- **图片展示**: 支持多种图片展示方式（网格、全屏）
- **响应式设计**: 适配不同屏幕尺寸
- **参考报告风格**: 参照参考报告的设计模式，包含目录导航、统计卡片、表格样式等

## 使用方法

### 安装依赖

```bash
pip install -r requirements.txt
```

### 运行脚本

```bash
python generate_report.py <数据文件夹路径> <输出目录>
```

### 参数说明

- `data_dir`: 数据文件夹路径（包含CSV和PNG文件）
- `output_dir`: 输出目录（生成报告的位置）
- `--name`: 项目名称（可选，默认: "MAGeCKFlute Analysis Report"）
- `--project-id`: 项目编号（可选）

### 示例

```bash
# 基本用法
python generate_report.py ./data ./report_output

# 指定项目名称和编号
python generate_report.py ./CRK24-104-1 ./output --name "My Project" --project-id "CRK24-104-1"
```

## 输出文件

脚本会在指定的输出目录中生成以下文件：

```
output_dir/
├── report.html          # 主报告文件
├── css/
│   ├── style.css        # 主样式表
│   ├── base.css         # 基础样式
│   └── gallery.css      # 图片展示样式
├── js/
│   ├── common.js        # 通用JavaScript
│   └── scrolltop.js     # 滚动相关功能
└── images/              # 图片目录（如需要复制图片）
```

## 报告章节

生成的报告包含以下章节：

1. **项目概览**: 统计卡片展示关键指标
2. **数据质控**: 原始数据质量统计表格和图片
3. **样本相关性分析**: 相关性矩阵表格和热图
4. **筛选结果分析**: Reads统计和密度分布图
5. **RRA阳性筛选**: 火山图、散点图、排名图
6. **富集分析**: KEGG通路和GO功能富集图
7. **分析方法**: 分析流程和参数说明

## 设计规范

### 色彩方案

- 主色调: #036EB8 (蓝色)
- 辅助色: #539A34 (绿色)
- 强调色: #A7C942 (浅绿)
- 文字颜色: #3E3A39

### 字体

- 主字体: Arial, Helvetica, sans-serif
- 等宽字体: Courier New

### 响应式断点

- 桌面端: > 768px
- 移动端: <= 768px

## 注意事项

1. 确保数据文件夹中包含CSV和PNG文件
2. 图片路径会在HTML中保持相对路径
3. 脚本需要联网以加载CDN资源（Bootstrap、jQuery等）

## 许可证

MIT License

