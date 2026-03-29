"""
Retail360 - Step 5: Automated Analytics Report
================================================
Generates charts from the cleaned data and sends an automated
HTML email report with key business insights.

This mirrors exactly what Varon built at Deloitte —
Python automation that generates reports and delivers via email.
Here it's applied to a modern data analytics context.

SETUP:
- Uses Gmail SMTP. Enable 'App Passwords' in your Google account:
  Google Account → Security → 2-Step Verification → App Passwords
- Update EMAIL_CONFIG below with your credentials
"""

import os
import sqlite3
import smtplib
import pandas as pd
import matplotlib
matplotlib.use("Agg")   # Non-interactive backend for server/script use
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from datetime import datetime

# ── CONFIG ─────────────────────────────────────────────────────────────────
DB_PATH      = "data/retail360.db"
CHARTS_DIR   = "output/charts"
REPORTS_DIR  = "output/reports"

EMAIL_CONFIG = {
    "sender":    "varonreddyme66@gmail.com",       # ← Your Gmail
    "password":  "tdpd yxmp mwek eygm",     # ← Gmail App Password
    "recipient": "varonreddyme66@gmail.com",       # ← Who gets the report
    "subject":   f"Retail360 Analytics Report — {datetime.now().strftime('%b %Y')}"
}

# Chart style
sns.set_theme(style="whitegrid", palette="Blues_d")
plt.rcParams.update({"font.family": "sans-serif", "font.size": 11})


# ── DATA LOADING ───────────────────────────────────────────────────────────
def load_data():
    conn = sqlite3.connect(DB_PATH)

    monthly = pd.read_sql("""
        SELECT order_year, order_month,
               COUNT(DISTINCT order_id) AS orders,
               ROUND(SUM(price), 2)     AS revenue
        FROM sales
        GROUP BY order_year, order_month
        ORDER BY order_year, order_month
    """, conn)
    monthly["period"] = monthly["order_year"].astype(str) + "-" + monthly["order_month"].astype(str).str.zfill(2)

    top_categories = pd.read_sql("""
        SELECT category, ROUND(SUM(price), 2) AS revenue
        FROM sales
        WHERE category != 'uncategorised'
        GROUP BY category ORDER BY revenue DESC LIMIT 10
    """, conn)

    state_revenue = pd.read_sql("""
        SELECT customer_state, ROUND(SUM(price), 2) AS revenue
        FROM sales GROUP BY customer_state ORDER BY revenue DESC LIMIT 10
    """, conn)

    payment_types = pd.read_sql("""
        SELECT payment_type, COUNT(DISTINCT order_id) AS orders
        FROM sales WHERE payment_type IS NOT NULL
        GROUP BY payment_type ORDER BY orders DESC
    """, conn)

    late_by_state = pd.read_sql("""
        SELECT customer_state,
               ROUND(SUM(CASE WHEN is_late THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS late_pct
        FROM sales WHERE delivery_days IS NOT NULL
        GROUP BY customer_state HAVING COUNT(*) > 100
        ORDER BY late_pct DESC LIMIT 8
    """, conn)

    summary = pd.read_sql("""
        SELECT COUNT(DISTINCT order_id)   AS total_orders,
               COUNT(DISTINCT customer_id) AS total_customers,
               ROUND(SUM(price), 2)       AS total_revenue,
               ROUND(AVG(price), 2)       AS avg_order_value,
               ROUND(AVG(delivery_days),1) AS avg_delivery_days,
               SUM(CASE WHEN is_late THEN 1 ELSE 0 END) AS late_orders
        FROM sales
    """, conn)

    conn.close()
    return monthly, top_categories, state_revenue, payment_types, late_by_state, summary


# ── CHART GENERATION ───────────────────────────────────────────────────────
def chart_monthly_revenue(monthly):
    fig, ax1 = plt.subplots(figsize=(12, 4))
    ax2 = ax1.twinx()

    ax1.bar(monthly["period"], monthly["revenue"] / 1e6, color="#1F4E79", alpha=0.8, label="Revenue (M BRL)")
    ax2.plot(monthly["period"], monthly["orders"], color="#E05C2A", linewidth=2, marker="o", markersize=4, label="Orders")

    ax1.set_ylabel("Revenue (Million BRL)", color="#1F4E79")
    ax2.set_ylabel("Order Count", color="#E05C2A")
    ax1.set_title("Monthly Revenue & Order Volume", fontsize=13, fontweight="bold", pad=12)
    plt.xticks(rotation=45, ha="right", fontsize=8)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=9)

    plt.tight_layout()
    path = os.path.join(CHARTS_DIR, "monthly_revenue.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Chart saved: {path}")
    return path


def chart_top_categories(top_categories):
    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(top_categories["category"][::-1],
                   top_categories["revenue"][::-1] / 1e6,
                   color=sns.color_palette("Blues_d", len(top_categories)))
    ax.set_xlabel("Revenue (Million BRL)")
    ax.set_title("Top 10 Product Categories by Revenue", fontsize=13, fontweight="bold", pad=12)
    for bar, val in zip(bars, top_categories["revenue"][::-1]):
        ax.text(bar.get_width() + 0.01, bar.get_y() + bar.get_height() / 2,
                f"{val/1e6:.1f}M", va="center", fontsize=9)
    plt.tight_layout()
    path = os.path.join(CHARTS_DIR, "top_categories.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Chart saved: {path}")
    return path


def chart_payment_types(payment_types):
    fig, ax = plt.subplots(figsize=(6, 5))
    colors = ["#1F4E79", "#2E75B6", "#4BAAD3", "#9DC3E6"]
    wedges, texts, autotexts = ax.pie(
        payment_types["orders"], labels=payment_types["payment_type"],
        autopct="%1.1f%%", startangle=90,
        colors=colors[:len(payment_types)], pctdistance=0.8
    )
    for at in autotexts:
        at.set_fontsize(10)
    ax.set_title("Payment Method Distribution", fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()
    path = os.path.join(CHARTS_DIR, "payment_types.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Chart saved: {path}")
    return path


def chart_late_deliveries(late_by_state):
    fig, ax = plt.subplots(figsize=(8, 4))
    colors = ["#A32D2D" if x > 15 else "#1F4E79" for x in late_by_state["late_pct"]]
    ax.bar(late_by_state["customer_state"], late_by_state["late_pct"], color=colors)
    ax.axhline(y=late_by_state["late_pct"].mean(), color="orange", linestyle="--", linewidth=1.5, label=f"Avg: {late_by_state['late_pct'].mean():.1f}%")
    ax.set_xlabel("State")
    ax.set_ylabel("Late Delivery %")
    ax.set_title("Late Delivery Rate by State (Top 8)", fontsize=13, fontweight="bold", pad=12)
    ax.legend(fontsize=9)
    plt.tight_layout()
    path = os.path.join(CHARTS_DIR, "late_deliveries.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Chart saved: {path}")
    return path


# ── EMAIL REPORT ───────────────────────────────────────────────────────────
def build_html_report(summary, chart_paths):
    s = summary.iloc[0]
    late_pct = round(s["late_orders"] * 100 / s["total_orders"], 1)

    html = f"""
    <html><body style="font-family:Arial,sans-serif;max-width:800px;margin:auto;color:#1a1a1a">
    <div style="background:#1F4E79;padding:24px 32px;border-radius:8px 8px 0 0">
      <h1 style="color:white;margin:0;font-size:22px">Retail360 Analytics Report</h1>
      <p style="color:#9DC3E6;margin:6px 0 0">Generated: {datetime.now().strftime('%d %B %Y, %H:%M')} | Source: Olist Brazilian E-commerce Dataset</p>
    </div>

    <div style="padding:24px 32px;background:#f8f9fa;border:1px solid #dee2e6;border-top:none">
      <h2 style="color:#1F4E79;border-bottom:2px solid #1F4E79;padding-bottom:6px">Business Snapshot</h2>
      <table style="width:100%;border-collapse:collapse">
        <tr>
          {"".join(f'<td style="text-align:center;padding:12px;background:white;border-radius:6px;margin:4px;border:1px solid #dee2e6"><div style="font-size:22px;font-weight:bold;color:#1F4E79">{val}</div><div style="font-size:11px;color:#666">{label}</div></td>'
          for val, label in [
              (f"{int(s['total_orders']):,}", "Total Orders"),
              (f"{int(s['total_customers']):,}", "Unique Customers"),
              (f"R$ {s['total_revenue']/1e6:.1f}M", "Total Revenue"),
              (f"R$ {s['avg_order_value']:.0f}", "Avg Order Value"),
              (f"{s['avg_delivery_days']:.0f} days", "Avg Delivery"),
              (f"{late_pct}%", "Late Delivery Rate"),
          ])}
        </tr>
      </table>

      <h2 style="color:#1F4E79;margin-top:28px;border-bottom:2px solid #1F4E79;padding-bottom:6px">Revenue Trend</h2>
      <img src="cid:monthly_revenue" style="width:100%;border-radius:6px"/>

      <h2 style="color:#1F4E79;margin-top:28px;border-bottom:2px solid #1F4E79;padding-bottom:6px">Top Product Categories</h2>
      <img src="cid:top_categories" style="width:100%;border-radius:6px"/>

      <div style="display:flex;gap:16px;margin-top:16px">
        <div style="flex:1">
          <h2 style="color:#1F4E79;border-bottom:2px solid #1F4E79;padding-bottom:6px">Payment Methods</h2>
          <img src="cid:payment_types" style="width:100%;border-radius:6px"/>
        </div>
        <div style="flex:1">
          <h2 style="color:#1F4E79;border-bottom:2px solid #1F4E79;padding-bottom:6px">Late Deliveries by State</h2>
          <img src="cid:late_deliveries" style="width:100%;border-radius:6px"/>
        </div>
      </div>

      <p style="margin-top:28px;font-size:11px;color:#999;text-align:center">
        Retail360 Pipeline · Built with Python, SQLite, AWS S3 & Athena · github.com/varonreddy/retail360
      </p>
    </div>
    </body></html>
    """
    return html


def send_email_report(html, chart_paths):
    msg = MIMEMultipart("related")
    msg["Subject"] = EMAIL_CONFIG["subject"]
    msg["From"]    = EMAIL_CONFIG["sender"]
    msg["To"]      = EMAIL_CONFIG["recipient"]

    msg.attach(MIMEText(html, "html"))

    chart_cids = {
        "monthly_revenue": chart_paths[0],
        "top_categories":  chart_paths[1],
        "payment_types":   chart_paths[2],
        "late_deliveries": chart_paths[3],
    }

    for cid, path in chart_cids.items():
        with open(path, "rb") as f:
            img = MIMEImage(f.read())
            img.add_header("Content-ID", f"<{cid}>")
            img.add_header("Content-Disposition", "inline", filename=os.path.basename(path))
            msg.attach(img)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(EMAIL_CONFIG["sender"], EMAIL_CONFIG["password"])
        server.sendmail(EMAIL_CONFIG["sender"], EMAIL_CONFIG["recipient"], msg.as_string())

    print(f"\nReport emailed to: {EMAIL_CONFIG['recipient']}")


def save_html_report(html):
    """Also save the report as a local HTML file."""
    os.makedirs(REPORTS_DIR, exist_ok=True)
    path = os.path.join(REPORTS_DIR, f"retail360_report_{datetime.now().strftime('%Y%m')}.html")
    with open(path, "w") as f:
        f.write(html)
    print(f"Report saved locally: {path}")
    return path


# ── MAIN ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("RETAIL360 — Step 5: Auto Report")
    print("-" * 40)

    os.makedirs(CHARTS_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)

    print("\nLoading data...")
    monthly, top_categories, state_revenue, payment_types, late_by_state, summary = load_data()

    print("\nGenerating charts...")
    chart_paths = [
        chart_monthly_revenue(monthly),
        chart_top_categories(top_categories),
        chart_payment_types(payment_types),
        chart_late_deliveries(late_by_state),
    ]

    print("\nBuilding HTML report...")
    html = build_html_report(summary, chart_paths)
    save_html_report(html)

    print("\nSending email report...")
    try:
        send_email_report(html, chart_paths)
    except Exception as e:
        print(f"Email failed (check EMAIL_CONFIG): {e}")
        print("Report is saved locally in output/reports/ — open in browser to preview.")

    print("\nStep 5 complete. Retail360 pipeline finished end-to-end.")
