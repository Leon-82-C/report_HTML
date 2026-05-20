#使用中文回答交流
# CLAUDE.md


This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

A Python script (`generate_report.py`, ~4600 lines) that generates self-contained HTML bioinformatics reports from CRISPR screening data (MAGeCK-RRA pipeline output). It scans a directory of CSV files and PNG images, then produces `report.html` with embedded CSS/JS, data tables, image viewers, and a sidebar table of contents.

## Commands

```bash
# Install the sole dependency
pip install pandas

# Generate a report (both args optional, defaults shown)
python generate_report.py ./data_dir ./report_output --name "Project Name" --project-id "PROJ-001"

# Quick run from the batch file (uses current dir as data source)
generate_report.bat
```

No tests, linters, or build steps exist.

## Architecture

Single-file application with one main class:

- **`ReportGenerator`** (`generate_report.py:26`) — the entire engine
  - `__init__`: accepts `data_dir`, `output_dir`, `project_name`; auto-detects project ID from `*.gene_summary.csv` or `*.countsummary.csv` filenames; prompts interactively for protocol number; base64-encodes cover images
  - `scan_files()`: walks the data directory (skipping `参考报告形式`/`reference`/`ref` dirs), collects `.csv` and image files into `self.data_files` and `self.image_files` dicts keyed by relative path
  - `generate_html()`: the main pipeline — scan → copy images/CSVs to output → write CSS/JS files → assemble HTML → write `report.html`
  - Section generators (`_generate_overview_section`, `_generate_qc_section`, etc.) produce HTML for the 7 numbered report sections
  - `generate_table_html()`: produces a sortable, searchable, filterable HTML table with client-side pagination. Key params: `enable_search`, `enable_filter`, `fixed_column_width`
  - `generate_image_selector()`: produces tabbed or side-by-side image viewers with fullscreen-on-double-click
  - CSS/JS are stored as methods returning string literals (`_get_style_css`, `_get_common_js`, etc.) — not separate source files

**Report sections** (in order): 1.项目摘要, 2.数据质控, 3.样本相关性分析, 4.统计分析, 5.筛选结果, 6.富集分析, 7.参考文献

## Static assets

- `resources/` — JS/CSS libraries copied into output at build time: jQuery 3.3.1, jQuery UI, Bootstrap 4.3.1, tocify.js, Fancybox 1.3.4
- `logo.png`, `background.jpg` — base64-embedded into the cover page
- `flute.png`, `fastq.png` — copied to `output/images/` as fixed report illustrations
- `background0.jpg` — present on disk but not referenced by the script

## Output structure

```
output_dir/
├── report.html
├── css/          (style.css, base.css, gallery.css + vendored libs)
├── js/           (common.js, scrolltop.js + vendored libs)
├── data/         (copied CSV files, mirroring source structure)
└── images/       (copied PNG files + flute.png + fastq.png)
```

## Design constants

- Primary accent: `#da1e33` (red), used for headings, table headers, badges, stat cards
- Body text: `#3E3A39` on white background
- Font stack: `'Source Sans 3', 'Noto Sans SC', 'Microsoft YaHei', 'PingFang SC', sans-serif`
- Sidebar TOC is 240px fixed on the left; main content has `margin-left: 280px` with a symmetric right margin for visual centering; collapses to single-column below 768px
- Report is designed for print via `@media print` rules that hide the sidebar and go-top button

## Key implementation notes

- CSV copying to output is intentional — the HTML report links to local `data/` paths for downloadable table source files
- The `resources/` directory at the script's location (or its parent) is the source for vendored JS/CSS; if missing, a warning prints but generation continues
- `fancybox` image lightbox is shipped but disabled in the generated HTML (replaced by double-click fullscreen); the init code is commented out
- The script prompts for `协议编号` interactively via `input()` on every run; there is no CLI flag for it
