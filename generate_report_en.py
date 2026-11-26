





import os
import sys
import argparse
import shutil
from pathlib import Path
import re
import base64


try:
    import pandas as pd
except ImportError:
    print("Warning: pandas not installed. Using simplified mode for CSV files.")
    pd = None




class ReportGenerator:
    
    
    def __init__(self, data_dir, output_dir, project_name="MAGeCK-RRA Analysis Report"):
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.project_name = project_name
        self.project_id = self._detect_project_id()
        self.protocol_number = input("Enter protocol number: ").strip()
        
        self.data_files = {}
        self.image_files = {}
        self.cover_logo_base64 = self._get_base64_image('logo_en.png')
        _script_dir = Path(__file__).parent

        if (_script_dir / 'background.jpg').exists():
            self.cover_bg_base64 = self._get_base64_image('background.jpg')
            self.cover_bg_mime = 'image/jpeg'
        elif (_script_dir / 'background.png').exists():
            self.cover_bg_base64 = self._get_base64_image('background.png')
            self.cover_bg_mime = 'image/png'
        else:
            self.cover_bg_base64 = ''
            self.cover_bg_mime = 'image/png'
            print("Cover background not found: background.jpg or background.png")

    def _detect_project_id(self):
        

        gene_files = list(self.data_dir.glob('*.gene_summary.csv'))
        if gene_files:

            return gene_files[0].stem.replace('.gene_summary', '')
        

        count_files = list(self.data_dir.glob('*.countsummary.csv'))
        if count_files:
            return count_files[0].stem.replace('.countsummary', '')
        

        return "Project"

    def _get_base64_image(self, filename):
        
        filepath = Path(__file__).parent / filename
        if filepath.exists():
            try:
                with open(filepath, "rb") as f:
                    return base64.b64encode(f.read()).decode('utf-8')
            except Exception as e:
                print(f"Failed to read cover image {filename}: {e}")
        else:
            print(f"Cover image not found: {filename}")
        return ""

    def scan_files(self):
        
        print(f"Scanning directory: {self.data_dir}")
        

        exclude_dirs = ['ref', 'reference', 'ref']
        
        for root, dirs, files in os.walk(self.data_dir):

            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            rel_path = Path(root).relative_to(self.data_dir)
            
            for file in files:
                file_path = Path(root) / file
                ext = file_path.suffix.lower()
                
                if ext == '.csv':
                    if str(rel_path) not in self.data_files:
                        self.data_files[str(rel_path)] = []
                    self.data_files[str(rel_path)].append({
                        'name': file,
                        'path': str(file_path),
                        'rel_path': str(rel_path)
                    })
                elif ext in ['.png', '.jpg', '.jpeg', '.gif', '.svg']:
                    if str(rel_path) not in self.image_files:
                        self.image_files[str(rel_path)] = []
                    self.image_files[str(rel_path)].append({
                        'name': file,
                        'path': str(file_path)
                    })
        
        print(f"Found {len(sum(self.data_files.values(), []))}  CSV files")
        print(f"Found {len(sum(self.image_files.values(), []))}  image files")
    
    def copy_csv_to_output(self):
        
        print("Copying CSV files...")
        
        data_dir = self.output_dir / 'data'
        data_dir.mkdir(parents=True, exist_ok=True)
        
        for rel_path, files in self.data_files.items():
            target_dir = data_dir / rel_path
            target_dir.mkdir(parents=True, exist_ok=True)
            
            for f in files:
                src = Path(f['path'])
                dst = target_dir / src.name
                try:
                    if not dst.exists():
                        shutil.copy2(src, dst)
                    f['output_path'] = str(Path('data') / rel_path / src.name)
                except Exception as e:
                    print(f"Failed to copy CSV {src}: {e}")
        
        print("CSV files copied.")
    
    def copy_images_to_output(self):
        
        print("Copying image files...")
        
        for rel_path, images in self.image_files.items():
            target_dir = self.output_dir / 'images' / rel_path
            target_dir.mkdir(parents=True, exist_ok=True)
            
            for img in images:
                src = Path(img['path'])
                dst = target_dir / src.name
                try:
                    if not dst.exists():
                        shutil.copy2(src, dst)
                    img['output_path'] = str(Path('images') / rel_path / src.name)
                except Exception as e:
                    print(f"Failed to copy image {src}: {e}")

                    img['output_path'] = str(src).replace('\\', '/')
        

        self._copy_static_images()
        
        print("Images copied.")
    
    def _copy_static_images(self):
        
        static_images = ['flute.png', 'fastq.png']
        script_dir = Path(__file__).parent
        
        for img_name in static_images:
            src = script_dir / img_name
            if src.exists():
                dst = self.output_dir / 'images' / img_name
                dst.parent.mkdir(parents=True, exist_ok=True)
                try:
                    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
                        shutil.copy2(src, dst)
                        print(f"Copied: {img_name}")
                except Exception as e:
                    print(f"Failed to copy static image {img_name}: {e}")
        
    def read_csv(self, file_path):

        if pd is None:
            return None
        try:
            return pd.read_csv(file_path)
        except Exception as e:
            print(f"Failed to read CSV {file_path}: {e}")
            return None

    @staticmethod
    def _percent_to_numeric(series):
        """Convert columns like '87.40%' (string with % suffix) to numeric for comparison/calculation"""
        if pd is None or series.dtype != object:
            return series
        return pd.to_numeric(series.astype(str).str.rstrip('%').str.strip(), errors='coerce')

    def generate_stats_html(self, stats_data):
        
        html = '<div class="stats-grid">'
        for stat in stats_data:
            html += f'''<div class="stat-card {stat.get('class', '')}">
                <div class="stat-value">{stat['value']}</div>
                <div class="stat-label">{stat['label']}</div>
            </div>'''
        html += '</div>'
        return html

    def get_csv_relative_path(self, csv_path):
        
        csv_path = str(csv_path)
        for rel_path, files in self.data_files.items():
            for f in files:
                if f['path'] == csv_path:

                    clean = rel_path.replace('./', '').replace('.', '').lstrip('/').strip('/')
                    return 'data/' + (clean + '/' if clean else '') + Path(csv_path).name
        return None

    def generate_table_html(self, df, caption="Data Table", max_rows=10, caption_link=None, relative_path=None, enable_search=False, enable_filter=False, fixed_column_width=False):












        if df is None:
            return '<p>Unable to load data</p>'


        table_id = f"table_{hash(caption) % 100000}"

        total_rows = len(df)
        total_pages = (total_rows + max_rows - 1) // max_rows


        columns = list(df.columns)


        colwidth_styles = ''
        table_classes = 'gy table table-striped table-bordered'
        if fixed_column_width and len(columns) > 1:

            colwidth_styles = ''
            table_classes = 'gy table table-striped table-bordered fixed-first-col'
            headers = ''.join([
                f'<th onclick="sortTableByColumn(\'{table_id}\', {i})" style="cursor:pointer">{col}<span class="sort-indicator"></span></th>'
                for i, col in enumerate(columns)
            ])
        else:

            headers = ''.join([f'<th onclick="sortTableByColumn(\'{table_id}\', {i})" style="cursor:pointer">{col}<span class="sort-indicator"></span></th>' for i, col in enumerate(columns)])


        rows = ''
        for idx, row in df.head(max_rows).iterrows():
            cells = ''.join([f'<td>{val}</td>' for val in row])
            rows += f'<tr>{cells}</tr>'


        search_svg = '<svg viewBox="0 0 1024 1024"><path d="M909.6 854.5L649.9 594.8C690.2 542.7 712 479 712 412c0-80.2-31.3-155.6-87.9-212.1-56.6-56.7-132-87.9-212.1-87.9s-155.5 31.3-212.1 87.9C143.2 256.5 112 331.8 112 412c0 80.1 31.3 155.5 87.9 212.1C256.5 680.8 331.8 712 412 712c67 0 130.6-21.8 182.7-62l259.7 259.6a8.2 8.2 0 0011.6 0l43.6-43.5a8.2 8.2 0 000-11.6zM412 640c-125.9 0-228-102.1-228-228S286.1 184 412 184s228 102.1 228 228-102.1 228-228 228z"/></svg>'
        filter_svg = '<svg viewBox="0 0 1024 1024"><path d="M924.8 625.7l-65.5-56c3.1-19 4.7-38.4 4.7-57.7s-1.6-38.8-4.7-57.7l65.5-56a32.03 32.03 0 009.3-35.2l-54.7-110.6a32.12 32.12 0 00-29.2-18l-1.3.1-85.3 15.6c-24.3-19.1-51.2-35.1-80-47.3L669 116.6A32 32 0 00640.4 96H531c-14.3 0-26.8 9.5-31 23.3L485.4 206c-28.8 12.2-55.7 28.2-80 47.3l-85.3-15.6-1.3-.1a32.09 32.09 0 00-29.2 18L235 366.2a32.03 32.03 0 009.3 35.2l65.5 56c-3.1 19-4.7 38.4-4.7 57.7s1.6 38.8 4.7 57.7l-65.5 56a32.03 32.03 0 00-9.3 35.2l54.7 110.6c7.3 14.8 24.3 21.6 40 15.9l80.2-15c24.3 19.1 51.2 35.1 80 47.3l14.6 86.6c4.2 13.8 16.7 23.3 31 23.3h109.4c14.3 0 26.8-9.5 31-23.3l14.6-86.6c28.8-12.2 55.7-28.2 80-47.3l80.2 15.1c15.6 5.6 32.7-1 40-15.9l54.7-110.6a32.03 32.03 0 00-9.3-35.2zM585.6 631c-65.8 65.8-172.5 65.8-238.3 0-65.8-65.8-65.8-172.5 0-238.3 65.8-65.8 172.5-65.8 238.3 0 65.8 65.8 65.8 172.5 0 238.3z"/></svg>'


        search_html = ''
        if enable_search:
            search_html = f'''
            <div class="modern-search">
                {search_svg}
                <input type="text" id="{table_id}_search" placeholder="Search keywords..." onkeyup="searchTableByColumn('{table_id}')">
            </div>'''


        toolbar_html = '<div class="modern-table-toolbar">'
        if enable_search:
            toolbar_html += search_html
        if enable_filter:
            toolbar_html += f'''
            <button type="button" class="modern-filter-btn" onclick="openFilterModal('{table_id}')">
                {filter_svg} Multi-condition Filter
                <span id="{table_id}_filter_count" class="filter-count-badge"></span>
            </button>'''
        toolbar_html += '</div>'


        filter_modal_html = ''
        if enable_filter:

            numeric_cols = []
            for i, col in enumerate(columns):
                is_numeric = False
                if not df.empty:
                    try:
                        float(df[col].iloc[0])
                        is_numeric = True
                    except:
                        is_numeric = False
                if is_numeric:
                    numeric_cols.append((i, col))


            field_options = ''
            for i, col in enumerate(columns):
                if col.lower() not in ['gene', 'id', 'sgrna', 'sgRNA']:
                    is_numeric = any(idx == i for idx, _ in numeric_cols)
                    field_options += f'<option value="{i}" data-type="{"numeric" if is_numeric else "text"}">{col}</option>'

            filter_modal_html = f'''
                        <!-- Filter Modal -->
            <div id="{table_id}_filter_modal" class="filter-modal">
                <div class="filter-modal-content">
                    <div class="filter-modal-header">
                        <div class="subtitle-red">Multi-condition Filter</div>
                        <span class="filter-modal-close" onclick="closeFilterModal('{table_id}')">&times;</span>
                    </div>
                    <div class="filter-modal-body">
                        <!-- Condition Logic Selection -->
                        <div class="filter-logic-section">
                            <label>Filter logic: </label>
                            <div class="filter-logic-buttons">
                                <label class="filter-radio">
                                    <input type="radio" name="{table_id}_logic" value="AND" checked>
                                    <span>AND - All conditions must be met</span>
                                </label>
                                <label class="filter-radio">
                                    <input type="radio" name="{table_id}_logic" value="OR">
                                    <span>OR - Any condition can be met</span>
                                </label>
                            </div>
                        </div>

                        <!-- Filter Conditions List -->
                        <div id="{table_id}_filter_conditions" class="filter-conditions">
                            <!-- Dynamically added filter conditions -->
                        </div>

                        <!-- Add Condition Button -->
                        <div class="filter-actions">
                            <button type="button" class="btn btn-secondary btn-sm" onclick="addFilterCondition('{table_id}')">
                                + Add Filter Condition
                            </button>
                            <button type="button" class="btn btn-outline-secondary btn-sm" onclick="clearAllFilters('{table_id}')">
                                Clear All
                            </button>
                        </div>
                    </div>
                    <div class="filter-modal-footer">
                        <span id="{table_id}_filter_result_count" class="filter-result-count"></span>
                        <div class="filter-modal-buttons">
                            <button type="button" class="btn btn-secondary" onclick="closeFilterModal('{table_id}')">Cancel</button>
                            <button type="button" class="btn btn-primary" onclick="applyFilters('{table_id}')">Filtered </button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Hidden field template -->
            <select id="{table_id}_field_template" style="display:none;">
                {field_options}
            </select>'''


        download_svg = '''<span class="download-icon"><svg viewBox="0 0 1024 1024" xmlns="http://www.w3.org/2000/svg"><path d="M512 666.286l226.286-226.286-60.343-60.343-123.429 123.429V128H469.714v375.086L346.286 379.657l-60.343 60.343L512 666.286zM853.714 853.714H170.286V725.714H85.143v170.857c0 23.429 18.857 42.857 42.857 42.857h768c23.429 0 42.857-19.429 42.857-42.857V725.714h-85.143v128z"/></svg></span>'''


        if relative_path:
            caption_html = f'<a href="{relative_path}" class="table-caption-link" download>{download_svg}<span class="download-text">{caption}</span></a>'
        elif caption_link:
            caption_html = f'<a href="{caption_link}" class="table-caption-link" download>{download_svg}<span class="download-text">{caption}</span></a>'
        else:
            caption_html = caption


        if total_rows <= max_rows:
            return f'''{toolbar_html}
{filter_modal_html}
<div class="table-responsive">
    <table class="{table_classes}" id="{table_id}"{colwidth_styles}>
        <thead>
            <tr>{headers}</tr>
        </thead>
        <tbody id="{table_id}_body">
            {rows}
        </tbody>
    </table>
</div>
<p class="name_table">{caption_html}</p>'''


        init_start = 1
        init_end = min(max_rows, total_rows)

        page_nums_html = ''
        if total_pages > 1:
            visible_end = min(total_pages, 5)
            for p in range(1, visible_end + 1):
                cls = 'page-num active' if p == 1 else 'page-num'
                page_nums_html += f'<span class="{cls}" onclick="goToPage(\'{table_id}\', {p})">{p}</span>'
        pagination = f'''<div class="table-pagination" id="{table_id}_pagination">
            <span class="pagination-info">Total {total_rows}  rows, showing  {init_start}-{init_end} rows</span>
            <div class="pagination-controls">
                <span class="page-nav prev-nav disabled" onclick="prevPage('{table_id}')">Prev</span>
                <span class="page-arrow page-arrow-prev disabled" onclick="prevPage('{table_id}')">&lt;</span>
                <span class="page-nums" id="{table_id}_pageNums">【page_nums_placeholder】</span>
                <span class="page-arrow page-arrow-next" onclick="nextPage('{table_id}')">&gt;</span>
                <span class="page-nav next-nav" onclick="nextPage('{table_id}')">Next</span>
            </div>
        </div>'''
        pagination = pagination.replace('【page_nums_placeholder】', page_nums_html)


        all_rows_data = []
        for idx, row in df.iterrows():
            cells = ''.join([f'<td>{val}</td>' for val in row])
            all_rows_data.append(f'<tr>{cells}</tr>')
        rows_data_json = '|||'.join(all_rows_data)
        

        rows_data_json = rows_data_json.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n').replace('\r', '\\r')
        

        numeric_cols_info = [i for i, col in enumerate(columns)]
        column_names_json = '|||'.join([c.replace('\\', '\\\\').replace("'", "\\'") for c in columns])

        return f'''{toolbar_html}
{filter_modal_html}
<div class="table-responsive">
    <table class="{table_classes}" id="{table_id}"{colwidth_styles}>
        <thead>
            <tr>{headers}</tr>
        </thead>
        <tbody id="{table_id}_body">
            {rows}
        </tbody>
    </table>
</div>
<p class="name_table">{caption_html}</p>
{pagination}
<script>
    window.tableData = window.tableData || {{}};
    window.tableData['{table_id}'] = '{rows_data_json}'.split('|||');
    window.tablePage = window.tablePage || {{}};
    window.tablePage['{table_id}'] = 1;
    window.tableFilteredData = window.tableFilteredData || {{}};
    window.tableFilteredData['{table_id}'] = null;
    window.tableSortCol = window.tableSortCol || {{}};
    window.tableSortCol['{table_id}'] = -1;
    window.tableSortDir = window.tableSortDir || {{}};
    window.tableSortDir['{table_id}'] = 'asc';
    window.tableMaxRows = window.tableMaxRows || {{}};
    window.tableMaxRows['{table_id}'] = {max_rows};
    window.tableNumericCols = window.tableNumericCols || {{}};
    window.tableNumericCols['{table_id}'] = {numeric_cols_info};
    window.tableColumnNames = window.tableColumnNames || {{}};
    window.tableColumnNames['{table_id}'] = '{column_names_json}'.split('|||');
    window.tableSearchTerm = window.tableSearchTerm || {{}};
    window.tableSearchTerm['{table_id}'] = '';
    window.activeFilters = window.activeFilters || {{}};
    window.activeFilters['{table_id}'] = [];
    window._tableMeta = window._tableMeta || {{}};
    window._tableMeta['{table_id}'] = {{ totalRows: {total_rows}, maxRows: {max_rows} }};
</script>'''
    
    def _group_images_by_type(self, images):
        
        groups = {}
        for img in images:
            name = img['name']

            if 'base_quality' in name.lower() or 'quality' in name.lower():
                group_name = 'base_quality'
                display_name = 'Base Quality & Error Rate'
            elif 'raw reads' in name.lower() or 'reads_classification' in name.lower():
                group_name = 'raw_reads'
                display_name = 'Raw Reads Classification'
            elif 'volcano' in name.lower():
                group_name = 'volcano'
                display_name = 'Volcano Plot'
            elif 'scatterview' in name.lower():
                group_name = 'scatterview'
                display_name = 'sgRNA Scatter Plot'
            elif 'scatter' in name.lower():
                group_name = 'scatter'
                display_name = 'Scatter Plot'
            elif 'rankview' in name.lower():
                group_name = 'rankview'
                display_name = 'sgRNA Rank Plot'
            elif 'rank' in name.lower():
                group_name = 'rank'
                display_name = 'Rank Plot'
            elif 'sgrnaview' in name.lower():
                group_name = 'sgrnaview'
                display_name = 'sgRNA Enrichment Details'
            elif 'mapped_sgrna' in name.lower():
                group_name = 'mapped_sgrna'
                display_name = 'Mapped sgRNA Statistics'
            elif 'missed_sgrna' in name.lower():
                group_name = 'missed_sgrna'
                display_name = 'Missed sgRNA Statistics'
            elif 'gini_ratio' in name.lower():
                group_name = 'gini_ratio'
                display_name = 'Gini Coefficient Distribution'
            elif 'kegg' in name.lower() and name.lower() not in ('kegg.png', 'kegg.svg'):

                group_name = 'kegg_pathway'
                desc = img.get('description', name.replace('KEGG_', '').replace('_', ' '))
                display_name = 'KEGG Pathways'
            elif name.lower() in ('kegg.png', 'kegg.svg'):
                group_name = 'kegg_bubble'
                display_name = 'KEGG Bubble Plot'
            elif name.lower() in ('go.png', 'go.svg'):
                group_name = 'go'
                display_name = 'GO Enrichment Analysis'
            elif 'go_bp' in name.lower():
                group_name = 'go_bp'
                display_name = 'GO Biological Process'
            elif 'go_cc' in name.lower():
                group_name = 'go_cc'
                display_name = 'GO Cellular Component'
            elif 'go_mf' in name.lower():
                group_name = 'go_mf'
                display_name = 'GO Molecular Function'
            elif 'correlation' in name.lower():
                group_name = 'correlation'
                display_name = 'Correlation Heatmap'
            elif 'density' in name.lower():
                group_name = 'density'
                display_name = 'Density Distribution Plot'
            else:
                group_name = 'other'
                display_name = 'Other Images'

            if group_name not in groups:
                groups[group_name] = {'display_name': display_name, 'images': []}
            groups[group_name]['images'].append(img)

        return groups
    
    def generate_image_selector(self, images, category, title_prefix="", side_by_side=False):








        if not images:
            return ''
        

        groups = self._group_images_by_type(images)
        
        html = f'<div class="image-selector-container">'
        

        for group_key, group_data in groups.items():
            group_images = group_data['images']
            display_name = group_data['display_name']
            
            if not group_images:
                continue
            
            if side_by_side:

                html += self._generate_side_by_side_layout(group_images, category, group_key, display_name)
            else:

                html += self._generate_stacked_layout(group_images, category, group_key, display_name)
        
        html += '</div>'
        return html
    
    def _generate_side_by_side_layout(self, images, category, group_key, display_name):
        
        html = f'''
            <div class="modern-img-group">
                <div class="modern-img-header">
                    <span>{display_name}</span>
                    <span class="badge">{len(images)} images</span>
                </div>
                <div class="modern-img-body">
                    <div class="modern-img-view">
                        <div class="tab-content" id="{category}_{group_key}Content">'''


        for idx, img in enumerate(images):
            img_path = img.get('output_path', img['path']).replace('\\', '/')
            show_class = 'show active' if idx == 0 else ''

            html += f'''
                            <div class="tab-pane fade {show_class}" id="{category}_{group_key}-{idx}">
                                <div class="image-container" ondblclick="toggleFullscreen(this)">
                                    <img src="{img_path}" alt="{img['name']}">
                                </div>
                            </div>'''

        html += f'''
                        </div>
                    </div>
                    <div class="modern-img-list">'''


        for idx, img in enumerate(images):
            img_name = img['name'].replace('_', ' ').replace('.png', '').replace('.jpg', '').replace('.svg', '')
            active_class = 'active' if idx == 0 else ''

            html += f'''
                        <div class="modern-img-btn {active_class}" onclick="switchImageSideBySide(this, '{category}_{group_key}', {idx})">
                            {img_name}
                        </div>'''

        html += '''
                    </div>
                </div>
            </div>'''

        return html
    
    def _generate_stacked_layout(self, images, category, group_key, display_name):
        
        img_count = len(images)
        group_id = f"{category}_{group_key}"


        if img_count == 1:
            img = images[0]
            img_path = img.get('output_path', img['path']).replace('\\', '/')
            html = f'''
            <div class="modern-img-group">
                <div class="modern-img-header">
                    <span>{display_name}</span>
                    <span class="badge">1 image</span>
                </div>
                <div class="modern-img-body-stacked">
                    <div class="image-container" ondblclick="toggleFullscreen(this)">
                        <img src="{img_path}" style="max-width: 100%; max-height: 550px; object-fit: contain;" alt="{img['name']}">
                    </div>
                </div>
            </div>'''
            return html


        html = f'''
            <div class="modern-img-group">
                <div class="modern-img-header">
                    <span>{display_name}</span>
                    <span class="badge">{img_count} images</span>
                </div>
                <div class="modern-img-body-stacked">
                    <div class="image-tabs-wrapper">
                        <ul class="image-tab-list" id="{group_id}Tabs">'''

        for idx, img in enumerate(images):
            img_name = img['name'].replace('_', ' ').replace('.png', '').replace('.jpg', '').replace('.svg', '')
            img_path = img.get('output_path', img['path']).replace('\\', '/')
            active_class = 'active' if idx == 0 else ''

            html += f'''
                            <li class="image-tab-item {active_class}" data-target="{group_id}-{idx}" onclick="switchImage(this, '{group_id}', {idx})">
                                <img src="{img_path}" alt="{img_name}" class="image-thumbnail">
                                <span class="image-tab-label">{img_name}</span>
                            </li>'''

        html += f'''
                        </ul>
                    </div>
                    <div class="tab-content" id="{group_id}Content">'''

        for idx, img in enumerate(images):
            img_name = img['name'].replace('_', ' ').replace('.png', '').replace('.jpg', '').replace('.svg', '')
            img_path = img.get('output_path', img['path']).replace('\\', '/')
            show_class = 'show active' if idx == 0 else ''

            html += f'''
                        <div class="tab-pane fade {show_class}" id="{group_id}-{idx}">
                            <div class="image-viewer">
                                <div class="image-container" ondblclick="toggleFullscreen(this)">
                                    <img src="{img_path}" class="img-fluid" alt="{img['name']}">
                                </div>
                            </div>
                        </div>'''

        html += '''
                    </div>
                </div>
            </div>'''

        return html
        
    def process_clean_summary(self):
        
        files = self.data_files.get('clean_summary', [])
        if not files:
            return ''
            
        html = '<h3>Quality Control Statistics</h3>'
        for f in files:
            if f['name'] == 'clean_summary.csv':
                df = self.read_csv(f['path'])
                if df is not None:

                    col_rename = {
                        'Sample': 'Sample',
                        'total_reads': 'Total Reads',
                        'clean_reads': 'Clean Reads',
                        'discard_reads': 'Discard Reads',
                        'Q20': 'Q20 (%)',
                        'Q30': 'Q30 (%)',
                        'GC': 'GC (%)',
                    }
                    df = df.rename(columns={k: v for k, v in col_rename.items() if k in df.columns})

                    discard_idx = df.columns.get_loc('Discard Reads')
                    df.insert(discard_idx + 1, 'Effective Rate (%)', (df['Clean Reads'] / df['Total Reads'] * 100).round(2))

                    for col in ['Q20 (%)', 'Q30 (%)', 'GC (%)']:
                        if col in df.columns:

                            df[col] = self._percent_to_numeric(df[col])
                            max_val = df[col].max()
                            if max_val <= 1:
                                df[col] = (df[col] * 100).round(2)

                    numeric_cols = df.select_dtypes(include=['float64', 'float32']).columns
                    df[numeric_cols] = df[numeric_cols].round(2)

                    rel_path = self.get_csv_relative_path(f['path'])
                    html += self.generate_table_html(df, "Clean Summary Overview", relative_path=rel_path)


        html += '''
        <div class="plain-field-desc">
            <strong>Field Descriptions:</strong><br>
            Sample: Sample name;<br>
            Total Reads: Total number of raw reads;<br>
            Clean Reads: Number of effective reads after filtering;<br>
            Discard Reads: Number of discarded reads;<br>
            Effective Rate (%): Percentage of Clean Reads in Total Reads;<br>
            Q20 (%): Percentage of bases with Phred quality score > 20;<br>
            Q30 (%): Percentage of bases with Phred quality score > 30;<br>
            GC (%): Percentage of GC bases;
        </div>
        '''
        return html
        
    def process_count_summary(self):
        
        files = list(self.data_dir.glob('*.countsummary.csv'))
        if not files:
            return ''

        html = '''
        <h3>Sample Read Statistics</h3>
        <p class="para-no-indent">
            Extract sgRNA sequences from reads, align to sgRNA library reference, and summarize alignment rates, sgRNA/gene counts, coverage and uniformity.
        </p>

        '''
        for f in files:
            df = self.read_csv(str(f))
            if df is not None:

                df = self._add_depth_statistics(df)

                if 'Percentage' in df.columns:
                    df = df.rename(columns={'Percentage': 'Mapping Rate (%)'})

                zerocounts_idx = df.columns.get_loc('Zerocounts')
                df.insert(zerocounts_idx + 1, 'Coverage Rate (%)', ((df['TotalsgRNAs'] - df['Zerocounts']) / df['TotalsgRNAs'] * 100).round(2))

                for col in ['Mapping Rate (%)']:
                    if col in df.columns:
                        df[col] = self._percent_to_numeric(df[col])
                        max_val = df[col].max()
                        if max_val <= 1:
                            df[col] = (df[col] * 100).round(2)

                numeric_cols = df.select_dtypes(include=['float64', 'float32']).columns
                df[numeric_cols] = df[numeric_cols].round(2)

                rel_path = self.get_csv_relative_path(str(f))
                html += self.generate_table_html(df, f.name.replace('.csv', '') + " Data Overview", relative_path=rel_path)
        

        html += '''
        <div class="plain-field-desc">
            <strong>Field Descriptions:</strong><br>
            Label: Sample name;<br>
            Reads: Total number of gRNA reads;<br>
            Mapped: Reads perfectly aligned to gRNA library;<br>
            Mapping Rate (%): Alignment rate;<br>
            TotalsgRNAs: Total gRNAs in library;<br>
            Zerocounts: Undetected gRNAs (Reads = 0);<br>
            Coverage Rate (%): Percentage of detected gRNAs;<br>
            Totalgenes: Total genes in gRNA library;<br>
            Zerogenes: Undetected genes;<br>
            GiniIndex: Uniformity of gRNA reads (0=uniform, 1=uneven);<br>
            Grna_mean_depth: Average gRNA sequencing depth;<br>
            Max_Depth: Maximum gRNA sequencing depth;<br>
            Median_depth: Median gRNA sequencing depth;
        </div>
        '''
        return html
    
    def _add_depth_statistics(self, df):
        
        import numpy as np
        

        count_files = list(self.data_dir.glob('*.count.csv'))
        if not count_files:
            return df
        
        count_df = self.read_csv(str(count_files[0]))
        if count_df is None or count_df.empty:
            return df
        

        labels = df['Label'].tolist()

        sample_cols = [col for col in count_df.columns if col not in ['sgRNA', 'Gene', 'Sequence']]
        

        grna_mean_depth = []
        max_depth = []
        median_depth = []
        
        for label in labels:

            if label in sample_cols:
                col_data = count_df[label].dropna()
                try:
                    counts = col_data.astype(float)
                    grna_mean_depth.append(round(counts.mean(), 2))
                    max_depth.append(round(counts.max(), 2))
                    median_depth.append(round(counts.median(), 2))
                except:
                    grna_mean_depth.append(0)
                    max_depth.append(0)
                    median_depth.append(0)
            else:
                grna_mean_depth.append(0)
                max_depth.append(0)
                median_depth.append(0)
        

        df['Grna_mean_depth'] = grna_mean_depth
        df['Max_Depth'] = max_depth
        df['Median_depth'] = median_depth
        
        return df
        
    def process_correlation(self):
        
        files = list(self.data_dir.glob('correlation.csv'))
        if not files:
            return ''

        html = '<h3>Sample Correlation Analysis</h3>'
        for f in files:
            df = self.read_csv(str(f))
            if df is not None:

                df = df.rename(columns=lambda c: 'Sample' if str(c).startswith('Unnamed') else c)

                numeric_cols = df.select_dtypes(include=['float64', 'float32']).columns
                df[numeric_cols] = df[numeric_cols].round(2)

                rel_path = self.get_csv_relative_path(str(f))
                html += self.generate_table_html(df, "Sample Correlation Matrix", relative_path=rel_path)
        return html
        
    def process_images(self, category):
        
        images = self.image_files.get(category, [])
        if not images:
            return ''
            
        html = f'<h3>{category} Image Gallery</h3>'
        html += self.generate_image_selector(images, f"img_{category.replace(' ', '_')}", "")
        return html
        
    def generate_html(self):
        
        self.scan_files()
        

        css_dir = self.output_dir / 'css'
        js_dir = self.output_dir / 'js'
        
        css_dir.mkdir(parents=True, exist_ok=True)
        js_dir.mkdir(parents=True, exist_ok=True)
        

        self.copy_images_to_output()
        

        self.copy_csv_to_output()
        

        self._write_css_files(css_dir)
        

        self._write_js_files(js_dir)
        

        html = self._generate_html_content()
        

        output_file = self.output_dir / 'report.html'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)
            
        print(f"Report generated: {output_file}")
        return output_file
    
    def _write_css_files(self, css_dir):
        
        style_css = self._get_style_css()
        with open(css_dir / 'style.css', 'w', encoding='utf-8') as f:
            f.write(style_css)
            
        with open(css_dir / 'base.css', 'w', encoding='utf-8') as f:
            f.write(self._get_base_css())
            
        with open(css_dir / 'gallery.css', 'w', encoding='utf-8') as f:
            f.write(self._get_gallery_css())
    
    def _write_js_files(self, js_dir):
        
        with open(js_dir / 'common.js', 'w', encoding='utf-8') as f:
            f.write(self._get_common_js())
            
        with open(js_dir / 'scrolltop.js', 'w', encoding='utf-8') as f:
            f.write(self._get_scrolltop_js())
        

        self._copy_library_files(js_dir)
    
    def _copy_library_files(self, target_dir):
        

        script_dir = Path(__file__).parent
        

        possible_paths = [
            script_dir / 'resources',
            script_dir.parent / 'resources',
        ]
        
        ref_dir = None
        for p in possible_paths:
            if p.exists():
                ref_dir = p
                break
        
        if ref_dir is None:
            print(f"Warning: resources folder not found.")
            return
        
        files_to_copy = [
            ('js/jquery-3.3.1.min.js', 'js/jquery-3.3.1.min.js'),
            ('js/jquery-ui.min.js', 'js/jquery-ui.min.js'),
            ('js/jquery.tocify.min.js', 'js/jquery.tocify.min.js'),
            ('js/bootstrap-4.3.1.min.js', 'js/bootstrap.min.js'),
            ('js/fancybox/jquery.fancybox-1.3.4.js', 'js/fancybox/jquery.fancybox-1.3.4.js'),
            ('js/fancybox/jquery.fancybox-1.3.4.pack.js', 'js/fancybox/jquery.fancybox-1.3.4.pack.js'),
            ('js/fancybox/jquery.mousewheel-3.0.4.pack.js', 'js/fancybox/jquery.mousewheel-3.0.4.pack.js'),
            ('css/jquery.tocify.css', 'css/jquery.tocify.css'),
            ('css/jquery-ui.css', 'css/jquery-ui.css'),
            ('css/bootstrap-4.3.1.min.css', 'css/bootstrap.min.css'),
            ('css/jquery.fancybox-1.3.4.css', 'css/jquery.fancybox-1.3.4.css'),
        ]
        
        for src_rel, dst_rel in files_to_copy:
            src_path = ref_dir / src_rel
            if src_path.exists():
                dst_path = target_dir.parent / dst_rel
                dst_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_path, dst_path)
    
    def _get_style_css(self):
        
        return '''/* ========== Cover page: wide-screen horizontal layout, left-text right-image ========== */
.report-cover {
    width: 100%;
    background-color: #fff;
    margin-bottom: 40px;
    box-sizing: border-box;
}
/* Cover content width: 1200px, same as body container, for wide-screen horizontal layout */
.report-cover-inner {
    max-width: 1200px;
    margin: 0 auto;
    width: 100%;
    box-sizing: border-box;
    padding: 0 24px;
}

/* Top: logo.png on the left */
.cover-header {
    display: flex;
    justify-content: flex-start;
    align-items: flex-start;
    padding: 20px 0 12px;
    background: #ffffff;
}
.cover-logo img {
    height: auto;
    max-height: 64px;
    width: auto;
    max-width: 100%;
    display: block;
    object-fit: contain;
}
/* Main: horizontal left-right layout, left-text right-image */
.cover-body {
    background-color: #ffffff;
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    padding: 0 0 8px;
    gap: 40px;
    min-height: 420px;
}
/* Left: title + red badge, left-aligned */
.cover-body-upper {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    justify-content: center;
    flex: 0 0 auto;
    padding: 0;
    margin-bottom: 0;
    box-sizing: border-box;
}
.cover-center-block {
    text-align: left;
    width: auto;
    max-width: 100%;
    margin-top: 0;
    margin-bottom: 0;
    padding-top: 0;
    padding-bottom: 0;
}
.cover-main-title {
    margin: 0 0 0.14em 0;
    font-size: clamp(56px, 7vw, 100px);
    font-weight: 800;
    color: #111111;
    letter-spacing: 0.04em;
    line-height: 1.02;
}
.cover-title-badge {
    display: inline-block;
    position: relative;
    z-index: 1;
    margin-bottom: 0;
    padding: 0.6em 1.8em;
    min-width: 0;
    font-size: clamp(18px, 2.5vw, 28px);
    font-weight: 700;
    color: #ffffff;
    background: #d81e31;
    border-radius: 999px;
    letter-spacing: 0.35em;
    text-indent: 0.35em;
}
/* Right: background illustration, positioned in the right half */
.cover-artwork {
    flex: 1 1 auto;
    min-width: 0;
    max-width: 55%;
    height: auto;
    display: block;
    margin-top: 0;
    margin-bottom: 0;
    object-fit: contain;
    object-position: center center;
}
/* Bottom-left: protocol number */
.cover-footer {
    padding: 0 0 16px;
    background: #ffffff;
}
.cover-protocol {
    font-size: 18px;
    font-weight: 700;
    color: #000000;
    letter-spacing: 0.02em;
}

@media (max-width: 768px) {
    .report-cover-inner {
        padding: 0 16px;
        max-width: 100%;
    }
    .cover-header {
        padding: 16px 0 10px;
    }
    /* Small screens: fall back to vertical stacking */
    .cover-body {
        flex-direction: column;
        align-items: flex-start;
        gap: 20px;
        min-height: auto;
    }
    .cover-body-upper {
        align-items: flex-start;
    }
    .cover-center-block {
        text-align: left;
        margin-top: 16px;
    }
    .cover-main-title {
        font-size: clamp(42px, 10vw, 72px);
    }
    .cover-artwork {
        max-width: 100%;
        width: 100%;
    }
    .cover-protocol {
        font-size: 15px;
    }
}

/* Base style reset */
html, body, div, ul, ol {
    margin: 0;
    padding: 0;
}

body {
    color: #3E3A39;
    font-family: 'Source Sans 3', 'Noto Sans SC', 'Microsoft YaHei', 'PingFang SC', sans-serif;
    font-size: 14px;
    line-height: 1.6;
    background: #FFFFFF;
}

a {
    color: #da1e33;
    text-decoration: none;
}

a:hover {
    text-decoration: underline;
}

/* Fixed top navigation */
.fixed-top-nav {
    position: fixed;
    top: 0;
    left: 0;
    width: 50%;
    z-index: 1000;
    background: #F3F3F3;
    border-bottom: 1px solid #eee;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.nav-table {
    background-image: -moz-linear-gradient(top, #EEEEEE, #FFFFFF);
    background-image: -webkit-gradient(linear, left top, left bottom, color-stop(0, #EEEEEE), color-stop(1, #FFFFFF));
    filter: progid:DXImageTransform.Microsoft.gradient(startColorstr='#EEEEEE', endColorstr='#FFFFFF', GradientType='0');
}

.nav-logo {
    height: 40px;
}

.nav-divider {
    margin: 5px;
    border-left: 1px solid #DCDCDC;
    height: 30px;
}

/* ========== Sidebar TOC: Quick Navigation card ========== */
.toc-sidebar {
    position: fixed;
    left: 16px;
    top: 16px;
    width: 240px;
    max-height: calc(100vh - 72px);
    z-index: 100;
    display: flex;
    flex-direction: column;
    background: #ffffff;
    border-radius: 10px;
    box-shadow: 0 4px 24px rgba(15, 23, 42, 0.08), 0 2px 10px rgba(15, 23, 42, 0.06);
    overflow: hidden;
}

.toc-sidebar-header {
    position: relative;
    flex-shrink: 0;
    padding: 14px 18px;
    background: #475569;
    color: #ffffff;
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.02em;
    overflow: hidden;
}

.toc-sidebar-title {
    position: relative;
    z-index: 1;
}

.toc-sidebar-header-icon {
    position: absolute;
    right: -6px;
    top: 50%;
    transform: translateY(-50%);
    width: 64px;
    height: 64px;
    opacity: 0.14;
    color: #ffffff;
    pointer-events: none;
}

.toc-sidebar-header-icon svg {
    width: 100%;
    height: 100%;
    display: block;
}

.toc-sidebar-body {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    overflow-x: hidden;
    padding: 8px 0 14px;
}

/* tocify embedded in sidebar: override plugin default fixed/border */
.toc-sidebar .tocify {
    position: relative !important;
    left: auto !important;
    top: auto !important;
    width: 100% !important;
    max-height: none !important;
    height: auto !important;
    margin: 0 !important;
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
    border-radius: 0 !important;
    box-shadow: none !important;
}

.toc-sidebar .tocify ul,
.toc-sidebar .tocify li {
    line-height: 1.45;
    font-size: 14px;
}

.toc-sidebar .tocify ul a {
    text-decoration: none;
    display: block;
    padding: 0;
    border: none;
}

.toc-sidebar .tocify ul a:hover {
    text-decoration: none;
}

/* Level 1 (h2): default gray-blue text */
.toc-sidebar .tocify-header > .tocify-item > a {
    color: #5c6b7a;
    font-weight: 400;
}

.toc-sidebar .tocify-header > .tocify-item {
    padding: 10px 18px;
    margin: 2px 0;
}

.toc-sidebar .tocify-header > .tocify-item.active {
    background: #DFE7F0;
    font-weight: 700;
}

.toc-sidebar .tocify-header > .tocify-item.active > a {
    color: #000000;
    font-weight: 700;
}

/* When a sub-section item is active, parent level-1 still shows highlight */
.toc-sidebar .tocify-header:has(.tocify-subheader li.active) > li.tocify-item:first-of-type {
    background: #DFE7F0;
}

.toc-sidebar .tocify-header:has(.tocify-subheader li.active) > li.tocify-item:first-of-type > a {
    color: #000000;
    font-weight: 700;
}

/* Level 2 (h3): indented */
.toc-sidebar .tocify-subheader .tocify-item {
    padding: 8px 18px 8px 32px;
    margin: 0;
}

.toc-sidebar .tocify-subheader .tocify-item > a {
    color: #3e3a39;
    font-weight: 400;
    font-size: 13px;
}

.toc-sidebar .tocify-subheader .tocify-item.active > a {
    color: #da1e33;
    font-weight: 600;
}

.toc-sidebar .tocify-header .tocify-item,
.toc-sidebar .tocify-subheader .tocify-item {
    border-radius: 0;
}

.toc-sidebar .tocify > ul.tocify-header.nav {
    padding-left: 0;
    margin-bottom: 0;
}

.toc-sidebar .tocify > ul.tocify-header + ul.tocify-header {
    margin-top: 6px;
}

/* Main content: symmetric margins for visual centering */
.main-content {
    margin-left: 280px;  /* Make room for left sidebar */
    margin-right: 280px; /* Right side keeps equal margin to force centering */
    padding-top: 30px;
    min-height: 100vh;
}

/* Content container: limit max width */
.report-container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 20px;
}

/* When screen < 1600px, shrink right margin to prioritize content width */
@media (max-width: 1600px) {
    .main-content {
        margin-right: 30px;
    }
}

/* Mobile/small screen: hide sidebar, reduce side margins */
@media (max-width: 768px) {
    .toc-sidebar {
        display: none !important;
    }
    .main-content {
        margin-left: 15px;
        margin-right: 15px;
    }
    .report-container {
        padding: 0;
    }
}

/* Report header: title + info cards */
.report-header {
    margin-bottom: 2rem;
}

.report-title {
    text-align: center;
    color: #000000;
    font-size: 30px;
    font-weight: bold;
    margin: 30px 0 20px 0;
}

/* Bottom to top: #DFE7F0 at bottom, fading to white */
.report-header-box {
    padding: 28px 40px;
    background: linear-gradient(to top, #DFE7F0 0%, #ffffff 100%);
    border-radius: 8px;
    box-sizing: border-box;
}

.report-meta-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    grid-template-rows: auto auto;
    gap: 18px 40px;
}

.report-meta-row {
    display: flex;
    align-items: baseline;
    gap: 8px;
    white-space: nowrap;
}

.report-meta-label {
    font-size: 14px;
    color: #000000;
    line-height: 1.5;
    flex-shrink: 0;
}

.report-meta-value {
    font-size: 14px;
    color: #000000;
    font-weight: 500;
    line-height: 1.5;
    word-break: break-word;
}

@media (max-width: 768px) {
    .report-meta-grid {
        grid-template-columns: 1fr;
        gap: 20px;
    }
    .report-header-box {
        padding: 20px 24px;
    }
}

/* Section styles */
.report-section {
    margin-bottom: 40px;
}

.report-section h2 {
    color: #da1e33;
    font-size: 24px;
    margin-bottom: 20px;
    padding-bottom: 10px;
    /* Bottom green line moved to .section-title-modern, no longer conflicts */
}

/* Modern section title */
h2.section-title-modern {
    display: flex;
    align-items: center;
    font-size: 24px;
    font-weight: bold;
    color: #333;
    margin: 30px 0 20px 0;
    border-bottom: none !important;
    padding-bottom: 0;
}

h2.section-title-modern .num-box {
    background-color: #da1e33;
    color: white;
    width: 32px;
    height: 32px;
    display: inline-flex;
    justify-content: center;
    align-items: center;
    margin-right: 15px;
    font-size: 20px;
    flex-shrink: 0;
}

.report-section h3 {
    color: #222;
    font-size: 18px;
    margin: 20px 0 15px 0;
    padding-left: 10px;
    border-left: 4px solid #da1e33;
    font-weight: bold;
}

.report-section h4 {
    color: #000;
    font-size: 15px;
    margin: 15px 0 10px 0;
    font-weight: bold;
    text-indent: 0;
}

/* Paragraph styles */
.paragraph {
    text-indent: 2em;
    line-height: 1.8;
    margin: 10px 0;
}

/* ---------- Project overview specific styles ---------- */

/* Paragraph (no first-line indent) */
.para-no-indent {
    text-indent: 0;
    line-height: 1.8;
    color: #3E3A39;
    margin: 10px 0;
}

/* Red entry title (Technical Overview) */
.title-bar-red {
    border-left: 4px solid #da1e33;
    padding-left: 10px;
    font-size: 20px;
    font-weight: bold;
    color: #333;
    margin: 25px 0 15px 0;
}

/* Numbered box title (Experimental Workflow) */
.title-num-block {
    display: flex;
    align-items: center;
    font-size: 20px;
    font-weight: bold;
    margin: 30px 0 20px 0;
}

.title-num-block span {
    background-color: #da1e33;
    color: white;
    width: 28px;
    height: 28px;
    display: inline-flex;
    justify-content: center;
    align-items: center;
    margin-right: 12px;
    font-size: 16px;
    line-height: 1;
}

/* Red secondary title (1.1 Library Preparation etc.) */
.subtitle-red,
h4.subtitle-red {
    color: #da1e33;
    font-size: 16px;
    margin: 20px 0 10px 0;
    padding-left: 10px;
    border-left: 3px solid #da1e33;
    font-weight: bold;
}

/* Black tertiary title (for div, e.g. GSEA subsection title) */
.subtitle-black {
    color: #000;
    font-size: 15px;
    font-weight: bold;
    margin: 15px 0 10px 0;
}

/* h4 tertiary title (1.3.1 etc.) — indentation controlled by outer .sub-content-block */
h4.subtitle-black {
    color: #000;
    font-size: 15px;
    font-weight: bold;
    margin: 15px 0 10px 0;
    text-indent: 0;
}

/* Indented content block — wraps sub-content that needs overall indentation */
.sub-content-block {
    padding-left: 2em;
}

/* Rounded info box (fastq description box) */
.rounded-info-box {
    border: 1px solid #ccc;
    border-radius: 12px;
    padding: 20px;
    margin: 20px 0;
    background: #fff;
    overflow: hidden;
}

/* Report content images: auto-fit container width, prevent narrow-screen overflow */
.report-section img {
    max-width: 100%;
    height: auto;
}

/* Project overview unstyled list */
.overview-list {
    list-style: none;
    margin: 10px 0 10px 0;
    padding: 0;
}

.overview-list li {
    position: relative;
    padding-left: 18px;
    line-height: 1.9;
    color: #3E3A39;
    margin-bottom: 6px;
}

.overview-list li::before {
    content: "·";
    position: absolute;
    left: 0;
    color: #3E3A39;
    font-weight: bold;
}

/* Light gray formula box */
.gray-formula-box {
    background: #f4f5f7;
    padding: 15px 20px;
    border-radius: 4px;
    margin: 15px 0;
    font-family: Arial, sans-serif;
    color: #333;
    line-height: 2;
}

/* Modern Image Selector outer frame */
.modern-img-group {
    border: 2px solid #858d98;
    border-radius: 16px;
    margin-bottom: 30px;
    overflow: hidden;
    background: #fff;
}

/* Modern image group header with tabs */
.modern-tab-header {
    background: #858d98;
    border-radius: 16px 16px 0 0;
    display: flex;
    padding: 0 20px;
    align-items: flex-end;
    overflow-x: auto;
}

.modern-tab-item {
    color: #d1d4d7;
    padding: 15px 20px;
    font-size: 16px;
    cursor: pointer;
    transition: all 0.3s;
    white-space: nowrap;
}

.modern-tab-item:hover {
    color: #fff;
}

.modern-tab-item.active {
    color: #fff;
    font-weight: bold;
}

.modern-tab-content {
    display: none;
    padding: 20px;
    background: #fff;
    border-radius: 0 0 16px 16px;
    text-align: center;
}

.modern-tab-content.active {
    display: block;
}

/* Modern Image Selector title bar */
.modern-img-header {
    background: #858d98;
    color: #fff;
    padding: 12px 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 16px;
}

.modern-img-header .badge {
    background: rgba(0,0,0,0.2);
    padding: 2px 12px;
    border-radius: 12px;
    font-size: 13px;
}

/* Modern Image Selector content area */
.modern-img-body {
    display: flex;
    padding: 20px;
    gap: 20px;
    background: #fff;
}

/* Modern Image Gallery (left) */
.modern-img-view {
    flex: 1;
    text-align: center;
}

.modern-img-view img {
    max-width: 100%;
    max-height: 450px;
    object-fit: contain;
}

/* Modern image button list (right) */
.modern-img-list {
    width: 300px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    flex-shrink: 0;
    max-height: 450px;
    overflow-y: auto;
}

/* Modern capsule button */
.modern-img-btn {
    padding: 12px 20px;
    background: #f4f5f7;
    border-radius: 12px;
    cursor: pointer;
    text-align: center;
    color: #555;
    transition: all 0.3s;
    font-size: 14px;
}

.modern-img-btn:hover {
    background: #e8e9ea;
}

.modern-img-btn.active {
    background: #da1e33;
    color: #fff;
    font-weight: bold;
}

/* Stacked layout content area */
.modern-img-body-stacked {
    padding: 20px;
    background: #fff;
    text-align: center;
}

.modern-img-body-stacked .image-tabs-wrapper {
    margin-bottom: 20px;
    border-bottom: 1px solid #eee;
    padding-bottom: 15px;
}

/* Plain text description field */
.plain-field-desc {
    font-size: 13px;
    color: #555;
    line-height: 1.8;
    margin-top: 15px;
}

/* Divider line */
hr {
    border: none;
    height: 1px;
    line-height: 1px;
    background: #E5E5E5;
    margin-bottom: 20px;
    padding: 0;
}

/* Table styles - gy class */
.gy {
    font-family: 'Source Sans 3', 'Noto Sans SC', 'Microsoft YaHei', 'PingFang SC', sans-serif;
    width: auto;
    min-width: 100%;
    border-collapse: collapse;
    margin: 15px auto;
}

/* Fixed column width table styles */
.gy.fixed-first-col {
    table-layout: fixed;
    width: auto;
    min-width: 100%;
}

/* Fixed column width table column width settings */
.gy.fixed-first-col th:first-child,
.gy.fixed-first-col td:first-child {
    width: 40ch;
    min-width: 40ch;
    max-width: 40ch;
    overflow: hidden;
    text-overflow: ellipsis;
}

/* Header style: red background, white text, white dividers */
.gy th {
    font-size: 1em;
    border: 2px solid #ffffff;
    padding: 12px 15px;
    text-align: center;
    word-break: keep-all;
    white-space: nowrap;
    background-color: #da1e33;
    color: #ffffff;
    font-weight: 500;
}

/* Data cells: pure white dividers */
.gy td {
    font-size: 1em;
    border: 2px solid #ffffff;
    padding: 10px 15px;
    text-align: center;
    word-break: keep-all;
    white-space: nowrap;
    color: #333333;
}

/* Odd row background: very light gray */
.gy tr:nth-child(odd) {
    background: #f8f9fa;
}

/* Even row background: light gray-blue */
.gy tr:nth-child(even) {
    background: #e2e6ea;
}

/* Row hover highlight */
.gy tr:hover td {
    background: #d4d9df;
    transition: background 0.3s ease;
}

/* Table responsive */
.table-responsive {
    overflow-x: auto;
    margin: 15px 0;
}

.table {
    margin-bottom: 0;
}

/* ========== Image Selector styles ========== */
.image-selector-container {
    margin: 20px 0;
}

/* Group card */
.image-group-card {
    background: #fff;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    margin-bottom: 15px;
    overflow: hidden;
}

.image-group-header {
    background: linear-gradient(135deg, #da1e33 0%, #b01828 100%);
    color: white;
    padding: 12px 20px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: space-between;
    transition: background 0.3s ease;
}

.image-group-header:hover {
    background: linear-gradient(135deg, #b01828 0%, #8a1220 100%);
}

.group-title {
    font-size: 16px;
    font-weight: 600;
}

.group-badge {
    background: rgba(255,255,255,0.2);
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 12px;
}

.group-toggle {
    transition: transform 0.3s ease;
}

.group-toggle.collapsed {
    transform: rotate(-90deg);
}

.image-group-content {
    padding: 15px;
    background: #fafafa;
}

.image-group-content.collapsed {
    display: none;
}

/* Thumbnail list */
.image-tabs-wrapper {
    margin-bottom: 15px;
    border-bottom: 2px solid #e0e0e0;
    padding-bottom: 10px;
}

.image-tab-list {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    list-style: none;
    padding: 0;
    margin: 0;
}

.image-tab-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 8px 12px;
    background: #fff;
    border: 2px solid #e0e0e0;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.3s ease;
    min-width: 100px;
    max-width: 120px;
}

.image-tab-item:hover {
    border-color: #da1e33;
    transform: translateY(-2px);
    box-shadow: 0 4px 8px rgba(0,0,0,0.1);
}

.image-tab-item.active {
    border-color: #da1e33;
    background: #fceaea;
    box-shadow: 0 2px 8px rgba(218,30,51,0.3);
}

.image-thumbnail {
    width: 80px;
    height: 50px;
    object-fit: contain;
    border-radius: 4px;
    margin-bottom: 5px;
    background: #f0f0f0;
}

.image-tab-label {
    font-size: 11px;
    color: #666;
    text-align: center;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    max-width: 100px;
}

.image-tab-item.active .image-tab-label {
    color: #da1e33;
    font-weight: 600;
}

/* Image Gallery */
.image-viewer {
    text-align: center;
    background: #fff;
    padding: 15px;
    border-radius: 8px;
    border: 1px solid #e0e0e0;
    max-height: none;
    overflow: visible;
}

.image-viewer img {
    max-width: 100%;
    max-height: 450px;
    cursor: pointer;
    transition: transform 0.3s ease;
    border-radius: 4px;
}

/* Image container - supports double-click zoom */
.image-container {
    display: block;
    text-align: center;
    width: 100%;
}

.image-container img {
    max-width: 100%;
    max-height: 450px;
    cursor: zoom-in;
    object-fit: contain;
}

.image-container.fullscreen-div {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 9999;
    background: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: zoom-out;
}

.image-container.fullscreen-div img {
    width: auto;
    height: auto;
    max-width: 90vw;
    max-height: 90vh;
    cursor: zoom-out;
}

/* Left-right layout styles */
.image-side-by-side {
    display: flex;
    background: #fafafa;
    padding: 15px;
    gap: 15px;
}

.image-viewer-large {
    flex: 1;
    background: #fff;
    padding: 10px;
    border-radius: 8px;
    border: 1px solid #e0e0e0;
    text-align: center;
}

.image-viewer-large img {
    max-width: 100%;
    max-height: 400px;
    height: 400px;
    object-fit: contain;
    cursor: pointer;
}

.image-viewer-large .tab-pane {
    display: none;
}

.image-viewer-large .tab-pane.active {
    display: block;
}

.image-list-sidebar {
    width: 180px;
    flex-shrink: 0;
    background: #fff;
    border-radius: 8px;
    border: 1px solid #e0e0e0;
    max-height: 420px;
    overflow-y: auto;
}

.image-name-list {
    list-style: none;
    padding: 0;
    margin: 0;
}

.image-name-item {
    padding: 10px 15px;
    border-bottom: 1px solid #f0f0f0;
    cursor: pointer;
    transition: all 0.2s ease;
    font-size: 13px;
    color: #666;
}

.image-name-item:hover {
    background: #fceaea;
    color: #da1e33;
}

.image-name-item.active {
    background: #da1e33;
    color: #fff;
    font-weight: 600;
}

/* Responsive - small screen stacked layout */
@media (max-width: 768px) {
    .image-side-by-side {
        flex-direction: column;
    }
    
    .image-list-sidebar {
        width: 100%;
        max-height: 200px;
    }

    /* Modern image selector: narrow screen switches to stacked layout, images full width, options wrap below */
    .modern-img-body {
        flex-direction: column;
    }
    .modern-img-list {
        width: 100%;
        flex-direction: row;
        flex-wrap: wrap;
        max-height: none;
        overflow-x: auto;
    }
}

.image-viewer img:hover {
    transform: scale(1.02);
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
}

/* Fullscreen image */
.fullscreen-div {
    z-index: 9999;
    position: fixed;
    top: 0;
    bottom: 0;
    left: 0;
    right: 0;
    margin: auto;
    background: rgba(0,0,0,0.9);
    display: flex;
    align-items: center;
    justify-content: center;
}

.fullscreen-img {
    max-width: 95vw;
    max-height: 95vh;
    cursor: pointer;
}

/* Back-to-top button */
#goTopBtn {
    position: fixed;
    text-align: center;
    line-height: 30px;
    width: 40px;
    height: 40px;
    bottom: 35px;
    right: 20px;
    cursor: pointer;
    background: #F7F7F7;
    border: 1px solid #D1D1D1;
    border-radius: 50%;
    transition: all 0.3s ease;
    z-index: 1000;
}

#goTopBtn:hover {
    background: #da1e33;
    transform: translateY(-3px);
    box-shadow: 0 4px 8px rgba(0,0,0,0.2);
}

#goTopBtn:hover svg path {
    fill: #ffffff;
}

/* Statistics metric cards */
.stat-card {
    background: linear-gradient(135deg, #da1e33 0%, #b01828 100%);
    color: white;
    padding: 20px;
    border-radius: 8px;
    text-align: center;
    margin-bottom: 15px;
}

.stat-card .stat-value {
    font-size: 28px;
    font-weight: bold;
}

.stat-card .stat-label {
    font-size: 14px;
    opacity: 0.9;
}

.stat-card.secondary {
    background: linear-gradient(135deg, #539A34 0%, #3d7a28 100%);
}

.stat-card.accent {
    background: linear-gradient(135deg, #A7C942 0%, #8fa832 100%);
}

/* Table search box */
.table-search {
    margin-bottom: 10px;
}

.table-search input {
    max-width: 300px;
    padding: 6px 12px;
    border: 1px solid #ced4da;
    border-radius: 4px;
}

.table-search input:focus {
    border-color: #da1e33;
    box-shadow: 0 0 0 0.2rem rgba(3, 110, 184, 0.25);
}

/* Table numeric filter */
.table-filters {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 10px;
    padding: 10px;
    background: #f8f9fa;
    border-radius: 4px;
}

.table-filter-item {
    display: flex;
    align-items: center;
    gap: 5px;
}

.filter-label {
    font-size: 12px;
    color: #333;
    white-space: nowrap;
}

.filter-input {
    width: 80px !important;
    padding: 4px 8px !important;
    font-size: 12px !important;
    border: 1px solid #ced4da !important;
    border-radius: 4px !important;
}

.filter-input:focus {
    border-color: #da1e33 !important;
    box-shadow: 0 0 0 0.2rem rgba(218, 30, 51, 0.25) !important;
}

.filter-separator {
    color: #666;
    font-size: 12px;
}

/* Table filter button */
.table-filter-btn-container {
    display: inline-block;
    margin-bottom: 10px;
    margin-left: 10px;
}

.table-filter-btn-container .btn-primary {
    background: linear-gradient(135deg, #da1e33 0%, #b01828 100%);
    border: none;
}

.table-filter-btn-container .btn-primary:hover {
    background: linear-gradient(135deg, #b01828 0%, #8a1220 100%);
}

.filter-icon {
    margin-right: 5px;
}

.filter-count {
    display: inline-block;
    background: #da1e33;
    color: white;
    border-radius: 10px;
    padding: 2px 8px;
    font-size: 12px;
    margin-left: 5px;
}

/* Filter modal styles */
.filter-modal {
    display: none;
    position: fixed;
    z-index: 9999;
    left: 0;
    top: 0;
    width: 100%;
    height: 100%;
    background-color: rgba(0, 0, 0, 0.5);
    animation: fadeIn 0.3s;
}

@keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}

.filter-modal-content {
    background-color: #fff;
    margin: 5% auto;
    padding: 0;
    border-radius: 8px;
    width: 90%;
    max-width: 700px;
    max-height: 80vh;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
}

.filter-modal-header {
    background: linear-gradient(135deg, #da1e33 0%, #b01828 100%);
    color: white;
    padding: 15px 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.filter-modal-header h4 {
    margin: 0;
    font-size: 18px;
}

.filter-modal-close {
    color: white;
    font-size: 28px;
    font-weight: bold;
    cursor: pointer;
    line-height: 1;
}

.filter-modal-close:hover {
    color: #ff6b6b;
}

.filter-modal-body {
    padding: 20px;
    overflow-y: auto;
    flex: 1;
}

.filter-logic-section {
    margin-bottom: 20px;
    padding: 15px;
    background: #f8f9fa;
    border-radius: 6px;
}

.filter-logic-section label {
    font-weight: 600;
    color: #333;
    margin-bottom: 10px;
    display: block;
}

.filter-logic-buttons {
    display: flex;
    gap: 20px;
}

.filter-radio {
    display: flex;
    align-items: center;
    cursor: pointer;
    font-weight: normal !important;
}

.filter-radio input {
    margin-right: 8px;
    width: 16px;
    height: 16px;
    accent-color: #da1e33;
}

.filter-conditions {
    min-height: 100px;
}

.filter-condition {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 12px;
    background: #fff;
    border: 1px solid #e0e0e0;
    border-radius: 6px;
    margin-bottom: 10px;
    flex-wrap: wrap;
}

.filter-condition select,
.filter-condition input {
    padding: 6px 10px;
    border: 1px solid #ced4da;
    border-radius: 4px;
    font-size: 13px;
}

.filter-condition select {
    min-width: 120px;
}

.filter-condition input[type="number"] {
    width: 100px;
}

.filter-condition input[type="text"] {
    width: 120px;
}

.filter-condition .operator-select {
    width: 80px;
}

.filter-condition .remove-condition {
    background: none;
    border: none;
    color: #dc3545;
    font-size: 20px;
    cursor: pointer;
    padding: 0 5px;
    margin-left: auto;
}

.filter-condition .remove-condition:hover {
    color: #c82333;
}

.filter-actions {
    display: flex;
    gap: 10px;
    margin-top: 15px;
}

.filter-modal-footer {
    padding: 15px 20px;
    background: #f8f9fa;
    border-top: 1px solid #e0e0e0;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.filter-result-count {
    color: #da1e33;
    font-weight: 600;
}

.filter-modal-buttons {
    display: flex;
    gap: 10px;
}

.filter-modal-buttons .btn-primary {
    background: linear-gradient(135deg, #da1e33 0%, #b01828 100%);
    border: none;
}

.filter-modal-buttons .btn-primary:hover {
    background: linear-gradient(135deg, #b01828 0%, #8a1220 100%);
}

/* Column sort indicator */
th {
    position: relative;
}
th .sort-indicator {
    position: absolute;
    margin-left: 4px;
    opacity: 0.3;
}

th .sort-indicator::before {
    content: "↕";
}

th.sorted-asc .sort-indicator::before {
    content: "↑";
    opacity: 1;
    color: #da1e33;
}

th.sorted-desc .sort-indicator::before {
    content: "↓";
    opacity: 1;
    color: #da1e33;
}

/* ========== Notebook/narrow screen: fixed tables switch to horizontal scroll ========== */
@media (max-width: 1400px) {
    /* Enable horizontal scroll, inertia scrolling, bottom space for scrollbar */
    .table-responsive {
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        margin: 8px 0;
        padding-bottom: 4px;
    }

}

/* Phone/tablet portrait adaptation */
@media (max-width: 768px) {
    /* Horizontal scroll container: enable iOS inertia scroll, bottom space for scrollbar */
    .table-responsive {
        overflow-x: auto;
        -webkit-overflow-scrolling: touch;
        margin: 8px 0;
        padding-bottom: 4px;
    }

    /* Reduce table font size and padding; keep cells no-wrap, scroll horizontally on overflow */
    .gy {
        margin: 8px auto;
    }
    .gy th {
        font-size: 0.85em;
        padding: 8px 8px;
    }
    .gy td {
        font-size: 0.82em;
        padding: 6px 8px;
    }

    /* Toolbar: remove desktop negative margin offset, switch to vertical stacked full width */
    .modern-table-toolbar {
        flex-direction: column;
        align-items: stretch;
        gap: 8px;
        margin-top: 0;
        margin-bottom: 8px;
    }
    .modern-search {
        width: 100%;
    }
    .modern-search input {
        width: 100%;
        box-sizing: border-box;
    }
    .modern-filter-btn {
        justify-content: center;
    }

    /* Pagination controls: vertically centered stacked, enlarge click area */
    .table-pagination {
        flex-direction: column;
        align-items: stretch;
        gap: 8px;
        padding: 8px 10px;
    }
    .pagination-info {
        text-align: center;
        font-size: 12px;
    }
    .pagination-controls {
        justify-content: center;
        flex-wrap: wrap;
    }
    .page-num {
        min-width: 36px;
        height: 36px;
        font-size: 14px;
    }
    .page-arrow {
        min-width: 36px;
        font-size: 16px;
        text-align: center;
    }
    .page-nav {
        padding: 6px 8px;
        font-size: 14px;
        text-align: center;
    }

    /* Table title/download link smaller font */
    .name_table {
        margin: 6px 0 2px 0;
    }
    .table-caption-link {
        font-size: 14px;
    }
    .table-caption-link .download-icon svg {
        width: 16px;
        height: 16px;
    }
}

/* Table pagination styles —— new minimalist style */
.table-pagination {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 15px;
    background: #f5f5f5;
    border-radius: 4px;
    margin-top: 10px;
}

.pagination-info {
    color: #888;
    font-size: 13px;
}

.pagination-controls {
    display: flex;
    align-items: center;
    gap: 6px;
}

/* Prev / Next text buttons */
.page-nav {
    font-size: 13px;
    color: #555;
    cursor: pointer;
    user-select: none;
    padding: 2px 4px;
}
.page-nav:hover {
    color: #222;
}
.page-nav.disabled {
    color: #bbb;
    cursor: default;
    pointer-events: none;
}

/* < > arrows */
.page-arrow {
    font-size: 14px;
    color: #555;
    cursor: pointer;
    user-select: none;
    padding: 2px 4px;
    font-family: monospace;
}
.page-arrow:hover {
    color: #222;
}
.page-arrow.disabled {
    color: #bbb;
    cursor: default;
    pointer-events: none;
}

/* Page number container */
.page-nums {
    display: flex;
    align-items: center;
    gap: 4px;
}

/* Single page number */
.page-num {
    display: inline-flex;
    justify-content: center;
    align-items: center;
    min-width: 28px;
    height: 28px;
    font-size: 13px;
    color: #555;
    cursor: pointer;
    user-select: none;
    border-radius: 4px;
    transition: all 0.15s ease;
}
.page-num:hover {
    color: #222;
    background: #e8e8e8;
}

/* Active page: light gray-blue box + red number */
.page-num.active {
    background: #e3edf5;
    color: #da1e33;
    font-weight: 600;
    cursor: default;
}

/* Modern table toolbar container */
.modern-table-toolbar {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    gap: 15px;
    margin-bottom: 15px;
    margin-top: -40px;
}

/* Modern search box */
.modern-search {
    position: relative;
    display: inline-flex;
    align-items: center;
}
.modern-search svg {
    position: absolute;
    left: 14px;
    width: 16px;
    height: 16px;
    fill: #333;
}
.modern-search input {
    background: #e6e9ec;
    border: none;
    border-radius: 20px;
    padding: 8px 15px 8px 36px;
    font-size: 14px;
    color: #333;
    width: 260px;
    outline: none;
    transition: all 0.3s;
}
.modern-search input:focus {
    background: #dce0e5;
    box-shadow: 0 0 0 2px rgba(218, 30, 51, 0.15);
}

/* Modern filter button */
.modern-filter-btn {
    display: inline-flex;
    align-items: center;
    background: #f0f2f5;
    border: none;
    border-radius: 20px;
    padding: 8px 18px;
    font-size: 14px;
    color: #555;
    cursor: pointer;
    transition: all 0.3s;
}
.modern-filter-btn svg {
    width: 16px;
    height: 16px;
    margin-right: 6px;
    fill: #666;
}
.modern-filter-btn:hover {
    background: #e6e9ec;
    color: #333;
}
.filter-count-badge {
    background: #da1e33;
    color: white;
    border-radius: 10px;
    padding: 1px 6px;
    font-size: 12px;
    margin-left: 6px;
    display: none;
}

/* Table title and download link styles */
.name_table {
    margin: 10px 0 2px 0;
    text-align: left;
}

.table-caption-link {
    display: inline-flex;
    align-items: center;
    color: #333333;
    text-decoration: none;
    font-size: 16px;
    font-weight: 500;
    transition: all 0.3s ease;
}

.table-caption-link .download-text {
    text-decoration: underline;
    text-decoration-color: #cccccc;
    text-underline-offset: 3px;
    text-decoration-thickness: 1px;
}

.table-caption-link:hover .download-text {
    color: #da1e33;
    text-decoration-color: #da1e33;
}

.table-caption-link .download-icon {
    margin-right: 8px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
}

.table-caption-link .download-icon svg {
    fill: #da1e33;
    width: 20px;
    height: 20px;
}

/* Statistics grid */
.stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 15px;
    margin: 20px 0;
}

/* Print styles */
/* ========== 打印 / 导出 PDF：显示修复（不改变展示内容量） ========== */
@page {
    size: A4 portrait;
    /* 上下边距 10mm 低于 Chrome 页眉页脚渲染阈值，可去掉文件源 URL / 日期 / 页码；@page 边距每页生效 */
    margin: 10mm 8mm;
}

@media print {
    /* 保留背景色；表头同时改用深字浅底，避免白字消失 */
    html, body {
        -webkit-print-color-adjust: exact !important;
        print-color-adjust: exact !important;
    }
    body {
        background: #fff !important;
        padding: 0 !important;
    }

    /* 屏幕专用控件不打印（分页控件、选项卡标签保持原有显示） */
    .toc-sidebar,
    .fixed-top-nav,
    #goTopBtn,
    .modern-table-toolbar,
    .filter-modal,
    .sort-indicator,
    .download-icon,
    .image-tabs-wrapper,
    .image-list-sidebar,
    .group-toggle,
    .button_prev,
    .button_next {
        display: none !important;
    }

    /* 取消正文左右留白 */
    .main-content,
    .report-container {
        margin: 0 !important;
        padding: 0 !important;
        max-width: none !important;
        width: 100% !important;
        min-height: 0 !important;
    }

    /* 解除滚动 / 固定高度容器的裁剪，避免数据框右侧列被切掉 */
    .table-responsive,
    .modern-img-group,
    .modern-img-view,
    .modern-img-list,
    .tab-content,
    .image-viewer,
    .image-viewer-large,
    .image-container,
    .image-group-card,
    .image-group-content,
    .image-selector-container,
    .report-section,
    .report-section-wrap,
    .stats-grid {
        overflow: visible !important;
        max-height: none !important;
        box-shadow: none !important;
    }

    /* ---------- 数据表：不裁列、表头跨页重复 ---------- */
    .table-responsive {
        width: 100% !important;
        margin: 6px 0 10px !important;
    }
    table {
        width: 100% !important;
        min-width: 0 !important;
        max-width: 100% !important;
        table-layout: fixed !important;
        border-collapse: collapse !important;
    }
    table.gy,
    table.table,
    table.data-table {
        font-size: 8pt !important;
        line-height: 1.3 !important;
        break-inside: auto !important;
    }
    table th,
    table td,
    .gy th,
    .gy td,
    .data-table th,
    .data-table td {
        white-space: normal !important;
        word-break: break-word !important;
        overflow-wrap: anywhere !important;
        overflow: visible !important;
        text-overflow: clip !important;
        width: auto !important;
        min-width: 0 !important;
        max-width: none !important;
        padding: 2px 3px !important;
        border: 1px solid #9aa3ad !important;
        vertical-align: middle !important;
    }
    .gy.fixed-first-col {
        width: 100% !important;
        min-width: 0 !important;
        table-layout: fixed !important;
    }
    .gy.fixed-first-col th:first-child,
    .gy.fixed-first-col td:first-child {
        width: auto !important;
        min-width: 0 !important;
        max-width: none !important;
    }

    thead,
    table thead {
        display: table-header-group !important;
        background: #eef1f4 !important;
        color: #1f2933 !important;
    }
    tfoot {
        display: table-footer-group !important;
    }
    table thead th,
    .gy th {
        background: #eef1f4 !important;
        color: #1f2933 !important;
        font-weight: 700 !important;
        text-align: center !important;
        border: 1px solid #7d8791 !important;
    }
    table tbody tr,
    table thead tr {
        break-inside: avoid !important;
        page-break-inside: avoid !important;
    }

    /* 图片维持原有展示方式，仅保证不被页面边界裁掉 */
    img,
    svg {
        max-width: 100% !important;
    }
    .image-container.fullscreen-div {
        position: static !important;
        background: transparent !important;
        display: block !important;
    }

    h1, h2, h3, h4,
    .section-title-modern,
    .subtitle-red,
    .subtitle-black {
        break-after: avoid !important;
        page-break-after: avoid !important;
    }
    a {
        color: #1f2933 !important;
        text-decoration: none !important;
    }
}

/* Highlight untranslated Chinese text in report */
.untranslated-highlight {
    background-color: #ffeb3b;
    color: #000;
    padding: 0 2px;
    border-radius: 2px;
    border: 1px solid #f44336;
    cursor: help;
}
'''
    
    def _get_base_css(self):
        
        return '''/* Base CSS - base styles */

a, img {
    border-style: none;
    outline: none !important
}

body {
    font-size: 14px;
    padding: 12px;
    font-family: 'Source Sans 3', 'Noto Sans SC', 'Microsoft YaHei', 'PingFang SC', sans-serif;
}

h1 {
    font-size: 30px;
    text-align: center;
}

h2 {
    font-size: 24px;
}

h3 {
    font-size: 18px;
    text-indent: 0.5em;
}

h4 {
    font-size: 16px;
    text-indent: 1em;
}

p.head {
    text-align: right;
    color: grey;
    font-family: 'Noto Sans SC', 'Source Han Sans SC', 'Microsoft YaHei', 'PingFang SC', sans-serif;
}

p.paragraph {
    text-indent: 2em;
    line-height: 1.5;
}

p.center {
    text-align: center;
}

img.normal {
    height: auto;
    width: 100%;
    margin: auto;
}

table {
    font-family: 'Noto Sans SC', 'Source Han Sans SC', 'Microsoft YaHei', 'PingFang SC', sans-serif;
    font-size: 14px;
    width: 100%;
    border-collapse: collapse;
    text-align: center;
    padding: 3px 10px 2px 10px;
}

#goTopBtn {
    position: fixed;
    text-align: center;
    line-height: 30px;
    width: 30px;
    bottom: 35px;
    height: 33px;
    font-size: 12px;
    cursor: pointer;
    right: 0px;
}

.bs-docs-qa {
    position: relative;
    margin: 15px 0;
    padding: 19px 19px 14px;
    background-color: #fff;
    border: 1px solid #ddd;
    border-radius: 4px;
}

.alert-qa {
    background-color: #eeeeee;
    border-color: #dddddd;
}
'''
        
    def _get_gallery_css(self):
        
        return '''/* Gallery CSS - Image Gallery styles */

.button_prev {
    display: block;
    position: absolute;
    opacity: .8;
    cursor: pointer;
    width: 50px;
    height: 50px;
    top: 200px;
    left: 20px;
    z-index: 99;
}

.button_prev:hover {
    opacity: 1;
}

.button_next {
    display: block;
    position: absolute;
    opacity: .8;
    cursor: pointer;
    width: 50px;
    height: 50px;
    top: 200px;
    right: 20px;
    z-index: 99;
}

.button_next:hover {
    opacity: 1;
}

.list-group {
    height: 400px;
    overflow-y: auto;
}

.list-group-item {
    height: 40px;
    line-height: 1;
    margin-bottom: 0;
}

.img-gallery {
    height: 450px;
    display: block;
    margin: auto;
    user-select: none;
    border: none;
}

.fullscreen-div {
    z-index: 9999;
    position: fixed;
    top: 0;
    bottom: 0;
    left: 0;
    right: 0;
    margin: auto;
    background: rgba(0,0,0,0.8);
}

.fullscreen-img {
    z-index: 9999;
    height: 100%;
}

.gallery-row {
    height: 500px;
}
'''
    
    def _get_common_js(self):
        
        return '''// JavaScript Document
$(function(){
    // Menu interaction
    $('.main_menu li:eq(1)').on('mouseenter', function(){
        $('#menu_list').show();                                         
    });
    $('#menu_list').on('mouseleave', function(){
        $('#menu_list').hide();                                         
    });
    $('.main_menu li:eq(1)').on('mouseleave', function(){
        $('#menu_list').hide();                                         
    });

    // Collapsible menu
    $('.close').on('click',function(){
        $('.main_menu').fadeOut();
        $(this).removeClass("close").addClass("open");
    })
    $('.open').on('click',function(){
        $('.main_menu').fadeIn();
        $(this).removeClass("open").addClass("close");
    })
});

// Switch image group (collapse panel)
function toggleImageGroup(groupId) {
    var content = document.getElementById('group_' + groupId);
    var toggle = document.getElementById('toggle_' + groupId);
    
    if (content.classList.contains('collapsed')) {
        content.classList.remove('collapsed');
        toggle.classList.remove('collapsed');
    } else {
        content.classList.add('collapsed');
        toggle.classList.add('collapsed');
    }
}

// Switch image (maintain scroll position)
function switchImage(element, category, index) {
    // Remove all active classes
    var tabList = element.parentElement.querySelectorAll('.image-tab-item');
    tabList.forEach(function(item) {
        item.classList.remove('active');
    });
    
    // Add active class to current element
    element.classList.add('active');
    
    // Hide all tab-panes
    var contentContainer = document.getElementById(category + 'Content');
    if (contentContainer) {
        var panes = contentContainer.querySelectorAll('.tab-pane');
        panes.forEach(function(pane) {
            pane.classList.remove('show', 'active');
        });
        
        // Show currently selected tab-pane
        var targetPane = document.getElementById(category + '-' + index);
        if (targetPane) {
            targetPane.classList.add('show', 'active');
        }
    }
    
    // Stop event bubbling
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
}

// Left-right layout switch image
function switchImageSideBySide(element, category, index) {
    // Remove all active classes
    var listItems = element.parentElement.querySelectorAll('.modern-img-btn');
    listItems.forEach(function(item) {
        item.classList.remove('active');
    });

    // Add active class to current element
    element.classList.add('active');

    // Hide all tab-panes
    var viewer = element.closest('.modern-img-body').querySelector('.modern-img-view');
    var panes = viewer.querySelectorAll('.tab-pane');
    panes.forEach(function(pane) {
        pane.classList.remove('show', 'active');
    });

    // Show currently selected tab-pane
    var targetPane = document.getElementById(category + '-' + index);
    if (targetPane) {
        targetPane.classList.add('show', 'active');
    }

    // Stop event bubbling
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
}

// Fullscreen image switch (double-click zoom / cancel zoom)
function toggleFullscreen(container) {
    if (container.classList.contains('fullscreen-div')) {
        container.classList.remove('fullscreen-div');
    } else {
        container.classList.add('fullscreen-div');
    }
}

// Click enlarged image to close
$(document).on('click', '.fullscreen-div', function(e) {
    if (e.target === this || e.target.tagName === 'IMG') {
        $(this).removeClass('fullscreen-div');
    }
});

// ========== Table search and sort functions ==========

// Table pagination function
var MAX_ROWS_PER_PAGE = 10;

// Search table by column
function searchTableByColumn(tableId) {
    var input = document.getElementById(tableId + '_search');
    var filter = input.value.toUpperCase();
    var tbody = document.getElementById(tableId + '_body');
    if (!tbody) return;
    
    var tr = tbody.getElementsByTagName('tr');
    var filteredData = [];
    
    for (var i = 0; i < tr.length; i++) {
        var display = 'none';
        var td = tr[i].getElementsByTagName('td');
        for (var j = 0; j < td.length; j++) {
            if (td[j]) {
                var txtValue = td[j].textContent || td[j].innerText;
                if (txtValue.toUpperCase().indexOf(filter) > -1) {
                    display = '';
                    break;
                }
            }
        }
        tr[i].style.display = display;
        if (display === '') {
            filteredData.push(tr[i].outerHTML);
        }
    }
    
    // Save filtered data
    window.tableFilteredData[tableId] = filter ? filteredData : null;
    
    // Reset to first page
    window.tablePage[tableId] = 1;
    
    // Update pagination info
    updatePaginationDisplay(tableId);
    
    // Re-sort if sorting exists
    var sortCol = window.tableSortCol[tableId];
    if (sortCol !== undefined && sortCol >= 0) {
        sortTableByColumn(tableId, sortCol);
    }
}

// Sort table by column
function sortTableByColumn(tableId, colIndex) {
    // Get all data (including filtered data)
    var data = window.tableData[tableId];
    var filteredData = window.tableFilteredData[tableId];
    var allData = filteredData || data;
    if (!allData || allData.length === 0) return;
    
    // Initialize sort state
    if (typeof window.tableSortCol[tableId] === 'undefined') {
        window.tableSortCol[tableId] = -1;
    }
    if (typeof window.tableSortDir[tableId] === 'undefined') {
        window.tableSortDir[tableId] = 'asc';
    }
    
    // Get current sort direction
    var currentSortCol = window.tableSortCol[tableId];
    var currentSortDir = window.tableSortDir[tableId];
    
    // Toggle sort direction if clicking same column
    if (currentSortCol === colIndex) {
        window.tableSortDir[tableId] = currentSortDir === 'asc' ? 'desc' : 'asc';
    } else {
        window.tableSortCol[tableId] = colIndex;
        window.tableSortDir[tableId] = 'asc';
    }
    
    var sortDir = window.tableSortDir[tableId];
    
    // Update header sort indicator
    updateSortIndicators(tableId, colIndex, sortDir);
    
    // Convert HTML string array to object array for sorting
    var rows = [];
    for (var i = 0; i < allData.length; i++) {
        var tempDiv = document.createElement('div');
        tempDiv.innerHTML = '<table><tbody>' + allData[i] + '</tbody></table>';
        var tr = tempDiv.querySelector('tr');
        if (tr) {
            var tdList = tr.getElementsByTagName('td');
            if (tdList.length > colIndex) {
                rows.push({
                    html: allData[i],
                    colValue: tdList[colIndex].textContent.trim()
                });
            }
        }
    }
    
    if (rows.length === 0) return;
    
    // Sort
    rows.sort(function(a, b) {
        var aVal = a.colValue;
        var bVal = b.colValue;
        
        // Try numeric sort
        var aNum = parseFloat(aVal);
        var bNum = parseFloat(bVal);
        
        if (!isNaN(aNum) && !isNaN(bNum)) {
            return sortDir === 'asc' ? aNum - bNum : bNum - aNum;
        }
        
        // String sort
        aVal = aVal.toLowerCase();
        bVal = bVal.toLowerCase();
        
        if (sortDir === 'asc') {
            return aVal.localeCompare(bVal);
        } else {
            return bVal.localeCompare(aVal);
        }
    });
    
    // Save sorted complete data
    var sortedData = rows.map(function(row) {
        return row.html;
    });
    
    // Update data store
    if (filteredData) {
        window.tableFilteredData[tableId] = sortedData;
    } else {
        window.tableData[tableId] = sortedData;
    }
    
    // Show first page (after sorting)
    goToPage(tableId, 1);
}

// Update sort indicator
function updateSortIndicators(tableId, colIndex, sortDir) {
    var table = document.getElementById(tableId);
    if (!table) return;
    
    var headers = table.querySelectorAll('th');
    headers.forEach(function(th, index) {
        th.classList.remove('sorted-asc', 'sorted-desc');
        if (index === colIndex) {
            th.classList.add(sortDir === 'asc' ? 'sorted-asc' : 'sorted-desc');
        }
    });
}

// Update pagination display
function updatePaginationDisplay(tableId) {
    var tbody = document.getElementById(tableId + '_body');
    if (!tbody) return;

    var tr = tbody.getElementsByTagName('tr');
    var visibleCount = 0;
    for (var i = 0; i < tr.length; i++) {
        if (tr[i].style.display !== 'none') {
            visibleCount++;
        }
    }

    var data = window.tableData[tableId];
    var filteredData = window.tableFilteredData[tableId];
    var displayData = filteredData || data;
    var totalRows = displayData ? displayData.length : 0;
    var meta = window._tableMeta && window._tableMeta[tableId];
    var maxRows = (meta ? meta.maxRows : null) || window.tableMaxRows[tableId] || 10;
    var totalPages = Math.ceil(totalRows / maxRows) || 1;
    var current = window.tablePage[tableId] || 1;
    if (current > totalPages) current = totalPages;
    if (current < 1) current = 1;

    var pagination = document.getElementById(tableId + '_pagination');
    if (!pagination) return;

    // Update left info
    var infoSpan = pagination.querySelector('.pagination-info');
    if (infoSpan) {
        if (filteredData) {
            infoSpan.textContent = 'Filtered  ' + totalRows + ' rows';
        } else {
            infoSpan.textContent = 'Total ' + totalRows + ' rows';
        }
    }

    // Update page number and button status
    if (typeof renderPageNumbers === 'function') {
        renderPageNumbers(tableId, totalPages, current);
    }
    var prevNav = pagination.querySelector('.prev-nav');
    var prevArrow = pagination.querySelector('.page-arrow-prev');
    var nextArrow = pagination.querySelector('.page-arrow-next');
    var nextNav = pagination.querySelector('.next-nav');
    if (prevNav) prevNav.classList.toggle('disabled', current <= 1);
    if (prevArrow) prevArrow.classList.toggle('disabled', current <= 1);
    if (nextArrow) nextArrow.classList.toggle('disabled', current >= totalPages);
    if (nextNav) nextNav.classList.toggle('disabled', current >= totalPages);
}

function renderPageNumbers(tableId, totalPages, current) {
    var container = document.getElementById(tableId + '_pageNums');
    if (!container) return;

    if (totalPages <= 1) {
        container.innerHTML = '';
        return;
    }

    // Calculate displayed page number range (max 5)
    var start = Math.max(1, current - 2);
    var end = Math.min(totalPages, current + 2);
    // Adjust to always show 5 (if enough total)
    if (end - start < 4) {
        if (start === 1) {
            end = Math.min(totalPages, start + 4);
        } else {
            start = Math.max(1, end - 4);
        }
    }

    var html = '';
    for (var i = start; i <= end; i++) {
        var cls = (i === current) ? 'page-num active' : 'page-num';
        html += '<span class=\"' + cls + '\" onclick=\"goToPage(\\'' + tableId + '\\', ' + i + ')\">' + i + '</span>';
    }
    container.innerHTML = html;
}

function goToPage(tableId, pageNum) {
    var data = window.tableData[tableId];
    if (!data) return;

    var filteredData = window.tableFilteredData[tableId];
    var displayData = filteredData || data;

    var meta = window._tableMeta && window._tableMeta[tableId];
    var maxRows = (meta ? meta.maxRows : null) || window.tableMaxRows[tableId] || 10;
    var totalPages = Math.ceil(displayData.length / maxRows) || 1;

    // If current page out of range, adjust to last page
    if (pageNum > totalPages) {
        pageNum = totalPages;
    }
    if (pageNum < 1) {
        pageNum = 1;
    }

    var tbody = document.getElementById(tableId + '_body');
    if (!tbody) return;

    var start = (pageNum - 1) * maxRows;
    var end = Math.min(start + maxRows, displayData.length);

    // Show current page data
    tbody.innerHTML = displayData.slice(start, end).join('');

    // Update page number
    window.tablePage[tableId] = pageNum;

    // Render page number buttons
    if (typeof renderPageNumbers === 'function') {
        renderPageNumbers(tableId, totalPages, pageNum);
    }

    // Update Prev/Next and arrows disabled state
    var pagination = document.getElementById(tableId + '_pagination');
    if (pagination) {
        var prevNav = pagination.querySelector('.prev-nav');
        var prevArrow = pagination.querySelector('.page-arrow-prev');
        var nextArrow = pagination.querySelector('.page-arrow-next');
        var nextNav = pagination.querySelector('.next-nav');
        if (prevNav) prevNav.classList.toggle('disabled', pageNum === 1);
        if (prevArrow) prevArrow.classList.toggle('disabled', pageNum === 1);
        if (nextArrow) nextArrow.classList.toggle('disabled', pageNum >= totalPages);
        if (nextNav) nextNav.classList.toggle('disabled', pageNum >= totalPages);
    }

    // Update left info
    var infoSpan = pagination ? pagination.querySelector('.pagination-info') : null;
    if (infoSpan) {
        var totalRows = filteredData ? filteredData.length : (data ? data.length : 0);
        var s = (pageNum - 1) * maxRows + 1;
        var e = Math.min(pageNum * maxRows, totalRows);
        if (filteredData) {
            infoSpan.textContent = 'Filtered  ' + totalRows + '  rows, showing  ' + s + '-' + e + ' rows';
        } else {
            infoSpan.textContent = 'Total ' + totalRows + '  rows, showing  ' + s + '-' + e + ' rows';
        }
    }

    // Maintain scroll position
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
}

function prevPage(tableId) {
    var current = window.tablePage[tableId] || 1;
    if (current > 1) goToPage(tableId, current - 1);
}

function nextPage(tableId) {
    var data = window.tableData[tableId];
    var filteredData = window.tableFilteredData[tableId];
    var displayData = filteredData || data;
    if (!displayData) return;
    var meta = window._tableMeta && window._tableMeta[tableId];
    var maxRows = (meta ? meta.maxRows : null) || window.tableMaxRows[tableId] || 10;
    var totalPages = Math.ceil(displayData.length / maxRows) || 1;
    var current = window.tablePage[tableId] || 1;
    if (current < totalPages) goToPage(tableId, current + 1);
}

// Tooltip initialization
$(function () {
    $('[data-toggle="tooltip"]').tooltip();
});

// ========== Multi-condition Filter function ==========

// Open filter modal
function openFilterModal(tableId) {
    var modal = document.getElementById(tableId + '_filter_modal');
    if (modal) {
        modal.style.display = 'block';
        // If no condition, add an empty condition
        var conditionsContainer = document.getElementById(tableId + '_filter_conditions');
        if (conditionsContainer && conditionsContainer.children.length === 0) {
            addFilterCondition(tableId);
        }
    }
}

// Close filter modal
function closeFilterModal(tableId) {
    var modal = document.getElementById(tableId + '_filter_modal');
    if (modal) {
        modal.style.display = 'none';
    }
}

// Add filter condition
function addFilterCondition(tableId) {
    var conditionsContainer = document.getElementById(tableId + '_filter_conditions');
    var templateSelect = document.getElementById(tableId + '_field_template');

    // Max 6 conditions can be added
    if (conditionsContainer.children.length >= 6) {
        alert('Maximum of 6 filter conditions allowed.');
        return;
    }

    var conditionId = Date.now();
    var fieldOptions = templateSelect ? templateSelect.innerHTML : '';

    var conditionHtml = `
        <div class="filter-condition" id="${tableId}_condition_${conditionId}">
            <select class="field-select" onchange="updateOperatorOptions('${tableId}', '${conditionId}')">
                ${fieldOptions}
            </select>
            <select class="operator-select">
                <option value=">">></option>
                <option value=">=">>=</option>
                <option value="<"><</option>
                <option value="<="><=</option>
                <option value="=">=</option>
                <option value="|x|>">|x|></option>
            </select>
            <input type="text" class="value-input" placeholder="Value">
            <button class="remove-condition" onclick="removeFilterCondition('${tableId}', '${conditionId}')">&times;</button>
        </div>
    `;

    conditionsContainer.insertAdjacentHTML('beforeend', conditionHtml);

    // Update first field operator options
    updateOperatorOptions(tableId, conditionId);
}

// Remove filter condition
function removeFilterCondition(tableId, conditionId) {
    var condition = document.getElementById(tableId + '_condition_' + conditionId);
    if (condition) {
        condition.remove();
    }
}

// Update operator options by field type
function updateOperatorOptions(tableId, conditionId) {
    var condition = document.getElementById(tableId + '_condition_' + conditionId);
    if (!condition) return;

    var fieldSelect = condition.querySelector('.field-select');
    var operatorSelect = condition.querySelector('.operator-select');
    var valueInput = condition.querySelector('.value-input');

    if (!fieldSelect || !operatorSelect || !valueInput) return;

    var selectedOption = fieldSelect.options[fieldSelect.selectedIndex];
    var fieldType = selectedOption ? selectedOption.getAttribute('data-type') : 'text';

    // Clear operators
    operatorSelect.innerHTML = '';

    if (fieldType === 'numeric') {
        // Numeric type: supports >, >=, <, <=, =, |x|>
        operatorSelect.innerHTML = `
            <option value=">">></option>
            <option value=">=">>=</option>
            <option value="<"><</option>
            <option value="<="><=</option>
            <option value="=">=</option>
            <option value="|x|>">|x|></option>
        `;
        valueInput.type = 'text';
        valueInput.placeholder = 'Value';
    } else {
        // Text type, only supports =
        operatorSelect.innerHTML = `<option value="=">=</option>`;
        valueInput.type = 'text';
        valueInput.placeholder = 'Text';
    }
}

// Clear all filter conditions
function clearAllFilters(tableId) {
    var conditionsContainer = document.getElementById(tableId + '_filter_conditions');
    if (conditionsContainer) {
        conditionsContainer.innerHTML = '';
    }

    // Clear search box
    var searchInput = document.getElementById(tableId + '_search');
    if (searchInput) {
        searchInput.value = '';
    }

    // Reset filter count
    var filterCount = document.getElementById(tableId + '_filter_count');
    if (filterCount) {
        filterCount.style.display = 'none';
        filterCount.textContent = '0';
    }

    // Reset filter result count
    var resultCount = document.getElementById(tableId + '_filter_result_count');
    if (resultCount) {
        resultCount.textContent = '';
    }

    // Reset data to original data
    window.tableFilteredData[tableId] = null;
    window.tableSearchTerm[tableId] = '';
    window.activeFilters[tableId] = [];

    // Reset to first page
    window.tablePage[tableId] = 1;

    // Update display
    updatePaginationDisplay(tableId);
    goToPage(tableId, 1);
}

// Apply filter 
function applyFilters(tableId) {
    var conditionsContainer = document.getElementById(tableId + '_filter_conditions');
    var logicRadios = document.querySelector('input[name="' + tableId + '_logic"]:checked');
    var logic = logicRadios ? logicRadios.value : 'AND';

    // Get search keyword
    var searchInput = document.getElementById(tableId + '_search');
    var searchTerm = searchInput ? searchInput.value.trim().toUpperCase() : '';

    // Collect filter conditions
    var conditions = [];
    if (conditionsContainer) {
        var conditionDivs = conditionsContainer.querySelectorAll('.filter-condition');
        conditionDivs.forEach(function(cond) {
            var fieldSelect = cond.querySelector('.field-select');
            var operatorSelect = cond.querySelector('.operator-select');
            var valueInput = cond.querySelector('.value-input');

            if (fieldSelect && operatorSelect && valueInput) {
                var fieldIndex = parseInt(fieldSelect.value);
                var fieldName = fieldSelect.options[fieldSelect.selectedIndex].text;
                var operator = operatorSelect.value;
                var value = valueInput.value.trim();

                if (value !== '') {
                    conditions.push({
                        fieldIndex: fieldIndex,
                        fieldName: fieldName,
                        operator: operator,
                        value: value
                    });
                }
            }
        });
    }

    // Save active filter conditions
    window.activeFilters[tableId] = conditions;

    // Get original data
    var data = window.tableData[tableId];
    var allRowsData = data || [];

    // Filter result
    var filteredData = [];

    for (var i = 0; i < allRowsData.length; i++) {
        var rowHtml = allRowsData[i];
        var tempDiv = document.createElement('div');
        tempDiv.innerHTML = '<table><tbody>' + rowHtml + '</tbody></table>';
        var tr = tempDiv.querySelector('tr');

        if (!tr) continue;

        var tdList = tr.getElementsByTagName('td');

        // Check search keyword
        var searchMatch = true;
        if (searchTerm !== '') {
            searchMatch = false;
            var rowText = rowHtml.toUpperCase();
            if (rowText.indexOf(searchTerm) > -1) {
                searchMatch = true;
            }
        }

        // Check filter conditions
        var filterMatch = true;
        if (conditions.length > 0) {
            if (logic === 'AND') {
                // AND logic: all conditions must be met
                filterMatch = conditions.every(function(cond) {
                    return checkCondition(tdList, cond);
                });
            } else {
                // OR logic: any condition can be met
                filterMatch = conditions.some(function(cond) {
                    return checkCondition(tdList, cond);
                });
            }
        }

        // Combined judgment
        if (searchMatch && filterMatch) {
            filteredData.push(rowHtml);
        }
    }

    // Save filtered data
    window.tableFilteredData[tableId] = filteredData;
    window.tableSearchTerm[tableId] = searchTerm;

    // Update filter count display
    var filterCount = document.getElementById(tableId + '_filter_count');
    if (filterCount) {
        if (conditions.length > 0 || searchTerm !== '') {
            filterCount.style.display = 'inline-block';
            filterCount.textContent = filteredData.length;
        } else {
            filterCount.style.display = 'none';
        }
    }

    // Update filter result count
    var resultCount = document.getElementById(tableId + '_filter_result_count');
    if (resultCount) {
        resultCount.textContent = 'Filter result: ' + filteredData.length + '  entries';
    }

    // Close modal
    closeFilterModal(tableId);

    // Reset to first page
    window.tablePage[tableId] = 1;

    // Update pagination info
    updatePaginationDisplay(tableId);

    // Show first page
    goToPage(tableId, 1);
}

// Check single condition match
function checkCondition(tdList, condition) {
    var fieldIndex = condition.fieldIndex;
    var operator = condition.operator;
    var value = condition.value;

    if (fieldIndex >= tdList.length) return true;

    var cellValue = tdList[fieldIndex].textContent.trim();

    // Try parse as number
    var numValue = parseFloat(cellValue);
    var numTarget = parseFloat(value);

    if (!isNaN(numValue) && !isNaN(numTarget)) {
        // Numeric comparison
        switch (operator) {
            case '>':
                return numValue > numTarget;
            case '>=':
                return numValue >= numTarget;
            case '<':
                return numValue < numTarget;
            case '<=':
                return numValue <= numTarget;
            case '=':
                return numValue === numTarget;
            case '|x|>':
                return Math.abs(numValue) > Math.abs(numTarget);
            default:
                return true;
        }
    } else {
        // Text comparison (case-insensitive)
        if (operator === '=') {
            return cellValue.toUpperCase() === value.toUpperCase();
        }
        return true;
    }
}

// Click outside modal to close
window.onclick = function(event) {
    var modals = document.querySelectorAll('.filter-modal');
    modals.forEach(function(modal) {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });
}
function filterTableByColumn(tableId, colIndex) {
    var minInput = document.getElementById(tableId + '_filter_min_' + colIndex);
    var maxInput = document.getElementById(tableId + '_filter_max_' + colIndex);
    var minVal = minInput ? parseFloat(minInput.value) : null;
    var maxVal = maxInput ? parseFloat(maxInput.value) : null;

    var data = window.tableData[tableId];
    var filteredData = [];
    var allRowsData = data || [];

    for (var i = 0; i < allRowsData.length; i++) {
        var rowHtml = allRowsData[i];
        var tempDiv = document.createElement('div');
        tempDiv.innerHTML = '<table><tbody>' + rowHtml + '</tbody></table>';
        var tr = tempDiv.querySelector('tr');
        if (tr) {
            var tdList = tr.getElementsByTagName('td');
            if (tdList.length > colIndex) {
                var cellValue = tdList[colIndex].textContent.trim();
                var numValue = parseFloat(cellValue);

                // If numeric, filter rows by range 
                if (!isNaN(numValue)) {
                    var pass = true;
                    if (minVal !== null && numValue < minVal) {
                        pass = false;
                    }
                    if (maxVal !== null && numValue > maxVal) {
                        pass = false;
                    }
                    if (pass) {
                        filteredData.push(rowHtml);
                    }
                } else {
                    // Non-numeric columns keep all rows
                    filteredData.push(rowHtml);
                }
            }
        }
    }

    // Save filtered data
    window.tableFilteredData[tableId] = filteredData.length > 0 ? filteredData : data;

    // Reset to first page
    window.tablePage[tableId] = 1;

    // Update pagination info
    updatePaginationDisplay(tableId);

    // Show first page
    goToPage(tableId, 1);
}

// Highlight paragraphs containing any Chinese text
document.addEventListener('DOMContentLoaded', function() {
    var textNodes = [];
    var walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null, false);
    while (walker.nextNode()) {
        var n = walker.currentNode;
        if (n.nodeValue && /[一-鿿]{2,}/.test(n.nodeValue)) {
            textNodes.push(n);
        }
    }
    var marked = [];
    for (var i = 0; i < textNodes.length; i++) {
        var el = textNodes[i].parentElement;
        if (el && marked.indexOf(el) === -1) {
            el.style.outline = '2px dashed #f44336';
            el.style.outlineOffset = '2px';
            el.style.backgroundColor = '#fffbe6';
            el.title = 'Contains untranslated Chinese';
            marked.push(el);
        }
    }
});

// Switch modern tab
function switchModernTab(element, targetId, groupPrefix) {
    var tabs = element.parentElement.querySelectorAll('.modern-tab-item');
    tabs.forEach(function(tab) { tab.classList.remove('active'); });
    element.classList.add('active');
    var container = element.closest('.modern-img-group');
    var contents = container.querySelectorAll('.modern-tab-content');
    contents.forEach(function(content) { content.classList.remove('active'); });
    var target = document.getElementById(targetId);
    if (target) { target.classList.add('active'); }
}

'''

    def _get_scrolltop_js(self):
        
        return '''
// Back-to-top function
function goTop() {
    $('html, body').animate({
        scrollTop: 0
    }, 300);
}

// Show/hide back-to-top button on scroll
$(window).scroll(function() {
    if ($(this).scrollTop() > 300) {
        $('#goTopBtn').fadeIn();
    } else {
        $('#goTopBtn').fadeOut();
    }
});

// Smooth scroll to anchor
$(document).on('click', 'a[href^="#"]', function(event) {
    event.preventDefault();
    var target = $(this.getAttribute('href'));
    if (target.length) {
        $('html, body').stop().animate({
            scrollTop: target.offset().top - 70
        }, 500);
    }
});
'''
    
    def _generate_html_content(self):
        
        html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <title>{self.project_name}</title>

    <!-- Google Fonts Chinese Font -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@300;400;500;700&family=Source+Sans+3:wght@300;400;500;600;700&display=swap" rel="stylesheet">

    <!-- CSS -->
    <link rel="stylesheet" href="css/bootstrap.min.css">
    <link rel="stylesheet" href="css/jquery-ui.css">
    <link rel="stylesheet" href="css/jquery.tocify.css">
    <link rel="stylesheet" href="css/jquery.fancybox-1.3.4.css" type="text/css" media="screen">
    <link rel="stylesheet" href="css/style.css">
    <link rel="stylesheet" href="css/base.css">
    <link rel="stylesheet" href="css/gallery.css">
</head>
<body>

    <!-- TOC Navigation: Quick Navigation -->
    <nav class="toc-sidebar" aria-label="Quick Navigation">
        <div class="toc-sidebar-header">
            <span class="toc-sidebar-title">Quick Navigation</span>
            <span class="toc-sidebar-header-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="currentColor" xmlns="http://www.w3.org/2000/svg"><path d="M11 21h-1l1-7H7.5c-.58 0-.57-.32-.38-.66.19-.34.05-.08.07-.12C8.48 10.94 10.42 7.54 13.01 3h1l-1 7h3.5c.49 0 .56.33.47.51l-.07.15C17.52 13.06 15.58 16.4 13 21z"/></svg>
            </span>
        </div>
        <div class="toc-sidebar-body">
            <div id="toc"></div>
        </div>
    </nav>

    <!-- Main Content Area -->
    <div id="main" class="main-content">
    <div class="report-container">

'''

        logo_src = f"data:image/png;base64,{self.cover_logo_base64}" if self.cover_logo_base64 else ""
        bg_mime = getattr(self, 'cover_bg_mime', 'image/jpeg')
        bg_src = f"data:{bg_mime};base64,{self.cover_bg_base64}" if self.cover_bg_base64 else ""
        logo_display = 'block' if self.cover_logo_base64 else 'none'
        protocol_text = f"Protocol: {self.protocol_number}" if self.protocol_number else "Protocol: ****"

        html += f'''
        <div class="report-cover">
            <div class="report-cover-inner">
            <div class="cover-header">
                <div class="cover-logo">
                    <img src="{logo_src}" alt="GeneChem" style="display: {logo_display};">
                </div>
            </div>

            <div class="cover-body">
                <div class="cover-body-upper">
                    <div class="cover-center-block">
                        <h1 class="cover-main-title">CRISPR Library</h1>
                        <div class="cover-title-badge">Analysis Report</div>
                    </div>
                </div>
                <img src="{bg_src}" alt="" class="cover-artwork">
            </div>

            <div class="cover-footer">
                <span class="cover-protocol">{protocol_text}</span>
            </div>
            </div>

            <header class="report-header">
            <div class="report-header-box">
                <div class="report-meta-grid">
                    <div class="report-meta-row">
                        <span class="report-meta-label">Project ID</span>
                        <span class="report-meta-value">{self.project_id}</span>
                    </div>
                    <div class="report-meta-row">
                        <span class="report-meta-label">Data Type</span>
                        <span class="report-meta-value">CRISPR Library Screening</span>
                    </div>
                    <div class="report-meta-row">
                        <span class="report-meta-label">Report Type</span>
                        <span class="report-meta-value">{self.project_name}</span>
                    </div>
                </div>
            </div>
            </header>
        </div>
'''

        html += self._generate_section('overview', '1 Project Summary', self._generate_overview_section())
        

        html += self._generate_section('quality-control', '2 Quality Control', self._generate_qc_section())
        

        html += self._generate_section('correlation', '3 Sample Correlation Analysis', self._generate_correlation_section())
        

        html += self._generate_section('screening', '4 Statistical Analysis', self._generate_screening_section())
        

        html += self._generate_section('rra-analysis', '5 Screening Results', self._generate_rra_section())
        

        html += self._generate_section('enrichment', '6 Enrichment Analysis', self._generate_enrichment_section())
        

        html += self._generate_section('references', '7 References', self._generate_references_section())
        

        html += '''
    </div>

    <!-- Back to Top Button -->
    <div id="goTopBtn" onclick="goTop()">
        <svg viewBox="0 0 24 24" width="30" height="30">
            <path fill="#da1e33" d="M12 4l-8 8h5v8h6v-8h5z"/>
        </svg>
    </div>

    <!-- JavaScript -->
    <script src="js/jquery-3.3.1.min.js"></script>
    <script src="js/jquery-ui.min.js"></script>
    <script src="js/jquery.tocify.min.js"></script>
    <script src="js/bootstrap.min.js"></script>
    <script type="text/javascript" src="js/fancybox/jquery.fancybox-1.3.4.pack.js"></script>
    <script type="text/javascript" src="js/fancybox/jquery.mousewheel-3.0.4.pack.js"></script>
    <script src="js/common.js"></script>
    <script src="js/scrolltop.js"></script>
    
    <script>
    $(function () {
        // Fancybox image viewer disabled, replaced by double-click zoom
        // To re-enable Fancybox, restore the code below and ensure images use data-fancybox attribute
        /*
        $("a[data-fancybox]").fancybox({
            'titlePosition': 'over',
            'cyclic': true,
            'autoScale': true,
            'transitionIn': 'elastic',
            'transitionOut': 'elastic',
            'speedIn': 300,
            'speedOut': 300,
            'overlayShow': true,
            'hideOnContentClick': false,
            'enableEscapeButton': true
        });
        */

        var options = {
            context: "#main",
            selectors: "h2,h3",
            theme: "bootstrap",
            scrollTo: 60,
            highlightSelector: "h2,h3",
            showAndHide: true,
            extendPage: false,
            showEffect: "slideDown",
            hideEffect: "slideUp",
            smoothScroll: true
        };
        var toc = $("#toc").tocify(options).data("toc-tocify");
    });
    </script>
</body>
</html>'''
        
        return html
    
    def _generate_section(self, section_id, section_title, content, use_num_box=True):
        

        parts = section_title.split(' ', 1)
        if len(parts) == 2 and parts[0].isdigit():
            if use_num_box:
                num_html = f'<span class="num-box">{parts[0]}</span>'
            else:
                num_html = f'{parts[0]} '
            text_html = parts[1]
        else:

            num_html = ''
            text_html = section_title

        return f'''
<div class="report-section-wrap">
<hr />
<section id="{section_id}" class="report-section">
    <h2 class="section-title-modern">{num_html}{" " if num_html else ""}{text_html}</h2>
    {content}
</section>
</div>
'''
    
    def _generate_overview_section(self):
        
        html = '''
        <h3>Technical Overview</h3>
        <p class="para-no-indent">
            CRISPR/Cas9 high-throughput screening enriches sgRNAs of target candidate genes through positive or negative selection, identifying genes of interest. The workflow: lentiviral library construction, virus infection, cell screening, gDNA extraction, NGS library prep, sequencing and bioinformatics analysis.
        </p>

        <h4>Main Applications of CRISPR/Cas9 High-Throughput Screening</h4>
        <ul class="overview-list">
            <li>Screening of drug targets for drugs with significant efficacy but unknown mechanisms;</li>
            <li>Exploring potential targets for tumor therapy to aid drug development;</li>
            <li>Investigating resistance genes in anti-tumor drug resistance;</li>
            <li>Identifying synthetic lethal genes for combination therapy strategies.</li>
        </ul>

        <h3>Experimental Workflow</h3>

        <h4 class="subtitle-red">1.1 Library Preparation</h4>
        <p class="para-no-indent">
            DNA samples undergo shear, end repair, A-tailing, adapter ligation, cleanup, PCR enrichment, cleanup, and QC to construct Illumina sequencing libraries.
        </p>
        <div style="margin: 20px 0; text-align: center;">
            <img src="images/flute.png" alt="Library preparation workflow" style="max-height: 500px;">
        </div>

        <h4 class="subtitle-red">1.2 Sequencing</h4>
        <p class="para-no-indent">
            Sequencing on Illumina platform. FASTQ is the output format containing read sequences and quality scores. Each read has four lines:
        </p>

        <div class="rounded-info-box">
            <div style="margin: 15px 0; text-align: center;">
                <img src="images/fastq.png" alt="Sequencing data diagram" style="max-height: 380px;">
            </div>
            <p class="para-no-indent" style="margin-top: 10px;">
            <strong>Line 1</strong>Starts with "@", contains read ID and optional description separated by a space. The ID contains colon-separated fields.
            </p>
            <p class="para-no-indent" style="margin-top: 8px;">
            <strong>Line 2</strong>Base sequence (A, T, C, G, N where N = uncertain base).
            </p>
            <p class="para-no-indent" style="margin-top: 8px;">
            <strong>Line 3</strong>Starts with "+", separates sequence from quality scores.
            </p>
            <p class="para-no-indent" style="margin-top: 8px;">
            <strong>Line 4</strong>Quality scores in ASCII format, corresponding to each base in Line 2.
            </p>
        </div>

        <h4 class="subtitle-red">1.3 Data Analysis</h4>
        <p class="para-no-indent">
            In this report, CRISPR library screening data were analyzed using MAGeCKFlute, a comprehensive computational pipeline for CRISPR screen data analysis. MAGeCKFlute integrates the core functionalities of both MAGeCK and MAGeCKFlute, enabling systematic data processing and interpretation. Specifically, it supports sgRNA‑level quality control, gene‑level positive and negative selection scoring, as well as downstream functional enrichment analysis to facilitate biological interpretation of screening results.
        </p>

        <div class="sub-content-block">
        <h4 class="subtitle-black">1.3.1 Sequencing Data QC</h4>
        <p class="para-no-indent">Quality control on raw sequencing data to remove low-quality reads and adapter contamination, yielding clean reads.</p>

        <h4 class="subtitle-black">1.3.2 Read Alignment</h4>
        <p class="para-no-indent">Align clean reads to the sgRNA library reference and count reads per sgRNA.</p>

        <h4 class="subtitle-black">1.3.3 Statistical Analysis</h4>
        <p class="para-no-indent">Statistical analysis of alignment results including mapped reads, covered sgRNAs/genes, coverage rate, and uniformity.</p>

        <h4 class="subtitle-black">1.3.4 Differential Analysis</h4>
        <p class="para-no-indent">RRA algorithm for differential analysis, identifying significantly enriched (positive) or depleted (negative) genes.</p>

        <h4 class="subtitle-black">1.3.5 Enrichment Analysis</h4>
        <p class="para-no-indent">KEGG pathway and GO enrichment analysis for significantly differential genes with visualization.</p>
        </div>
        '''
        return html
        
    def _generate_qc_section(self):
        

        html = '''
        <h3>Sequencing Quality and Error Rate Distribution</h3>
        <p class="para-no-indent">
            Sequencing error rate is related to base quality, affected by the sequencer, reagents, and sample quality. For Illumina platforms:
        </p>
        <ul class="overview-list">
            <li>First few bases typically have lower quality due to initial focusing lag of the sequencer's fluorescence sensor.</li>
            <li>Error rate increases and quality decreases as sequencing progresses due to incomplete fluorophore cleavage and de-phasing.</li>
        </ul>

        <h4>Quality Score and Error Rate Conversion</h4>
        <p class="para-no-indent">
            Base quality score (Q) and error rate (P) are related by:
        </p>
        <div class="gray-formula-box">
            <p style="margin: 5px 0;"><strong>Q = -10 × log₁₀P</strong></p>
            <p style="margin: 5px 0;"><strong>P = 10^(-Q/10)</strong></p>
        </div>

        <table class="data-table" style="width: 100%; margin: 15px 0; border-collapse: collapse;">
            <thead style="background: #da1e33; color: white;">
                <tr>
                    <th style="padding: 10px; text-align: center; border: 1px solid #ddd;">Phred Quality Score</th>
                    <th style="padding: 10px; text-align: center; border: 1px solid #ddd;">Probability of Error</th>
                    <th style="padding: 10px; text-align: center; border: 1px solid #ddd;">Base Call Accuracy</th>
                </tr>
            </thead>
            <tbody style="background: #fff5f5;">
                <tr><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">10</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">1/10</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">90%</td></tr>
                <tr><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">20</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">1/100</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">99%</td></tr>
                <tr><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">30</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">1/1000</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">99.9%</td></tr>
                <tr><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">40</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">1/10000</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">99.99%</td></tr>
                <tr><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">50</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">1/100000</td><td style="padding: 8px; text-align: center; border: 1px solid #ddd;">99.999%</td></tr>
            </tbody>
        </table>

        <h3>Raw Data Filtering</h3>
        <p class="para-no-indent">
            Raw sequencing data contains adapter-contaminated and low-quality reads. These are filtered to obtain clean reads for downstream analysis.
        </p>

        <h3>Data Processing Steps:</h3>
        <ol style="list-style-type: decimal; margin: 10px 0 10px 0; padding-left: 1.8em; line-height: 1.9; color: #3E3A39;">
            <li style="margin-bottom: 6px;">Remove read pairs with length < 50 bp;</li>
            <li style="margin-bottom: 6px;">Remove read pairs if N base ratio > 10%;</li>
            <li style="margin-bottom: 6px;">Remove read pairs with Q20 < 80% (Q20 = base quality score ≥ 20).</li>
        </ol>

        <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">

        '''


        html += self.process_clean_summary()


        if 'clean_summary' in self.image_files:
            images = self.image_files['clean_summary']
            if images:
                html += '<h3>Raw Data Quality Distribution</h3>'
                html += '''
                <p class="para-no-indent">
                    Quality distribution of raw sequencing data for each sample, including base quality and GC content distribution.
                </p>
                '''
                html += self.generate_image_selector(images, "qc_images", "QC Chart", side_by_side=True)

        return html
        
    def _generate_correlation_section(self):
        

        html = '''
        <p class="para-no-indent">
            The Pearson correlation coefficient was used to quantitatively assess the reproducibility among biological replicates.
        </p>
        <p class="para-no-indent">
           This metric evaluates the consistency of sgRNA read counts, or their normalized and derived values (e.g., log‑fold change), across independent replicate samples. The strength of correlation is represented by a color gradient, where darker shades indicate higher correlation.
        </p>

        <h4>Correlation Criteria</h4>
        <ul class="overview-list">
<li><strong>Strong:</strong> correlation coefficient > 0.8</li>
            <li><strong>Weak:</strong> correlation coefficient < 0.6</li>
            <li><strong>Quality Control (QC):</strong> Any experimental group with an intra‑group correlation coefficient lower than 0.8 was deemed to have failed quality control and was therefore excluded from subsequent analyses.</li>
        </ul>

        <hr style="margin: 25px 0; border: none; border-top: 1px solid #eee;">

        '''
        

        html += self.process_correlation()
        

        corr_imgs = []
        for dir_path, imgs in self.image_files.items():
            for img in imgs:
                if 'correlation' in img['name'].lower():
                    corr_imgs.append(img)
        
        if corr_imgs:
            html += '<h3>Correlation Heatmap</h3>'
            html += '''
            <p class="para-no-indent">
                Correlation heatmap of all samples. Darker colors indicate higher correlation between samples.
            </p>
            '''
            html += self.generate_image_selector(corr_imgs, "corr_heatmap", "Correlation Heatmap")
        
        return html
        
    def _generate_screening_section(self):
        
        html = self.process_count_summary()


        rra_imgs = self.image_files.get('RRA', [])
        mapped_imgs = [i for i in rra_imgs if 'mapped_sgrna' in i['name'].lower()]
        missed_imgs = [i for i in rra_imgs if 'missed_sgrna' in i['name'].lower()]
        gini_imgs = [i for i in rra_imgs if 'gini_ratio' in i['name'].lower()]

        density_imgs = []
        for dir_path, imgs in self.image_files.items():
            for img in imgs:
                if 'density' in img['name'].lower():
                    density_imgs.append(img)


        tabs_data = []
        if mapped_imgs:
            tabs_data.append(("Mapped sgRNA Statistics", mapped_imgs, "Displays the alignment performance of the sgRNA library, including the number of sgRNAs successfully mapped to the reference (Mapped sgRNAs), the number of sgRNAs that failed to map (Missed sgRNAs), and the distribution of sgRNA coverage as measured by the Gini coefficient."))
        if missed_imgs:
            tabs_data.append(("Missed sgRNA Statistics", missed_imgs, "Displays the distribution of sgRNAs that failed to map to the reference across individual samples. Missed sgRNAs typically arise from sequencing errors or library variations. A high proportion of missed sgRNAs may compromise the reliability of the screening results."))
        if gini_imgs:
            tabs_data.append(("Gini Coefficient Distribution", gini_imgs, "The Gini coefficient was used to assess the uniformity of sgRNA library coverage. A lower Gini coefficient indicates a more even distribution of sgRNA read counts, whereas a higher value suggests that a subset of sgRNAs is disproportionately represented, reflecting uneven library coverage. Ideally, the Gini coefficient should be below 0.2."))
        if density_imgs:
            tabs_data.append(("Density Distribution Plot", density_imgs, "Visualizes the sgRNA distribution across different experimental groups. By comparing the read count profiles between treatment and control samples, it enables assessment of screening pressure‑induced changes in sgRNA representation."))

        if tabs_data:
            html += '<h3>sgRNA Alignment Statistics</h3>'
            html += '<p class="para-no-indent">This section summarizes the alignment performance of the sgRNA library, including the number of sgRNAs successfully mapped to the reference (Mapped sgRNAs), the number of sgRNAs that failed to map (Missed sgRNAs), and the distribution of sgRNA coverage as measured by the Gini coefficient.</p>'

            html += '<div class="modern-img-group" style="margin-top:20px;">'

            html += '<div class="modern-tab-header">'
            for i, (tab_name, _, _) in enumerate(tabs_data):
                active_cls = " active" if i == 0 else ""
                target_id = f"sgrna_tab_{i}"
                html += f'<div class="modern-tab-item{active_cls}" onclick="switchModernTab(this, \'{target_id}\', \'sgrna\')">{tab_name}</div>'
            html += '</div>'


            for i, (_, imgs, desc) in enumerate(tabs_data):
                active_cls = " active" if i == 0 else ""
                target_id = f"sgrna_tab_{i}"
                html += f'<div class="modern-tab-content{active_cls}" id="{target_id}">'



                img = imgs[0]
                img_path = img.get('output_path', img['path']).replace('\\', '/')
                html += f'<div style="text-align: center;"><div class="image-container" ondblclick="toggleFullscreen(this)"><img src="{img_path}" style="max-width: 100%; max-height: 500px; object-fit: contain;"></div></div>'
                html += f'<p class="plain-field-desc" style="text-align: left; margin-top: 20px;">{desc}</p>'

                html += '</div>'

            html += '</div>'

        return html

    def _generate_rra_section(self):
        
        html = '''
        <p class="para-no-indent">
            Genes are ranked by the RRA algorithm. A lower RRA score indicates greater essentiality for cell growth.
        </p>

        '''


        rra_imgs = self.image_files.get('RRA', [])


        gene_summary_files = list(self.data_dir.glob('*.gene_summary.csv'))
        if gene_summary_files:
            gene_summary_file = gene_summary_files[0]
            df = self.read_csv(str(gene_summary_file))
            if df is not None:

                file_stem = gene_summary_file.stem


                gene_summary_rel_path = None
                for rel_path, files in self.data_files.items():
                    for f in files:
                        if f['path'] == str(gene_summary_file):

                            clean = rel_path.replace('./', '').replace('.', '').lstrip('/').strip('/')
                            gene_summary_rel_path = 'data/' + (clean + '/' if clean else '') + gene_summary_file.name
                            break
                    if gene_summary_rel_path:
                        break


                neg_cols = ['id', 'num', 'neg|score', 'neg|p-value', 'neg|fdr', 'neg|rank', 'neg|goodsgrna', 'neg|lfc']
                pos_cols = ['id', 'num', 'pos|score', 'pos|p-value', 'pos|fdr', 'pos|rank', 'pos|goodsgrna', 'pos|lfc']


                neg_cols_exist = [c for c in neg_cols if c in df.columns]
                pos_cols_exist = [c for c in pos_cols if c in df.columns]


                df_neg = df[neg_cols_exist].copy()
                df_pos = df[pos_cols_exist].copy()

                rename_dict_neg = {'neg|score': 'score', 'neg|p-value': 'p-value', 'neg|fdr': 'fdr',
                                   'neg|rank': 'rank', 'neg|goodsgrna': 'goodsgrna', 'neg|lfc': 'lfc'}
                rename_dict_pos = {'pos|score': 'score', 'pos|p-value': 'p-value', 'pos|fdr': 'fdr',
                                   'pos|rank': 'rank', 'pos|goodsgrna': 'goodsgrna', 'pos|lfc': 'lfc'}

                df_neg.rename(columns=rename_dict_neg, inplace=True)
                df_pos.rename(columns=rename_dict_pos, inplace=True)


                if 'rank' in df_neg.columns:
                    df_neg = df_neg.sort_values(by='rank', ascending=True)
                if 'rank' in df_pos.columns:
                    df_pos = df_pos.sort_values(by='rank', ascending=True)


                html += '<h3>Negative Selection Results</h3>'
                html += self.generate_table_html(df_neg, f"{file_stem} Negative Selection Gene Ranking", max_rows=10, relative_path=gene_summary_rel_path, enable_search=True, enable_filter=True, fixed_column_width=True)


                html += '''
                <p style="font-size: 12px; color: #666; margin-top: 10px;">
                    <strong>Field Descriptions:</strong><br>
                    id: Gene name;<br>
                    num: Number of sgRNAs for this gene;<br>
                    score: Negative selection RRA score;<br>
                    p-value: Negative selection p-value;<br>
                    fdr: Negative selection FDR;<br>
                    rank: Negative selection rank;<br>
                    goodsgrna: Number of effective sgRNAs;<br>
                    lfc: Log2 fold change (negative selection).
                </p>
                '''


                rankview_neg_imgs = [i for i in rra_imgs if 'rankview_negative' in i['name'].lower()]
                scatterview_neg_imgs = [i for i in rra_imgs if 'scatterview_negative' in i['name'].lower()]
                sgrnaview_neg_imgs = [i for i in rra_imgs if 'sgrnaview_negative' in i['name'].lower()]

                neg_tabs_data = []
                if rankview_neg_imgs:
                    neg_tabs_data.append(("sgRNA Rank Plot", rankview_neg_imgs, "RankView: RRA scores of the top-ranked genes from the negative selection analysis, with highly ranked genes highlighted."))
                if scatterview_neg_imgs:
                    neg_tabs_data.append(("sgRNA Scatter Plot", scatterview_neg_imgs, "ScatterView: Distribution of log2 fold change values for each sgRNA of the top-ranked genes from the negative selection analysis across the treatment and control groups."))
                if sgrnaview_neg_imgs:
                    neg_tabs_data.append(("sgRNA Enrichment Details", sgrnaview_neg_imgs, "sgRNAView: Detailed log2 fold change values for each sgRNA of the top-ranked genes from the negative selection analysis. Positive values are shown in red and negative values in blue."))

                if neg_tabs_data:
                    html += '<div class="modern-img-group" style="margin-top:20px;">'

                    html += '<div class="modern-tab-header">'
                    for i, (tab_name, _, _) in enumerate(neg_tabs_data):
                        active_cls = " active" if i == 0 else ""
                        target_id = f"neg_sgrna_tab_{i}"
                        html += f'<div class="modern-tab-item{active_cls}" onclick="switchModernTab(this, \'{target_id}\', \'neg_sgrna\')">{tab_name}</div>'
                    html += '</div>'


                    for i, (_, imgs, desc) in enumerate(neg_tabs_data):
                        active_cls = " active" if i == 0 else ""
                        target_id = f"neg_sgrna_tab_{i}"
                        html += f'<div class="modern-tab-content{active_cls}" id="{target_id}">'

                        img = imgs[0]
                        img_path = img.get('output_path', img['path']).replace('\\', '/')
                        html += f'<div style="text-align: center;"><div class="image-container" ondblclick="toggleFullscreen(this)"><img src="{img_path}" style="max-width: 100%; max-height: 500px; object-fit: contain;"></div></div>'
                        html += f'<p class="plain-field-desc" style="text-align: left; margin-top: 20px;">{desc}</p>'

                        html += '</div>'
                    html += '</div>'


                html += '<h3>Positive Selection Results</h3>'
                html += self.generate_table_html(df_pos, f"{file_stem} Positive Selection Gene Ranking", max_rows=10, relative_path=gene_summary_rel_path, enable_search=True, enable_filter=True, fixed_column_width=True)


                html += '''
                <p style="font-size: 12px; color: #666; margin-top: 10px;">
                    <strong>Field Descriptions:</strong><br>
                    id: Gene name;<br>
                    num: Number of sgRNAs for this gene;<br>
                    score: Positive selection RRA score;<br>
                    p-value: Positive selection p-value;<br>
                    fdr: Positive selection FDR;<br>
                    rank: Positive selection rank;<br>
                    goodsgrna: Number of effective sgRNAs;<br>
                    lfc: Log2 fold change (positive selection).
                </p>
                '''


                rankview_pos_imgs = [i for i in rra_imgs if 'rankview_positive' in i['name'].lower()]
                scatterview_pos_imgs = [i for i in rra_imgs if 'scatterview_positive' in i['name'].lower()]
                sgrnaview_pos_imgs = [i for i in rra_imgs if 'sgrnaview_positive' in i['name'].lower()]

                pos_tabs_data = []
                if rankview_pos_imgs:
                    pos_tabs_data.append(("sgRNA Rank Plot", rankview_pos_imgs, "RankView: RRA scores of the top-ranked genes from the positive selection analysis, with highly ranked genes highlighted."))
                if scatterview_pos_imgs:
                    pos_tabs_data.append(("sgRNA Scatter Plot", scatterview_pos_imgs, "ScatterView: Distribution of log2 fold change values for each sgRNA of the top-ranked genes from the positive selection analysis across the treatment and control groups."))
                if sgrnaview_pos_imgs:
                    pos_tabs_data.append(("sgRNA Enrichment Details", sgrnaview_pos_imgs, "sgRNAView: Detailed log2 fold change values for each sgRNA of the top-ranked genes from the positive selection analysis. Positive values are shown in red and negative values in blue."))

                if pos_tabs_data:
                    html += '<div class="modern-img-group" style="margin-top:20px;">'
                    html += '<div class="modern-tab-header">'
                    for i, (tab_name, _, _) in enumerate(pos_tabs_data):
                        active_cls = " active" if i == 0 else ""
                        target_id = f"pos_sgrna_tab_{i}"
                        html += f'<div class="modern-tab-item{active_cls}" onclick="switchModernTab(this, \'{target_id}\', \'pos_sgrna\')">{tab_name}</div>'
                    html += '</div>'

                    for i, (_, imgs, desc) in enumerate(pos_tabs_data):
                        active_cls = " active" if i == 0 else ""
                        target_id = f"pos_sgrna_tab_{i}"
                        html += f'<div class="modern-tab-content{active_cls}" id="{target_id}">'
                        img = imgs[0]
                        img_path = img.get('output_path', img['path']).replace('\\', '/')
                        html += f'<div style="text-align: center;"><div class="image-container" ondblclick="toggleFullscreen(this)"><img src="{img_path}" style="max-width: 100%; max-height: 500px; object-fit: contain;"></div></div>'
                        html += f'<p class="plain-field-desc" style="text-align: left; margin-top: 20px;">{desc}</p>'
                        html += '</div>'
                    html += '</div>'


        sgrna_summary_files = list(self.data_dir.glob('*.sgrna_summary.csv'))
        if sgrna_summary_files:
            sgrna_summary_file = sgrna_summary_files[0]
            df = self.read_csv(str(sgrna_summary_file))
            if df is not None:

                file_stem = sgrna_summary_file.stem


                sgrna_summary_rel_path = None
                for rel_path, files in self.data_files.items():
                    for f in files:
                        if f['path'] == str(sgrna_summary_file):

                            clean = rel_path.replace('./', '').replace('.', '').lstrip('/').strip('/')
                            sgrna_summary_rel_path = 'data/' + (clean + '/' if clean else '') + sgrna_summary_file.name
                            break
                    if sgrna_summary_rel_path:
                        break

                html += '<h3>sgRNA Summary</h3>'
                html += self.generate_table_html(df, f"{file_stem} Data", relative_path=sgrna_summary_rel_path, enable_search=True, enable_filter=True)
        

        html += '''
        <p style="font-size: 12px; color: #666; margin-top: 10px;">
            <strong>Field Descriptions:</strong><br>
            sgrna: Unique identifier for the sgRNA (ID or sequence name).<br>
            Gene: Name of the gene targeted by the sgRNA.<br>
            control_count: Normalized read counts of the sgRNA in the control group samples. Multiple samples are separated by commas.<br>
            treatment_count: Normalized read counts of the sgRNA in the treatment group samples. Multiple samples are separated by commas.<br>
            control_mean: Mean read count of the sgRNA across all control samples.<br>
            treat_mean: Mean read count of the sgRNA across all treatment samples.<br>
            LFC: Log2 fold change of the sgRNA abundance in the treatment group relative to the control group. Positive values indicate enrichment, while negative values indicate depletion.<br>
            control_var: Variance of read counts across control samples.<br>
            adj_var: Adjusted variance, estimated by MAGeCK based on the negative binomial distribution model, used for subsequent statistical testing.<br>
            score: Score calculated by MAGeCK from the mean and variance, used to assess the significance of the difference.<br>
            p.low: P-value for negative selection (depletion). Smaller values indicate significant reduction in the treatment group.<br>
            p.high: P-value for positive selection (enrichment). Smaller values indicate significant increase in the treatment group.<br>
            p.twosided: P-value from a two‑sided test, evaluating significance for both increase and decrease.<br>
            FDR: False Discovery Rate, adjusted p‑value after multiple hypothesis correction. This is a key indicator for determining significance (commonly FDR < 0.25).<br>
            high_in_treatment: Boolean value (True/False) indicating whether the mean abundance of the sgRNA is higher in the treatment group than in the control group.
        </p>
        '''

        if 'RRA' in self.image_files:
            rra_imgs = self.image_files['RRA']


            scatter_imgs = [i for i in rra_imgs if 'scatter' in i['name'].lower() and 'scatterview' not in i['name'].lower() and 'KEGG' not in i['name'] and 'GO' not in i['name']]
            if scatter_imgs:
                html += '<p style="font-size: 13px; color: #333; margin: 10px 0;">Distribution of log2 fold change values for all positive/negative selection genes, with the top five genes by absolute logFC highlighted.</p>'
                html += self.generate_image_selector(scatter_imgs, "rra_scatter", "Scatter Plot")


        if 'RRA' in self.image_files:
            rra_imgs = self.image_files['RRA']


            other_imgs = [i for i in rra_imgs
                          if 'rank' not in i['name'].lower()
                          and 'rankview' not in i['name'].lower()
                          and 'scatter' not in i['name'].lower()
                          and 'scatterview' not in i['name'].lower()
                          and 'sgrnaview' not in i['name'].lower()
                          and 'mapped_sgrna' not in i['name'].lower()
                          and 'missed_sgrna' not in i['name'].lower()
                          and 'gini_ratio' not in i['name'].lower()
                          and 'KEGG' not in i['name']
                          and 'GO' not in i['name']]
            if other_imgs:

                volcano_imgs = [i for i in other_imgs if 'volcano' in i['name'].lower()]
                non_volcano_imgs = [i for i in other_imgs if 'volcano' not in i['name'].lower()]

                volcano_desc = "Volcano plot of RRA results. Genes with P<0.05 and |LFC|>2 are significant (blue=negative, red=positive, black=not significant)."

                if volcano_imgs:
                    volcano_path = volcano_imgs[0].get('output_path', volcano_imgs[0]['path']).replace('\\', '/')
                    html += '<div class="modern-img-group" style="margin-top:20px;">'
                    html += f'<div class="modern-tab-header"><div class="modern-tab-item active">Volcano Plot</div></div>'
                    html += f'<div class="modern-tab-content active" id="volcano_tab_0">'
                    html += f'<div style="text-align: center;"><div class="image-container" ondblclick="toggleFullscreen(this)"><img src="{volcano_path}" style="max-width: 100%; max-height: 500px; object-fit: contain;"></div></div>'
                    html += f'<p class="plain-field-desc" style="text-align: left; margin-top: 20px;">{volcano_desc}</p>'
                    html += '</div></div>'

                if non_volcano_imgs:
                    html += self.generate_image_selector(non_volcano_imgs, "rra_other", "Other Images")

        return html
        
    def _generate_enrichment_section(self):
        

        gsea_intro = '''
        <div class="gsea-intro">
            <p class="para-no-indent">
                In this report, enrichment analysis was performed using Gene Set Enrichment Analysis (GSEA). Unlike traditional hypergeometric tests (over‑representation analysis), GSEA is a threshold‑free approach that evaluates the overall distribution of gene sets across the ranked gene list, providing a global perspective on enrichment patterns between two phenotypic groups.
            </p>

            <div class="subtitle-black">What is GSEA?</div>
            <p class="para-no-indent">
               GSEA was first introduced by the Broad Institute in 2005. Its core principle is as follows: it takes pre‑defined gene sets (e.g., from KEGG, GO, or other pathway databases), ranks all genes based on their differential expression or association with the phenotype (e.g., log2 fold change), and then tests whether these gene sets are significantly enriched at the top (positive correlation) or bottom (negative correlation) of the ranked list. </strong>
            </p>

            <div class="subtitle-black">GSEA vs Traditional Enrichment Analysis</div>
            <table class="gy">
                <thead>
                    <tr>
                        <th>Comparison</th>
                        <th>Traditional Over-representation Analysis</th>
                        <th>GSEA Analysis</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><strong>Approach</strong></td>
                        <td>Differential gene screening → hypergeometric test</td>
                        <td>All genes ranked → enrichment test</td>
                    </tr>
                    <tr>
                        <td><strong>Threshold Dependency</strong></td>
                        <td>Dependent on preset threshold (e.g., FDR&lt;0.05)</td>
                        <td>No preset threshold required</td>
                    </tr>
                    <tr>
                        <td><strong>Applicability</strong></td>
                        <td>Gene sets with significant differences</td>
                        <td>Gene sets with small coordinated changes</td>
                    </tr>
                    <tr>
                        <td><strong>Interpretation</strong></td>
                        <td>Focuses on significantly up/down pathways</td>
                        <td>Focuses on overall pathway trends (NES)</td>
                    </tr>
                </tbody>
            </table>

            <div class="subtitle-black">Key GSEA Metrics</div>
            <ul class="overview-list">
                <li><strong>NES (Normalized Enrichment Score)</strong>: NES is the normalized form of the raw Enrichment Score (ES), allowing comparison of enrichment strength across different gene sets.
                    <ul class="overview-list">
                        <li><strong>NES > 0</strong>: The pathway or function is overall upregulated or activated in the treatment group.</li>
                        <li><strong>NES < 0</strong>: The pathway or function is overall downregulated or inhibited in the treatment group.</li>
                        <li>|NES|: The larger the absolute value, the more significant the enrichment.</li>
                    </ul>
                </li>
                <li><strong>p-value (Nominal P-value)</strong>: Calculated by permutation testing, this reflects the statistical significance of the enrichment result. However, since it is not corrected for multiple testing, it may yield false positives.</li>
                <li><strong>p.adjust (Adjusted P-value, FDR)</strong>: The P‑value corrected using the Benjamini–Hochberg method. This is the gold standard for determining the significance of enrichment, with p.adjust &lt; 0.25 commonly used as the threshold for significant enrichment.</li>
                <li><strong>Count (Core Enriched Genes)</strong>: The number of core enriched genes that contribute most to the enrichment score — i.e., the genes located at the peak region (Leading Edge).</li>
                <li><strong>Leading Edge Genes</strong>: Genes positioned to the left of the enrichment peak (the "climbing" phase) that make the greatest contribution to pathway upregulation. These are typically key targets of interest in the study.</li>
            </ul>

        </div>

        <hr style="margin: 30px 0; border: none; border-top: 1px solid #eee;">
        '''

        html = gsea_intro
        

        enrichment_max_rows = 5
        

        rra_imgs = self.image_files.get('RRA', [])
        

        html += '<h3>GO Enrichment Analysis</h3>'
        
        go_files = [
            ('GO_bp', 'GO Biological Process'),
            ('GO_cc', 'GO Cellular Component'),
            ('GO_mf', 'GO Molecular Function')
        ]
        
        for i, (go_key, go_title) in enumerate(go_files):
            go_file = self.data_dir / 'RRA' / f'{go_key}.csv'
            if go_file.exists():
                df = self.read_csv(str(go_file))
                if df is not None:

                    cols_to_show = ['ID', 'Description', 'NES', 'pvalue', 'p.adjust', 'Count']
                    available_cols = [c for c in cols_to_show if c in df.columns]
                    if available_cols:
                        df_display = df[available_cols].copy()

                        rel_path = self.get_csv_relative_path(str(go_file))

                        html += f'<h4 class="subtitle-red">{go_title}</h4>'
                        html += self.generate_table_html(df_display, go_title, max_rows=enrichment_max_rows, relative_path=rel_path)

                        if i == len(go_files) - 1:
                            html += self._generate_go_field_descriptions()
        

        go_imgs = [i for i in rra_imgs if 'GO' in i['name']]
        if go_imgs:
            go_desc = "GO is a standardized vocabulary for gene product function across species, covering cellular component, molecular function, and biological process. Top 5 categories per domain shown below."

            if len(go_imgs) == 1:
                go_path = go_imgs[0].get('output_path', go_imgs[0]['path']).replace('\\', '/')
                html += f'''
                <div class="modern-img-group" style="margin-top:20px;">
                    <div class="modern-tab-header"><div class="modern-tab-item active">GO Enrichment Analysis</div></div>
                    <div class="modern-tab-content active" id="go_enrichment_tab_0">
                        <div style="text-align: center;"><div class="image-container" ondblclick="toggleFullscreen(this)"><img src="{go_path}" style="max-width: 100%; max-height: 500px; object-fit: contain;"></div></div>
                        <p class="plain-field-desc" style="text-align: left; margin-top: 20px;">{go_desc}</p>
                    </div>
                </div>'''
            else:
                go_grouped = {}
                for img in go_imgs:
                    g = self._get_image_group(img['name'])
                    if g not in go_grouped:
                        go_grouped[g] = []
                    go_grouped[g].append(img)
                html += f'<div class="image-selector-container">'
                for group_key, group_imgs in go_grouped.items():
                    group_data = self._group_images_by_type(group_imgs)
                    for gk, gd in group_data.items():
                        display_name = gd['display_name']
                        html += f'<div class="modern-img-group" style="margin-top:20px;">'
                        html += f'<div class="modern-img-header"><span>{display_name}</span><span class="badge">{len(gd["images"])} images</span></div>'
                        html += '<div class="modern-img-body">'
                        html += '<div class="modern-img-view">'
                        html += f'<div class="tab-content" id="go_enrichment_{gk}Content">'
                        for idx, img in enumerate(gd['images']):
                            img_path = img.get('output_path', img['path']).replace('\\', '/')
                            show_class = 'show active' if idx == 0 else ''
                            html += f'<div class="tab-pane fade {show_class}" id="go_enrichment_{gk}-{idx}">'
                            html += f'<div style="text-align: center;"><div class="image-container" ondblclick="toggleFullscreen(this)"><img src="{img_path}" style="max-width: 100%; max-height: 500px; object-fit: contain;"></div></div>'
                            if idx == 0:
                                html += f'<p class="plain-field-desc" style="text-align: left; margin-top: 20px;">{go_desc}</p>'
                            html += '</div>'
                        html += '</div></div>'
                        html += '<div class="modern-img-list">'
                        for idx, img in enumerate(gd['images']):
                            active = 'active' if idx == 0 else ''
                            html += f'<div class="modern-img-thumb {active}" data-target="go_enrichment_{gk}-{idx}" onclick="switchTab(this)">{img["name"]}</div>'
                        html += '</div></div></div>'
                html += '</div>'
        

        html += '<h3>KEGG Pathway Analysis</h3>'
        
        kegg_file = self.data_dir / 'RRA' / 'KEGG.csv'
        

        kegg_desc_map = {}
        if kegg_file.exists():
            df = self.read_csv(str(kegg_file))
            if df is not None:

                cols_to_show = ['ID', 'Description', 'NES', 'pvalue', 'p.adjust', 'geneID', 'Count']
                available_cols = [c for c in cols_to_show if c in df.columns]
                if available_cols:
                    df_display = df[available_cols].copy()

                    rel_path = self.get_csv_relative_path(str(kegg_file))
                    html += self.generate_table_html(df_display, 'KEGG Pathway Analysis', max_rows=enrichment_max_rows, relative_path=rel_path)

                    html += self._generate_kegg_field_descriptions()
                

                if 'ID' in df.columns and 'Description' in df.columns:
                    for _, row in df.iterrows():
                        kegg_desc_map[row['ID']] = row['Description']
        

        kegg_bubble_imgs = [i for i in rra_imgs if i['name'].lower() in ('kegg.png', 'kegg.svg')]
        kegg_pathway_imgs = [i for i in rra_imgs if 'kegg' in i['name'].lower() and i['name'].lower() not in ('kegg.png', 'kegg.svg')]

        if kegg_bubble_imgs or kegg_pathway_imgs:
            html += '<p class="para-no-indent" style="margin-top: 20px;">KEGG integrates genomic, biochemical and functional genomics data. KEGG enrichment analysis is essential for studying metabolic pathways and regulatory networks.</p>'


            if kegg_bubble_imgs:
                html += '<div class="title-bar-red">KEGG Bubble Plot</div>'
                html += '<p class="para-no-indent">Bubble plot of top 10 enriched pathways.</p>'
                html += self.generate_image_selector(kegg_bubble_imgs, "kegg_bubble", "KEGG Bubble Plot")


            if kegg_pathway_imgs:
                html += '<div class="title-bar-red">KEGG Pathways</div>'
                html += '<p class="para-no-indent">GSEA pathway enrichment plots for top 10 pathways.</p>'


                for img in kegg_pathway_imgs:
                    img_name = img['name']
                    img_id = img_name.replace('.png', '').replace('.jpg', '').replace('.svg', '').replace('.svg', '')
                    desc = kegg_desc_map.get(img_id, img_name.replace('KEGG_', '').replace('_', ' '))
                    img['description'] = desc

                html += self.generate_image_selector(kegg_pathway_imgs, "kegg_pathway", "KEGG Pathways", side_by_side=True)


                html += '''
                <div style="margin-top: 20px; color: #555; font-size: 14px; line-height: 1.8;">
                    <p class="para-no-indent" style="margin-bottom: 5px;">Pathway plot structure:</p>
                    <p class="para-no-indent" style="margin-bottom: 5px;">Upper panel: Ranked List Metric<br>
                    X-axis: All background genes are ranked by their differential expression (e.g., log2 fold change). The leftmost side represents the most upregulated genes, and the rightmost side represents the most downregulated genes.<br>
                    Vertical lines: Indicate individual genes belonging to the target pathway. The height of each line reflects the corresponding gene's differential expression value.</p>
                    <p class="para-no-indent" style="margin-bottom: 5px;">Lower panel: Running Enrichment Score<br>
                    Green curve: Represents the dynamic enrichment score, which is cumulatively calculated as the algorithm scans the ranked gene list from left to right.</p>
                </div>
                '''

        return html
    
    def _generate_go_field_descriptions(self):

        return '''
        <div style="font-size: 12px; color: #666; margin: 10px 0 20px 0; padding: 10px; background: #f9f9f9; border-radius: 4px;">
            <strong style="color: #333;">Field Descriptions:</strong><br>
            ID: Unique identifier for the GO term.<br>
            Description: Name or functional description of the GO term.<br>
            NES (Normalized Enrichment Score): The normalized enrichment score, which serves as the most critical metric for assessing the enrichment strength of the GO pathway.<br>
            &nbsp;&nbsp;&nbsp;&nbsp;Positive (NES > 0): Generally indicates that the pathway is upregulated or activated in the experimental (treatment) group.<br>
            &nbsp;&nbsp;&nbsp;&nbsp;Negative (NES < 0): Generally indicates that the pathway is downregulated or inhibited in the experimental group.<br>
            pvalue: The nominal p‑value, representing the statistical significance of the pathway enrichment. However, this value has not been corrected for multiple hypothesis testing.<br>
            p.adjust: The adjusted p‑value (FDR). This is the gold standard for determining whether the enrichment result is truly significant. Only pathways with p.adjust &lt; 0.25 should be considered to effectively control the false discovery rate.<br>
            Count: The number of core enriched genes belonging to the GO pathway that contribute most to the enrichment score.
        </div>
        '''
    
    def _generate_kegg_field_descriptions(self):

        return '''
        <div style="font-size: 12px; color: #666; margin: 10px 0 20px 0; padding: 10px; background: #f9f9f9; border-radius: 4px;">
            <strong style="color: #333;">Field Descriptions:</strong><br>
            ID: Unique identifier for the KEGG pathway.<br>
            Description: Name of the KEGG pathway.<br>
            NES (Normalized Enrichment Score): The normalized enrichment score, representing the overall trend of the pathway.<br>
            &nbsp;&nbsp;&nbsp;&nbsp;Positive: Indicates that the KEGG pathway tends to be upregulated or activated in the treatment group.<br>
            &nbsp;&nbsp;&nbsp;&nbsp;Negative: Indicates that the KEGG pathway tends to be downregulated or inhibited in the treatment group.<br>
            pvalue: Nominal p‑value, indicating statistical significance without correction for multiple testing.<br>
            p.adjust: Adjusted p‑value (FDR). This is the core metric for filtering results, with p.adjust &lt; 0.25 commonly used as the threshold for significant enrichment.<br>
            geneID: The list of core enriched genes that contribute most to the enrichment score. In GSEA peak plots, these are the genes located before the enrichment peak (Leading Edge) — they contribute most significantly to the pathway enrichment score and show the most pronounced expression changes in the experiment. They are typically displayed as Entrez IDs separated by slashes (/).<br>
            Count: The total number of core enriched genes contained in the geneID field.
        </div>
        '''
        
    def _generate_method_section(self):
        
        return '''
        <h4>MAGeCKFlute Pipeline</h4>
        <p class="para-no-indent">
            In this report, CRISPR library screening data were analyzed using MAGeCKFlute, a comprehensive computational pipeline for CRISPR screen data analysis. MAGeCKFlute integrates the core functionalities of both MAGeCK and MAGeCKFlute, enabling systematic data processing and interpretation. Specifically, it supports sgRNA‑level quality control, gene‑level positive and negative selection scoring, as well as downstream functional enrichment analysis to facilitate biological interpretation of screening results.
        </p>

        <h4>Analysis Steps</h4>
        <ul class="overview-list">
            <li><strong>Quality Control:</strong> Evaluate raw sequencing data quality (Q20/Q30, GC content, clean reads ratio)</li>
            <li><strong>Read Alignment:</strong> Align clean reads to the sgRNA library and count reads per sgRNA</li>
            <li><strong>Sample Correlation:</strong> Calculate inter-sample correlation coefficients to assess experimental reproducibility</li>
            <li><strong>Screening Results:</strong> Use Robust Rank Aggregation (RRA) to identify significantly enriched or depleted genes</li>
            <li><strong>Enrichment Analysis:</strong> Perform KEGG pathway and GO enrichment analysis on target genes</li>
        </ul>

        <h4>Key Parameters</h4>
        <div class="table-responsive">
            <table class="gy">
                <thead>
                    <tr>
                        <th>Parameter</th>
                        <th>Description</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>MAGeCK beta</td>
                        <td>RRA method for screening</td>
                    </tr>
                    <tr>
                        <td>Enrichment Analysis</td>
                        <td>KEGG/GO enrichment</td>
                    </tr>
                    <tr>
                        <td>p-value threshold</td>
                        <td>0.05</td>
                    </tr>
                </tbody>
            </table>
        </div>
        '''
        
    def _generate_references_section(self):
        
        return '''

        <ol style="margin-left: 20px; line-height: 2; font-size: 13px; color: #555;">
            <li style="margin-bottom: 10px;">Li W, Xu H, Xiao T, et al. MAGeCK enables robust identification of essential genes from genome-scale CRISPR/Cas9 knockout screens. <em>Genome Biology</em>, 2014, 15(12):554.</li>

            <li style="margin-bottom: 10px;">Subramanian A, Tamayo P, Mootha VK, et al. Gene set enrichment analysis: a knowledge-based approach for interpreting genome-wide expression profiles. <em>Proceedings of the National Academy of Sciences</em>, 2005, 102(43):15545-15550.</li>

            <li style="margin-bottom: 10px;">Chen J, Bell J, Lau B, et al. A functional CRISPR/Cas9 screen identifies kinases that modulate FGFR inhibitor response in gastric cancer. <em>Oncogenesis</em>, 2019, 8:33.</li>

            <li style="margin-bottom: 10px;">Fang P, Souza E C D, Schlatzer D, et al. Genome-scale CRISPR knockout screen identifies TIGAR as a modifier of PARP inhibitor sensitivity. <em>Communications Biology</em>, 2019, 2:335.</li>

            <li style="margin-bottom: 10px;">Fei T, Chen Y, Xiao T, et al. Genome-wide CRISPR screen identifies HNRNPL as a prostate cancer dependency regulating RNA splicing. <em>Proceedings of the National Academy of Sciences</em>, 2017, 114(52):E11071-E11080.</li>

            <li style="margin-bottom: 10px;">Han J, Perez J T, Chen C, et al. Genome-wide CRISPR/Cas9 Screen Identifies Host Factors Essential for Influenza Virus Replication. <em>Cell Reports</em>, 2018, 23(2):596-607.</li>

            <li style="margin-bottom: 10px;">Li W, Chen Y, Xiao T. Quality control, modeling, and visualization of CRISPR screens with MAGeCK-VISPR. <em>Genome Biology</em>, 2015, 16(1):281.</li>

            <li style="margin-bottom: 10px;">Shortt K, Heruth D P, Zhang N N, et al. Identification of Novel Regulatory Genes in APAP Induced Hepatocyte Toxicity by a Genome-Wide CRISPR-Cas9 Screen. <em>Scientific Reports</em>, 2019, 9(1):2320.</li>

            <li style="margin-bottom: 10px;">Hinze L, Pfirrmann M, Karim S, et al. Synthetic Lethality of Wnt Pathway Activation and Asparaginase in Drug-Resistant Acute Leukemias. <em>Cancer Cell</em>, 2019, 35(4):664-676.e7.</li>

            <li style="margin-bottom: 10px;">Wittebolle L, Marzorati M, Clement L, et al. Initial community evenness favours functionality under selective stress. <em>Nature</em>, 2009, 458:623-626.</li>
        </ol>

        <h4>Databases & Tools</h4>
        <ul class="overview-list">
            <li>Gene Ontology (GO): <a href="http://geneontology.org" target="_blank">http://geneontology.org</a></li>
            <li>KEGG Pathway: <a href="https://www.kegg.jp" target="_blank">https://www.kegg.jp</a></li>
            <li>MAGeCK/MAGeCKFlute: <a href="https://sourceforge.net/projects/mageckflute" target="_blank">https://sourceforge.net/p/mageck/wiki/Home/</a></li>
        </ul>
        '''




def main():
    
    parser = argparse.ArgumentParser(
        description='Automated Web Report Generator',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python generate_report.py ./data ./output
  python generate_report.py ./CRK24-104-1 ./report --name "My Project"
  python generate_report.py ./data ./out -p "YJ16545465315453"
        '''
    )
    
    parser.add_argument(
        'data_dir',
        nargs='?',
        default='.',
        help='Data directory path (default: current directory)'
    )
    
    parser.add_argument(
        'output_dir',
        nargs='?',
        default='./report_output',
        help='Output directory (default: ./report_output)'
    )
    
    parser.add_argument(
        '--name',
        default='MAGeCK-RRA Analysis Report',
        help='Project Name'
    )
    
    parser.add_argument(
        '--project-id',
        default=None,
        help='Project ID (auto-detected from data filenames)'
    )
    
    args = parser.parse_args()
    

    generator = ReportGenerator(
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        project_name=args.name
    )
    

    if args.project_id:
        generator.project_id = args.project_id
    

    print("=" * 50)
    print("Generating report...")
    print("=" * 50)
    
    output_file = generator.generate_html()
    
    print("=" * 50)
    print(f"Report generation complete!")
    print(f"Output file: {output_file}")
    print("=" * 50)


if __name__ == '__main__':
    main()
