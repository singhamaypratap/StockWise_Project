"""Analytics queries for the Dashboard and Reports page (Member 5)."""
from datetime import date, timedelta

from .database import fetch_all, fetch_one
from .inventory import inventory_stats


def sales_summary():
    row = fetch_one("SELECT COUNT(*) AS bills, COALESCE(SUM(total),0) AS revenue FROM sales")
    units = fetch_one("SELECT COALESCE(SUM(quantity),0) AS n FROM sale_items")["n"]
    bills, revenue = row["bills"], round(row["revenue"], 2)
    return {"bills": bills, "revenue": revenue, "units_sold": units,
            "average_bill": round(revenue / bills, 2) if bills else 0.0}


def dashboard_summary():
    """Everything the Dashboard needs in one dictionary."""
    data = sales_summary()
    stats = inventory_stats()
    data.update(stats)
    return data


def category_report():
    """Units, bills and revenue per category (line totals, before any invoice-level discount)."""
    return fetch_all("""
        SELECT category, SUM(quantity) AS units, ROUND(SUM(line_total),2) AS revenue,
               COUNT(DISTINCT sale_id) AS bills
        FROM sale_items GROUP BY category ORDER BY revenue DESC""")


def top_products(limit=5):
    return fetch_all("""
        SELECT product_name, SUM(quantity) AS units, ROUND(SUM(line_total),2) AS revenue
        FROM sale_items GROUP BY product_id, product_name
        ORDER BY units DESC, revenue DESC LIMIT ?""", (limit,))


def daily_sales(days=7):
    """Revenue for each of the last `days` days (zero for days with no sales)."""
    start = date.today() - timedelta(days=days - 1)
    rows = fetch_all("""SELECT substr(sale_date,1,10) AS day, SUM(total) AS revenue
                        FROM sales WHERE substr(sale_date,1,10) >= ? GROUP BY day""",
                     (start.isoformat(),))
    by_day = {r["day"]: r["revenue"] for r in rows}
    result = []
    for i in range(days):
        d = start + timedelta(days=i)
        result.append((d.strftime("%d %b"), round(by_day.get(d.isoformat(), 0.0), 2)))
    return result


def recent_invoices(limit=8):
    return fetch_all("SELECT * FROM sales ORDER BY sale_id DESC LIMIT ?", (limit,))


def stock_by_category():
    return fetch_all("""SELECT category, SUM(quantity) AS units, ROUND(SUM(price*quantity),2) AS value
                        FROM products GROUP BY category ORDER BY value DESC""")
