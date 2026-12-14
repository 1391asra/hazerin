import os
from flask import Flask, render_template_string, request, redirect, url_for
import sqlite3
import uuid
from datetime import datetime

app = Flask(name)
DB = "attendance.db"


def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, title TEXT, created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS attendance (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, student_name TEXT, time TEXT, UNIQUE(session_id, student_name))")
    # جدول جدید برای اختصاصی کردن لیست هر جلسه
    c.execute("CREATE TABLE IF NOT EXISTS session_students (session_id TEXT, student_name TEXT, UNIQUE(session_id, student_name))")
    
    if c.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        for name in ["علی رضایی", "محمد حسینی", "زهرا کریمی", "فاطمه احمدی", "رضا محمدی", "سارا نوری", "امیر قاسمی", "مریم صادقی"]:
            c.execute("INSERT INTO students (name) VALUES (?)", (name,))
    conn.commit()
    conn.close()


init_db()

# ==================== کدهای HTML (بدون تغییر) ====================
INDEX_HTML = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>سیستم حضور و غیاب</title>
<style>
* { box-sizing: border-box; }
body { font-family: Tahoma, sans-serif; background: #f0f2f5; padding: 20px; margin: 0; }
.container { max-width: 750px; margin: 0 auto; }
.card { background: white; padding: 20px; border-radius: 12px; margin-bottom: 20px; box-shadow: 0 2px 10px rgba(0,0,0,.08); }
h2 { margin-top: 0; border-bottom: 2px solid #4CAF50; padding-bottom: 10px; color: #333; font-size: 18px; }
input[type=text] { width: 65%; padding: 10px; border: 1px solid #ccc; border-radius: 6px; font-family: inherit; font-size: 14px; }
button { padding: 10px 16px; background: #4CAF50; color: white; border: none; border-radius: 6px; cursor: pointer; font-family: inherit; font-weight: bold; font-size: 14px; }
button:hover { background: #45a049; }
.del { background: #e74c3c; padding: 2px 8px; font-size: 12px; border-radius: 50%; }
.del:hover { background: #c0392b; }
.session { padding: 12px 0; border-bottom: 1px solid #eee; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 10px; align-items: center; }
.session:last-child { border-bottom: none; }
a { color: #2196F3; text-decoration: none; font-weight: bold; }
a:hover { text-decoration: underline; }
.tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 12px; }
.tag { background: #e3f2fd; color: #1565c0; padding: 5px 12px; border-radius: 20px; font-size: 13px; display: inline-flex; align-items: center; gap: 8px; }
.tag form { display: inline; }
small { color: #888; }
.empty { color: #888; text-align: center; padding: 20px; }
</style>
</head>
<body>
<div class="container">
<div class="card">
<h2>➕ ساخت جلسه جدید</h2>
<form method="POST" action="/create">
<input type="text" name="title" placeholder="عنوان جلسه (مثلاً: ریاضی - شنبه)" required>
<button type="submit">ساخت لینک</button>
</form>
</div>
<div class="card">
<h2>👥 دانش‌آموزان ({{ students|length }} نفر)</h2>
<form method="POST" action="/add_student">
<input type="text" name="name" placeholder="نام دانش‌آموز جدید" required>
<button type="submit">افزودن</button>
</form>
<div class="tags">
{% for st in students %}
<span class="tag">
{{ st[1] }}
<form method="POST" action="/delete_student/{{ st[0] }}" style="display:inline">
<button type="submit" class="del" onclick="return confirm('حذف شود؟')">✕</button>
</form>
</span>
{% else %}
<p class="empty">هنوز دانش‌آموزی اضافه نشده.</p>
{% endfor %}
</div>
</div>
<div class="card">
<h2>📋 جلسات</h2>
{% for s in sessions %}
<div class="session">
<div>
<strong>{{ s[1] }}</strong><br>
<small>{{ s[2] }}</small>
</div>
<div>
<a href="/attend/{{ s[0] }}" target="_blank">🔗 لینک حضور</a>
&nbsp;|&nbsp;
<a href="/admin/{{ s[0] }}">📊 گزارش</a>
</div>
</div>
{% else %}
<p class="empty">هنوز جلسه‌ای ساخته نشده.</p>
{% endfor %}
</div>
</div>
</body>
</html>
"""

ATTEND_HTML = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ثبت حضور - {{ session[1] }}</title>
<style>
body {
font-family: Tahoma, sans-serif;
background: linear-gradient(135deg, #4CAF50, #2196F3);
padding: 20px; margin: 0;
min-height: 100vh;
display: flex; align-items: center; justify-content: center;
}
.card { background: white; padding: 30px; border-radius: 16px; max-width: 400px; width: 100%; box-shadow: 0 10px 30px rgba(0,0,0,.2); }
h2 { margin-top: 0; text-align: center; color: #333; }
select { width: 100%; padding: 14px; margin: 15px 0; border-radius: 8px; border: 2px solid #ddd; font-size: 16px; font-family: inherit; background: white; }
select:focus { border-color: #4CAF50; outline: none; }
button { width: 100%; padding: 14px; background: #4CAF50; color: white; border: none; border-radius: 8px; font-size: 17px; cursor: pointer; font-family: inherit; font-weight: bold; }
button:hover { background: #45a049; }
.msg { padding: 14px; border-radius: 8px; margin-bottom: 15px; text-align: center; font-weight: bold; }
.success { background: #d4edda; color: #155724; }
.error { background: #f8d7da; color: #721c24; }
.warning { background: #fff3cd; color: #856404; }
small { display: block; text-align: center; color: #888; margin-top: 15px; }
</style>
</head>
<body>
<div class="card">
<h2>🎓 {{ session[1] }}</h2>
{% if message %}
<div class="msg {{ msg_type }}">{{ message }}</div>
{% endif %}
<form method="POST">
<select name="name" required>
<option value="">— اسم خودت رو انتخاب کن —</option>
{% for st in students %}
<option value="{{ st }}">{{ st }}</option>
{% endfor %}
</select>
<button type="submit">✅ ثبت حضور</button>
</form>
<small>فقط اسم خودت رو انتخاب کن و دکمه ثبت رو بزن</small>
</div>
</body>
</html>
"""

ADMIN_HTML = """
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>گزارش - {{ session[1] }}</title>
<style>
body { font-family: Tahoma, sans-serif; padding: 20px; background: #f0f2f5; margin: 0; }
.container { max-width: 750px; margin: 0 auto; }
.card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,.08); }
h2 { margin-top: 0; color: #333; }
.stats { display: flex; gap: 15px; margin: 20px 0; flex-wrap: wrap; }
.box { flex: 1; padding: 15px; border-radius: 10px; text-align: center; min-width: 110px; }
.green { background: #d4edda; color: #155724; }
.red { background: #f8d7da; color: #721c24; }
.blue { background: #d1ecf1; color: #0c5460; }
.num { font-size: 28px; font-weight: bold; display: block; }
table { width: 100%; border-collapse: collapse; margin-top: 15px; }
th, td { padding: 12px; border-bottom: 1px solid #eee; text-align: right; }
th { background: #4CAF50; color: white; }
tr:hover { background: #f9f9f9; }
.yes { background: #d4edda; color: #155724; padding: 4px 12px; border-radius: 12px; font-size: 13px; }
.no { background: #f8d7da; color: #721c24; padding: 4px 12px; border-radius: 12px; font-size: 13px; }
a { color: #2196F3; text-decoration: none; font-weight: bold; }
a:hover { text-decoration: underline; }
</style>
</head>
<body>
<div class="container">
<div class="card">
<h2>📊 گزارش جلسه: {{ session[1] }}</h2>
<small style="color:#888">📅 {{ session[2] }}</small>
<div class="stats">
<div class="box blue"><span class="num">{{ total }}</span>کل دانش‌آموزان</div>
<div class="box green"><span class="num">{{ present }}</span>حاضر</div>
<div class="box red"><span class="num">{{ total - present }}</span>غایب</div>
</div>
<table>
<tr><th>#</th><th>نام</th><th>وضعیت</th><th>تاریخ</th><th>ساعت</th></tr>
{% for r in records %}
<tr>
<td>{{ loop.index }}</td>
<td>{{ r[0] }}</td>
<td>
{% if r[1] %}
<span class="yes">✅ حاضر</span>
{% else %}
<span class="no">❌ غایب</span>
{% endif %}
</td>
<td>{{ r[1].split(' ')[0] if r[1] else '—' }}</td>
<td>🕐 {{ r[1].split(' ')[-1] if r[1] else '—' }}</td>
</tr>
{% endfor %}
</table>
<p style="margin-top: 20px"><a href="/">← بازگشت به صفحه اصلی</a></p>
</div>
</div>
</body>
</html>
"""

# ==================== کدهای پایتون (اصلاح‌شده) ====================

@app.route("/")
def index():
    conn = sqlite3.connect(DB)
    sessions = conn.execute("SELECT * FROM sessions ORDER BY created_at DESC").fetchall()
    students = conn.execute("SELECT id, name FROM students ORDER BY name").fetchall()
    conn.close()
    return render_template_string(INDEX_HTML, sessions=sessions, students=students)


@app.route("/create", methods=["POST"])
def create():
    title = request.form.get("title", "").strip()
    if title:
        sid = uuid.uuid4().hex[:10]
        conn = sqlite3.connect(DB)
        conn.execute("INSERT INTO sessions VALUES (?, ?, ?)", (sid, title, datetime.now().strftime("%Y-%m-%d %H:%M")))
        
        # کپی کردن دانش‌آموزان فعلی برای این جلسه
        current_students = conn.execute("SELECT name FROM students").fetchall()
        for (name,) in current_students:
            conn.execute("INSERT INTO session_students VALUES (?, ?)", (sid, name))
            
        conn.commit()
        conn.close()
    return redirect(url_for("index"))


@app.route("/add_student", methods=["POST"])
def add_student():
    name = request.form.get("name", "").strip()
    if name:
        conn = sqlite3.connect(DB)
        try:
            conn.execute("INSERT INTO students (name) VALUES (?)", (name,))
            conn.commit()
        except sqlite3.IntegrityError:
            pass
        conn.close()
    return redirect(url_for("index"))


@app.route("/delete_student/<int:sid>", methods=["POST"])
def delete_student(sid):
    conn = sqlite3.connect(DB)
    conn.execute("DELETE FROM students WHERE id=?", (sid,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/attend/<sid>", methods=["GET", "POST"])
def attend(sid):
    conn = sqlite3.connect(DB)
    s = conn.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
    if not s:
        conn.close()
        return "لینک نامعتبر است ❌", 404
        
    # لیست اختصاصی این جلسه
    students = [r[0] for r in conn.execute("SELECT student_name FROM session_students WHERE session_id=? ORDER BY student_name", (sid,)).fetchall()]
    
    message = None
    msg_type = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name not in students:
            message = f"❌ «{name}» در لیست دانش‌آموزان این جلسه نیست!"
            msg_type = "error"
        else:
            already = conn.execute("SELECT 1 FROM attendance WHERE session_id=? AND student_name=?", (sid, name)).fetchone()
            if already:
                message = f"⚠️ «{name}» قبلاً برای این جلسه ثبت کرده!"
                msg_type = "warning"
            else:
                conn.execute("INSERT INTO attendance (session_id, student_name, time) VALUES (?, ?, ?)", 
                             (sid, name, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                conn.commit()
                message = f"✅ «{name}» به عنوان حاضر ثبت شد!"
                msg_type = "success"
    conn.close()
    return render_template_string(ATTEND_HTML, session=s, students=students, message=message, msg_type=msg_type)
    @app.route("/admin/<sid>")
def admin(sid):
    conn = sqlite3.connect(DB)
    s = conn.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
    if not s:
        conn.close()
        return "جلسه پیدا نشد ❌", 404
        
    # گزارش فقط برای دانش‌آموزان همین جلسه
    records = conn.execute("SELECT ss.student_name, a.time FROM session_students ss LEFT JOIN attendance a ON ss.student_name = a.student_name AND a.session_id = ? WHERE ss.session_id = ? ORDER BY ss.student_name", (sid, sid)).fetchall()
    
    present = sum(1 for r in records if r[1])
    total = len(records)
    conn.close()
    return render_template_string(ADMIN_HTML, session=s, records=records, present=present, total=total)


if name == "main":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
