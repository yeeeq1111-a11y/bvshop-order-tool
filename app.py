# -*- coding: utf-8 -*-
from flask import Flask, render_template, request, jsonify
from playwright.sync_api import sync_playwright
from datetime import date
import calendar
import threading
import os

app = Flask(__name__)

# 執行狀態
status = {"running": False, "message": "", "done": False}


def get_last_month_range():
    """取得上個月的第一天和最後一天"""
    today = date.today()
    if today.month == 1:
        year, month = today.year - 1, 12
    else:
        year, month = today.year, today.month - 1
    first_day = date(year, month, 1)
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    return first_day.isoformat(), last_day.isoformat()


def run_automation(start_date, end_date, order_status):
    global status
    status = {"running": True, "message": "啟動瀏覽器中...", "done": False}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            page = browser.new_page()

            status["message"] = "正在登入..."
            page.goto("https://bvshop-manage.bvshop.tw/login", wait_until="networkidle")
            page.wait_for_timeout(2000)
            page.fill('input[name="email"]', "faisem.tw@gmail.com")
            page.fill('input.el-input__inner[type="password"]', "y18wl23p")
            page.wait_for_timeout(500)
            page.click('button[type="submit"]')
            page.wait_for_timeout(8000)

            status["message"] = "前往訂單頁面..."
            page.goto("https://bvshop-manage.bvshop.tw/order", wait_until="networkidle")
            page.wait_for_timeout(3000)

            # 點選進階查詢
            status["message"] = "展開進階查詢..."
            buttons = page.query_selector_all("button")
            for btn in buttons:
                text = btn.inner_text()
                if "\u9032\u968e\u67e5\u8a62" in text:
                    btn.click()
                    break
            page.wait_for_timeout(2000)

            # 選擇訂單狀態
            if order_status and order_status != "全部訂單":
                status["message"] = f"設定訂單狀態: {order_status}..."
                selects = page.query_selector_all('input.el-input__inner[placeholder="請選擇"]')
                if selects:
                    selects[0].click()
                    page.wait_for_timeout(1000)
                    options = page.query_selector_all(".el-select-dropdown__item span")
                    for opt in options:
                        if opt.inner_text().strip() == order_status:
                            opt.click()
                            break
                    page.wait_for_timeout(500)

            # 點選日期範圍按鈕
            status["message"] = "設定日期範圍..."
            date_btn = page.query_selector(".vue-daterange-picker")
            if date_btn:
                date_btn.click()
            page.wait_for_timeout(500)

            # 解析日期
            s_year, s_month, s_day = start_date.split("-")
            e_year, e_month, e_day = end_date.split("-")
            s_month_int = str(int(s_month))
            e_month_int = str(int(e_month))

            # 設定左側日曆的年月
            left_month = page.query_selector(".drp-calendar.left .monthselect")
            if left_month:
                left_month.select_option(value=s_month_int)
            page.wait_for_timeout(300)

            left_year = page.query_selector(".drp-calendar.left .yearselect")
            if left_year:
                left_year.fill("")
                left_year.fill(s_year)
                left_year.press("Enter")
            page.wait_for_timeout(300)

            # 用 data-date 精確點選起始日期
            start_td = page.query_selector(f'.drp-calendar.left td[data-date="{start_date}"]')
            if start_td:
                start_td.click()
            page.wait_for_timeout(300)

            # 設定右側日曆的年月
            right_month = page.query_selector(".drp-calendar.right .monthselect")
            if right_month:
                right_month.select_option(value=e_month_int)
            page.wait_for_timeout(300)

            right_year = page.query_selector(".drp-calendar.right .yearselect")
            if right_year:
                right_year.fill("")
                right_year.fill(e_year)
                right_year.press("Enter")
            page.wait_for_timeout(300)

            # 用 data-date 精確點選結束日期
            end_td = page.query_selector(f'.drp-calendar.right td[data-date="{end_date}"]')
            if end_td:
                end_td.click()
            page.wait_for_timeout(300)

            # 點確認
            apply_btn = page.query_selector("button.applyBtn")
            if apply_btn:
                apply_btn.click()
            page.wait_for_timeout(1000)

            # 點選搜尋按鈕（放大鏡）
            status["message"] = "搜尋中..."
            search_btn = page.query_selector('button .fa-magnifying-glass')
            if search_btn:
                search_btn.evaluate('el => el.closest("button").click()')
            page.wait_for_timeout(5000)

            # 點選「更多操作」
            status["message"] = "匯出訂單中..."
            more_btn = page.locator('button:has(.fa-circle-chevron-up)')
            if more_btn.count() > 0:
                more_btn.first.click()
            page.wait_for_timeout(1500)

            # 點選「全選訂單」
            page.click('a.dropdown-item:has-text("全選訂單")')
            page.wait_for_timeout(2000)

            # 點選「匯出訂單」
            export_btn = page.locator('button:has(.fa-file-export)')
            if export_btn.count() > 0:
                export_btn.first.click()
            page.wait_for_timeout(2000)

            # 點選「確定！」
            confirm_btn = page.query_selector('button.swal2-confirm')
            if confirm_btn:
                confirm_btn.click()
            page.wait_for_timeout(5000)

            # 截圖
            screenshot_path = os.path.join(os.path.dirname(__file__), "static", "result.png")
            os.makedirs(os.path.dirname(screenshot_path), exist_ok=True)
            page.screenshot(path=screenshot_path)

            browser.close()
            status["message"] = "完成！"
            status["done"] = True
            status["running"] = False

    except Exception as e:
        status["message"] = f"錯誤: {str(e)}"
        status["running"] = False
        status["done"] = True


@app.route("/")
def index():
    start, end = get_last_month_range()
    return render_template("index.html", default_start=start, default_end=end)


@app.route("/run", methods=["POST"])
def run():
    if status["running"]:
        return jsonify({"error": "正在執行中，請稍候..."}), 400

    data = request.json
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    order_status = data.get("order_status", "全部訂單")

    if not start_date or not end_date:
        return jsonify({"error": "請輸入起始和結束日期"}), 400

    thread = threading.Thread(target=run_automation, args=(start_date, end_date, order_status))
    thread.start()

    return jsonify({"message": "開始執行..."})


@app.route("/status")
def get_status():
    return jsonify(status)


if __name__ == "__main__":
    print("Web server running at http://localhost:5000")
    app.run(debug=False, port=5000)
