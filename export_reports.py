
import argparse, os, pandas as pd, datetime as dt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle

def export_excel(df: pd.DataFrame, out_path: str):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Attendance")

def export_pdf(df: pd.DataFrame, out_path: str, title: str="Attendance Report"):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    c = canvas.Canvas(out_path, pagesize=A4)
    width, height = A4
    c.setFont("Helvetica-Bold", 16)
    c.drawString(2*cm, height-2*cm, title)

    # Build table data
    data = [list(df.columns)] + df.values.tolist()
    table = Table(data, colWidths=[(width-4*cm)/len(df.columns)]*len(df.columns))
    style = TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("GRID", (0,0), (-1,-1), 0.25, colors.grey),
        ("FONT", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONT", (0,1), (-1,-1), "Helvetica"),
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
    ])
    table.setStyle(style)
    w, h = table.wrapOn(c, width-4*cm, height-6*cm)
    table.drawOn(c, 2*cm, height-3*cm-h)

    c.setFont("Helvetica", 10)
    c.drawString(2*cm, 1.5*cm, f"Generated: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    c.save()

def _load_latest(att_dir: str) -> str:
    import glob
    files = sorted(glob.glob(os.path.join(att_dir, "Attendance-*.csv")))
    return files[-1] if files else ""

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--file", help="CSV file path. Defaults to latest in attendance/")
    p.add_argument("--today", action="store_true", help="Use today's attendance file")
    p.add_argument("--excel", help="Output Excel path")
    p.add_argument("--pdf", help="Output PDF path")
    args = p.parse_args()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    att_dir = os.path.join(root, "attendance")

    csv_file = args.file
    if args.today:
        csv_file = os.path.join(att_dir, f"Attendance-{dt.date.today().strftime('%Y-%m-%d')}.csv")
    if not csv_file:
        csv_file = _load_latest(att_dir)
    if not csv_file or not os.path.exists(csv_file):
        print("No CSV found.")
        raise SystemExit(1)

    df = pd.read_csv(csv_file)

    if args.excel:
        export_excel(df, args.excel)
        print("Excel saved ->", args.excel)
    if args.pdf:
        export_pdf(df, args.pdf, title=f"Attendance Report — {os.path.basename(csv_file)}")
        print("PDF saved ->", args.pdf)
