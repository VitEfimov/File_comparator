import os
import io
import re
import subprocess
import sys
import tempfile
import time
import zipfile
import shutil

from flask import Flask, jsonify, render_template, request, send_file
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from comparator_app.comparator.simple_compare import simple_compare
from comparator_app.comparator.compare_zip import compare_directory
from comparator_app.reports.report_methods import highlighted_report, total_report


app = Flask(__name__)

APP_VERSION = "2.1.0"


def _resolve_git_commit():
    render_commit = os.environ.get("RENDER_GIT_COMMIT") or os.environ.get("VERCEL_GIT_COMMIT_SHA")
    if render_commit:
        return render_commit[:7]
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=os.path.dirname(os.path.abspath(__file__)),
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if out:
            return out
    except Exception:
        pass
    return "local"


APP_COMMIT = _resolve_git_commit()


@app.context_processor
def inject_version_info():
    return {
        "app_version": APP_VERSION,
        "app_commit": APP_COMMIT,
    }


@app.route('/version')
def version():
    return jsonify({
        "version": APP_VERSION,
        "commit": APP_COMMIT,
        "render_service": os.environ.get("RENDER_SERVICE_NAME", "local"),
        "render_branch": os.environ.get("RENDER_GIT_BRANCH", ""),
    })

generated_dataframes = {
    "total": None,
    "differences": [],
    "highlighted": [],
    "folder_1": "",
    "folder_2": "",
    "execution_time": None,
    "comparison_mode": "",
}


def _safe_filename(name):
    return re.sub(r'[<>:"/\\|?*]+', '_', str(name)).strip('_')


def extract_and_locate_root(zip_file, extract_to, fallback_name=None):
    with zipfile.ZipFile(zip_file) as zip_ref:
        zip_ref.extractall(extract_to)

    entries = [entry for entry in os.listdir(extract_to) if os.path.isdir(os.path.join(extract_to, entry))]
    files_at_root = [entry for entry in os.listdir(extract_to) if os.path.isfile(os.path.join(extract_to, entry))]
    if len(entries) == 1 and not files_at_root:
        return os.path.join(extract_to, entries[0])

    if fallback_name:
        named_dir = os.path.join(extract_to, _safe_filename(fallback_name))
        os.makedirs(named_dir, exist_ok=True)
        for entry in os.listdir(extract_to):
            if entry == os.path.basename(named_dir):
                continue
            shutil.move(os.path.join(extract_to, entry), os.path.join(named_dir, entry))
        return named_dir

    return extract_to

@app.route('/')
def index():
    temp_dir = os.path.join(app.root_path, 'temp')
    if os.path.exists(temp_dir):
        for filename in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.remove(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            except Exception as e:
                print(f"⚠️ Failed to delete {file_path}: {e}")
    generated_dataframes["total"] = None
    generated_dataframes["highlighted"] = []
    generated_dataframes["folder_1"] = ""
    generated_dataframes["folder_2"] = ""
    generated_dataframes["execution_time"] = None
    generated_dataframes["comparison_mode"] = ""
    
    return render_template('index.html')

@app.route('/example')
def example():
    return render_template('example.html')

@app.route('/instruction')
def instruction():
    return render_template('instruction.html')

@app.route('/download_total')
def download_total():
    records = generated_dataframes.get("total")
    if records is None:
        return "❌ No Total report generated yet.", 400

    folder_1 = generated_dataframes.get("folder_1", "")
    folder_2 = generated_dataframes.get("folder_2", "")
    if folder_1 and folder_2:
        download_name = _safe_filename(f"{folder_1}_vs_{folder_2}_Total_Report.xlsx")
    else:
        download_name = "Total_Report.xlsx"

    output_file = os.path.join(tempfile.gettempdir(), download_name)
    total_report(
        records,
        output_file,
        execution_time=generated_dataframes.get("execution_time"),
        comparison_mode=generated_dataframes.get("comparison_mode"),
    )

    return send_file(
        output_file,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=download_name
    )


@app.route('/download_highlighted/<int:index>')
def download_highlighted(index):
    try:
        report_data = generated_dataframes["highlighted"][index]
    except (IndexError, TypeError):
        return "❌ Highlighted report not found. Possible couse for rendered version - not enough CPU. To get access for whole functionality you can use branch prototype in File_comparator on github or you can see an example", 400

    folder_1 = report_data.get('folder_1', '')
    folder_2 = report_data.get('folder_2', '')
    file_1 = report_data.get('file_1', '')
    file_2 = report_data.get('file_2', '')
    file_name = report_data.get('file_name', f"file_{index}")
    sheet_name = report_data.get('sheet_name', f"sheet_{index}")
    records = report_data.get('highlighted', [])

    folder_prefix = f"{folder_1}_vs_{folder_2}_" if folder_1 and folder_2 else ""
    download_name = _safe_filename(f"{folder_prefix}{file_name}_{sheet_name}_Highlighted_Report.xlsx")
    output_file = os.path.join(tempfile.gettempdir(), download_name)
    highlighted_report(
        file_name,
        sheet_name,
        records,
        output_file,
        folder_1=folder_1,
        folder_2=folder_2,
        file_1=file_1,
        file_2=file_2,
    )

    if not os.path.exists(output_file):
        return "❌ Failed to generate highlighted report.", 500

    return send_file(
        output_file,
        as_attachment=True,
        download_name=download_name,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

@app.route('/compare', methods=['GET', 'POST'])
def compare():
    if 'zip1' not in request.files or 'zip2' not in request.files:
        return render_template('result.html', output='❌ Both files are required.')

    file1 = request.files['zip1']
    file2 = request.files['zip2']
    
    single_file = False


    with tempfile.TemporaryDirectory() as temp_dir:
        dir1_root = os.path.join(temp_dir, 'dir1')
        dir2_root = os.path.join(temp_dir, 'dir2')
        os.makedirs(dir1_root, exist_ok=True)
        os.makedirs(dir2_root, exist_ok=True)

        def is_zip(f): return f.filename.lower().endswith('.zip')

        try:
            if is_zip(file1) and is_zip(file2):
                zip1_stem = os.path.splitext(os.path.basename(file1.filename))[0]
                zip2_stem = os.path.splitext(os.path.basename(file2.filename))[0]
                dir1 = extract_and_locate_root(file1, dir1_root, fallback_name=zip1_stem)
                dir2 = extract_and_locate_root(file2, dir2_root, fallback_name=zip2_stem)
            elif not is_zip(file1) and not is_zip(file2):
                single_file = True
                dir1 = os.path.join(dir1_root, 'file_1')
                dir2 = os.path.join(dir2_root, 'file_2')
                os.makedirs(dir1, exist_ok=True)
                os.makedirs(dir2, exist_ok=True)
                path1 = os.path.join(dir1, os.path.basename(file1.filename))
                path2 = os.path.join(dir2, os.path.basename(file2.filename))
                file1.save(path1)
                file2.save(path2)
            else:
                return render_template('result.html', output='❌ Either upload 2 ZIPs or 2 individual files (not one of each).')
        except zipfile.BadZipFile:
            return render_template('result.html', output='❌ Invalid ZIP file(s).')
        except Exception as e:
            return render_template('result.html', output=f'❌ Error: {str(e)}')

        decimal = int(request.form.get('decimal', 5))
        create_reports = 'create_reports' in request.form
        highlighted_output = 'highlighted_output' in request.form
        merged = 'merged' in request.form
        print_difference = 'print_difference' in request.form
        use_custom_keys = 'use_custom_keys' in request.form
        custom_keys = request.form.get('custom_keys', '') if use_custom_keys else None

        config = {
            'decimal': decimal,
            'highlighted_output': highlighted_output,
            'create_reports': create_reports,
            'errors': [],
            'merged': merged,
            'print_difference': print_difference,
            'custom_keys': custom_keys
        }

        buffer = io.StringIO()
        sys_stdout_original = sys.stdout
        sys.stdout = buffer

        comparison_mode = "Merged" if merged else "Key-Value"
        start_total = time.perf_counter()

        try:
            if not single_file:
                df_total, highlighted_dfs = compare_directory(dir1, dir2, config)
                generated_dataframes["total"] = df_total
                generated_dataframes["highlighted"] = highlighted_dfs or []
                generated_dataframes["folder_1"] = os.path.basename(dir1)
                generated_dataframes["folder_2"] = os.path.basename(dir2)
            else:
                file1_path = next((os.path.join(dir1, f) for f in os.listdir(dir1) if f.endswith(('.xlsx', '.csv'))), None)
                file2_path = next((os.path.join(dir2, f) for f in os.listdir(dir2) if f.endswith(('.xlsx', '.csv'))), None)

                if not file1_path or not file2_path:
                    sys.stdout = sys_stdout_original
                    return render_template('result.html', output='❌ Could not locate valid .xlsx or .csv file in uploaded files.')

                df_total, highlighted_dfs = simple_compare(file1_path, file2_path, config)
                generated_dataframes["total"] = df_total
                generated_dataframes["highlighted"] = highlighted_dfs or []
                generated_dataframes["folder_1"] = os.path.basename(dir1)
                generated_dataframes["folder_2"] = os.path.basename(dir2)
        except Exception as e:
            sys.stdout = sys_stdout_original
            return render_template('result.html', output=f'❌ Comparison failed: {str(e)}')

        total_execution_time = round(time.perf_counter() - start_total, 4)
        generated_dataframes["execution_time"] = total_execution_time
        generated_dataframes["comparison_mode"] = comparison_mode
        print(f"\nTotal Execution Time ({comparison_mode}): {total_execution_time:.4f} seconds")

        sys.stdout = sys_stdout_original
        final_output = buffer.getvalue()

        results = df_total.to_dict(orient='records')
        highlighted_items = [
            {
                'index': i,
                'label': (
                    f"{item.get('folder_1', '')} vs {item.get('folder_2', '')} — "
                    f"{item.get('file_name', f'file_{i}')} ({item.get('sheet_name', '')})"
                ).strip(' —')
            }
            for i, item in enumerate(generated_dataframes["highlighted"])
        ]

        return render_template(
            "result.html",
            output=final_output,
            total="/download_total",
            highlighted_output=highlighted_output,
            highlighted=highlighted_items,
            results=results,
            create_reports=create_reports,
            execution_time=f"{total_execution_time:.4f}",
            comparison_mode=comparison_mode,
        )

if __name__ == '__main__':
    app.run()


