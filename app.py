
import os
import io
import hashlib
import zipfile
from collections import defaultdict
from datetime import datetime

from flask import Flask, render_template, request, jsonify, send_file

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 150 * 1024 * 1024

CATEGORIES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".ppt", ".pptx", ".xls", ".xlsx", ".csv"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov"},
    "Audio": {".mp3", ".wav", ".aac", ".flac"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Code": {".py", ".js", ".html", ".css", ".java", ".c", ".cpp"}
}


def get_category(filename):
    ext = os.path.splitext(filename)[1].lower()

    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category

    return "Others"


def file_hash(content):
    return hashlib.sha256(content).hexdigest()


def analyze_files(files):
    plan = defaultdict(list)
    duplicates = []
    errors = []
    seen = {}
    total_size = 0
    used_names = defaultdict(set)

    for file in files:
        name = os.path.basename(file.filename or "")

        if not name or name == "organizer_report.txt":
            continue

        try:
            content = file.read()
            file.seek(0)

            digest = file_hash(content)
            folder = get_category(name)

            if digest in seen:
                folder = "Duplicates"
                duplicates.append({
                    "name": name,
                    "original": seen[digest]
                })
            else:
                seen[digest] = name

            base, ext = os.path.splitext(name)
            final_name = name
            counter = 1

            while final_name.lower() in used_names[folder]:
                final_name = f"{base}_{counter}{ext}"
                counter += 1

            used_names[folder].add(final_name.lower())

            plan[folder].append({
                "name": name,
                "finalName": final_name,
                "size": len(content),
                "content": content
            })

            total_size += len(content)

        except Exception as error:
            errors.append({
                "name": name,
                "reason": str(error)
            })

    return plan, duplicates, errors, total_size


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/preview", methods=["POST"])
def preview():
    files = request.files.getlist("files")

    if not files:
        return jsonify({"error": "Please select files first."}), 400

    plan, duplicates, errors, total = analyze_files(files)

    result = {
        "folders": {
            category: [
                {
                    "name": item["name"],
                    "finalName": item["finalName"],
                    "size": item["size"]
                }
                for item in items
            ]
            for category, items in plan.items()
        },
        "duplicates": duplicates,
        "errors": errors,
        "totalFiles": sum(len(items) for items in plan.values()),
        "totalSize": total,
        "folderCount": len(plan)
    }

    return jsonify(result)


@app.route("/api/organize", methods=["POST"])
def organize():
    files = request.files.getlist("files")

    if not files:
        return jsonify({"error": "No files received."}), 400

    plan, duplicates, errors, total = analyze_files(files)

    memory_file = io.BytesIO()

    report = [
        "FILE ORGANIZER REPORT",
        f"Date: {datetime.now():%Y-%m-%d %H:%M:%S}",
        "=" * 45,
        f"Files organized: {sum(len(v) for v in plan.values())}",
        f"Duplicates found: {len(duplicates)}",
        f"Errors: {len(errors)}",
        "",
        "Files per folder:"
    ]

    try:
        with zipfile.ZipFile(
            memory_file, "w", zipfile.ZIP_DEFLATED
        ) as archive:

            for category, items in plan.items():
                report.append(f"{category}: {len(items)}")

                for item in items:
                    path = f"{category}/{item['finalName']}"
                    archive.writestr(path, item["content"])
                    report.append(f"{item['name']} -> {path}")

            archive.writestr(
                "organizer_report.txt",
                "\n".join(report)
            )

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    memory_file.seek(0)

    return send_file(
        memory_file,
        mimetype="application/zip",
        as_attachment=True,
        download_name="FileFlow_Organized.zip"
    )


@app.errorhandler(413)
def too_large(error):
    return jsonify({
        "error": "The selected files exceed the 150 MB upload limit."
    }), 413


if __name__ == "__main__":
    app.run(debug=True)
