import pandas as pd
import matplotlib.pyplot as plt
from fpdf import FPDF
import base64
from io import BytesIO
import os

# -----------------------------
# INPUT/OUTPUT FILES
# -----------------------------
TSV_FILE = "quiz_data.tsv"
OUT_CSV = "quiz_output.csv"
OUT_JSON = "quiz_output.json"
OUT_PDF = "quiz_charts.pdf"
OUT_HTML = "quiz_dashboard.html"
LOGO_PATH = "logo.png"  # optional logo

# -----------------------------
# LOAD DATA
# -----------------------------
df = pd.read_csv(TSV_FILE, sep='\t')
df.fillna('', inplace=True)

# -----------------------------
# SUMMARY METRICS
# -----------------------------
total_q = len(df)
correct_count = df[df['Correct?']=='Yes'].shape[0]
incorrect_count = df[df['Correct?']=='No'].shape[0]
score_percent = round(correct_count/total_q*100,1)

# -----------------------------
# SAVE CSV/JSON
# -----------------------------
df.to_csv(OUT_CSV, index=False)
df.to_json(OUT_JSON, orient='records', indent=2)
print(f"✅ CSV + JSON written.")

# -----------------------------
# GENERATE SPARKLINE CARDS & SIDEBAR
# -----------------------------
subunit_cards_html = ""
sidebar_html = ""
for idx,(subunit, subdf) in enumerate(df.groupby('Subunit')):
    counts = subdf['Correct?'].value_counts()
    correct = counts.get('Yes',0)
    incorrect = counts.get('No',0)
    # Generate sparkline
    plt.figure(figsize=(2.4,0.3))
    plt.bar([0,1],[correct,incorrect], color=['#b7e4c7','#ffc9c9'])
    plt.axis('off')
    buf = BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=80)
    plt.close()
    img_str = base64.b64encode(buf.getvalue()).decode('utf-8')
    sparkline_html = f'<img class="topic-sparkline" src="data:image/png;base64,{img_str}" />'

    # Subunit card
    subunit_cards_html += f'''
    <div class="subunit-card card" id="subunit-{idx}">
      <div class="card-body">
        <h5 class="card-title">{subunit} — Correct:{correct} Incorrect:{incorrect}</h5>
        <div class="topics">
    '''
    for topic, tdf in subdf.groupby('Topic'):
        subunit_cards_html += f'''
        <button class="topic-btn" onclick="filterTopic('{topic}')">
            {topic} {sparkline_html}
        </button>
        '''
    subunit_cards_html += '</div></div></div>'
    # Sidebar link
    sidebar_html += f'<button class="sidebar-btn" onclick="filterSubunit({idx})">{subunit}</button>'

# -----------------------------
# TABLE ROWS HTML
# -----------------------------
table_rows_html = ""
for i,row in df.iterrows():
    correct_class = 'correct-row' if row['Correct?']=='Yes' else 'incorrect-row'
    table_rows_html += f'''
    <tr data-subunit="{row['Subunit']}" data-topic="{row['Topic']}" class="{correct_class}">
      <td>{i+1}</td>
      <td>{row['Subunit']}</td>
      <td>{row['Topic']}</td>
      <td>{row['Question']}</td>
      <td>{row['Your Answer']}</td>
      <td>{row['Correct Answer']}</td>
      <td>{row['Correct?']}</td>
      <td>{row['Explanation']}</td>
    </tr>
    '''

# -----------------------------
# HTML DASHBOARD
# -----------------------------
html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Quiz Dashboard</title>
<style>
body {{ margin:0; font-family: Arial,sans-serif; background:#f2f2f2; }}
header {{
    position: sticky; top:0; z-index:100;
    background: linear-gradient(to right,#a1c4fd,#c2e9fb);
    color:#333; display:flex; justify-content:space-between; align-items:center;
    padding:8px 16px; box-shadow:0 2px 4px rgba(0,0,0,0.1);
}}
header img.logo {{ height:40px; margin-right:10px; }}
header .summary {{
    background: rgba(255,255,255,0.5); padding:6px 12px; border-radius:6px;
    color:#333; font-weight:bold;
}}
.container {{ display:flex; height:calc(100vh - 64px); }}
.sidebar {{
    width:220px; background: linear-gradient(to bottom,#fbc2eb,#a6c1ee);
    overflow:auto; padding:8px; border-right:1px solid #ccc;
}}
.sidebar-btn {{
    display:block; margin:4px 0; padding:6px 8px; border:none;
    border-radius:6px; background:#fff7f8; cursor:pointer; text-align:left;
    font-weight:bold; color:#333; transition: all 0.2s ease;
}}
.sidebar-btn:hover {{ background:#ffd6eb; }}
.content {{ flex:1; overflow:auto; padding:8px; }}
.subunit-deck {{ display:flex; flex-wrap:wrap; justify-content:center; gap:8px; margin-bottom:8px; }}
.subunit-card {{
    background: linear-gradient(to bottom,#cfd9df,#e2ebf0); border-radius:6px;
    padding:8px; width:250px; box-shadow:0 2px 4px rgba(0,0,0,0.1);
}}
.topics {{ display:flex; flex-wrap:wrap; gap:4px; margin-top:4px; }}
.topic-btn {{
    display:flex; align-items:center; gap:4px; padding:4px 6px;
    border:none; border-radius:6px; background:#f0f7ff; cursor:pointer;
    transition: all 0.2s ease;
}}
.topic-btn:hover {{ background:#c8e1ff; }}
.topic-sparkline {{ height:16px; width:auto; }}
.table-wrap {{ overflow:auto; max-height:calc(100vh - 200px); background:#fff; border-radius:6px; padding:4px; }}
table {{ border-collapse:collapse; width:100%; table-layout:fixed; }}
thead th {{ position: sticky; top:0; background:#fff; z-index:50; border-bottom:2px solid #aaa; }}
th, td {{ padding:6px 8px; border-bottom:1px solid #ddd; text-align:left; word-wrap:break-word; }}
.correct-row {{ background-color:#d4edda; }}
.incorrect-row {{ background-color:#ffc9c9; }}
.highlight-pulse {{ animation:pulse 1s ease-in-out 2; }}
@keyframes pulse {{ 0% {{ box-shadow:0 0 0 0 rgba(255,193,7,0.5); }} 70% {{ box-shadow:0 0 10px 5px rgba(255,193,7,0.8); }} 100% {{ box-shadow:0 0 0 0 rgba(255,193,7,0); }} }}
</style>
</head>
<body>
<header>
    <div style="display:flex; align-items:center;">
        <img src="{LOGO_PATH}" class="logo"/>
        <h2>Quiz Dashboard</h2>
    </div>
    <div class="summary">
        Total: {total_q} | Correct: {correct_count} | Incorrect: {incorrect_count} | Score: {score_percent}%
    </div>
</header>

<div class="container">
    <div class="sidebar">
        {sidebar_html}
    </div>
    <div class="content">
        <div class="subunit-deck">
            {subunit_cards_html}
        </div>
        <input type="text" id="searchInput" placeholder="Search..." style="margin-bottom:6px; padding:4px; width:100%;"/>
        <div class="table-wrap">
            <table id="questionsTable">
                <thead>
                    <tr>
                        <th>#</th><th>Subunit</th><th>Topic</th><th>Question</th>
                        <th>Your Answer</th><th>Correct Answer</th><th>Correct?</th><th>Explanation</th>
                    </tr>
                </thead>
                <tbody>
                    {table_rows_html}
                </tbody>
            </table>
        </div>
    </div>
</div>

<script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
<script>
// --- Highlights and search ---
function resetHighlights(){{
    $('#questionsTable tbody tr').removeClass('highlight-pulse');
}}

function filterTopic(topic){{
    resetHighlights();
    var rows = $('#questionsTable tbody tr').filter('[data-topic="'+topic+'"]');
    rows.addClass('highlight-pulse');
    $('#questionsTable tbody').prepend(rows);
    if(rows.length) rows[0].scrollIntoView({{behavior:'smooth', block:'center'}});
}}

function filterSubunit(idx){{
    resetHighlights();
    var subunit = $('.subunit-card').eq(idx).find('h5').text().split(' — ')[0];
    var rows = $('#questionsTable tbody tr').filter('[data-subunit="'+subunit+'"]');
    rows.addClass('highlight-pulse');
    $('#questionsTable tbody').prepend(rows);
    if(rows.length) rows[0].scrollIntoView({{behavior:'smooth', block:'center'}});
}}

// Search input
$('#searchInput').on('input', function(){{
    var val = $(this).val().toLowerCase();
    $('#questionsTable tbody tr').show().filter(function(){{
        return $(this).text().toLowerCase().indexOf(val) === -1;
    }}).hide();
}});
</script>
</body>
</html>
"""

with open(OUT_HTML,"w",encoding="utf-8") as f:
    f.write(html_content)
print(f"✅ Dashboard HTML written to {OUT_HTML}")

# -----------------------------
# PDF CHARTS
# -----------------------------
pdf = FPDF('P','mm','A4')
pdf.set_auto_page_break(auto=True, margin=15)
pdf.add_page()
pdf.set_font("Arial","B",14)
pdf.cell(0,10,"Quiz Charts Summary",ln=True, align='C')
pdf.ln(6)
for idx,(subunit, subdf) in enumerate(df.groupby('Subunit')):
    counts = subdf['Correct?'].value_counts()
    correct = counts.get('Yes',0)
    incorrect = counts.get('No',0)
    plt.figure(figsize=(4,0.6))
    plt.bar([0,1],[correct,incorrect], color=['#b7e4c7','#ffc9c9'])
    plt.xticks([0,1],['Correct','Incorrect'])
    plt.ylabel("Count")
    buf = BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=120)
    plt.close()
    buf.seek(0)
    img_path = f"tmp_{idx}.png"
    with open(img_path,'wb') as fimg: fimg.write(buf.read())
    pdf.set_font("Arial","B",12)
    pdf.cell(0,8,f"{subunit}",ln=True)
    pdf.image(img_path, w=100)
    pdf.ln(4)
    os.remove(img_path)
pdf.output(OUT_PDF)
print(f"✅ PDF charts written to {OUT_PDF}")
