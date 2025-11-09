
import os, glob, pandas as pd, streamlit as st, matplotlib.pyplot as plt, datetime as dt, yaml
from tools.export_reports import export_excel, export_pdf

st.set_page_config(page_title="Attendance Dashboard", layout="wide")
root = os.path.dirname(os.path.abspath(__file__))
att_dir = os.path.join(root, "attendance")

st.title("📊 Face Attendance — Dashboard")

# Latest file selector
files = sorted(glob.glob(os.path.join(att_dir, "Attendance-*.csv")))
if not files:
    st.warning("No attendance files yet. Run the webcam app first.")
    st.stop()

latest = files[-1]
date_str = os.path.basename(latest).replace("Attendance-","").replace(".csv","")
st.sidebar.header("Filters")
sel_file = st.sidebar.selectbox("Attendance file", files, index=len(files)-1, format_func=os.path.basename)
df = pd.read_csv(sel_file)

# Normalize name casing for grouping
df["name"] = df["name"].astype(str)
st.subheader(f"📅 Selected: {os.path.basename(sel_file)}")
st.dataframe(df)

# Charts
st.markdown("### Analytics")
# Count per person
counts = df.groupby("name").size().rename("count").reset_index()
fig1, ax1 = plt.subplots()
ax1.bar(counts["name"], counts["count"])
ax1.set_title("Check-ins per person")
ax1.set_xlabel("Person")
ax1.set_ylabel("Count")
st.pyplot(fig1)

# By hour
try:
    times = pd.to_datetime(df["time"], format="%H:%M:%S", errors="coerce")
    df["hour"] = times.dt.hour
    hour_counts = df.groupby("hour").size().rename("count").reset_index()
    fig2, ax2 = plt.subplots()
    ax2.plot(hour_counts["hour"], hour_counts["count"], marker="o")
    ax2.set_title("Check-ins by hour")
    ax2.set_xlabel("Hour")
    ax2.set_ylabel("Count")
    st.pyplot(fig2)
except Exception:
    st.info("Could not parse times for hourly chart.")

# Export section
st.markdown("### Export")
col1, col2 = st.columns(2)
with col1:
    if st.button("⬇️ Export to Excel (.xlsx)"):
        out_path = os.path.join(root, f"attendance_{date_str}.xlsx")
        export_excel(df, out_path)
        with open(out_path, "rb") as f:
            st.download_button("Download Excel", f, file_name=os.path.basename(out_path), mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
with col2:
    if st.button("⬇️ Export to PDF (.pdf)"):
        out_path = os.path.join(root, f"attendance_{date_str}.pdf")
        export_pdf(df, out_path, title=f"Attendance Report — {date_str}")
        with open(out_path, "rb") as f:
            st.download_button("Download PDF", f, file_name=os.path.basename(out_path), mime="application/pdf")

st.markdown("---")
st.caption("Tip: set a Slack webhook in config.yaml to get real-time notifications when people check in.")
