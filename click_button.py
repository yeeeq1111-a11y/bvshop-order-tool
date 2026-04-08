# -*- coding: utf-8 -*-
from playwright.sync_api import sync_playwright

# 讓使用者輸入日期
print("=== BVSHOP 訂單進階查詢 ===")
start_year = input("起始年份 (例如 2026): ").strip()
start_month = input("起始月份 (1-12): ").strip()
start_day = input("起始日期 (1-31): ").strip()
end_year = input("結束年份 (例如 2026): ").strip()
end_month = input("結束月份 (1-12): ").strip()
end_day = input("結束日期 (1-31): ").strip()

print(f"\n查詢範圍: {start_year}-{start_month.zfill(2)}-{start_day.zfill(2)} ~ {end_year}-{end_month.zfill(2)}-{end_day.zfill(2)}")
confirm = input("確認？(y/n): ").strip().lower()
if confirm != "y":
    print("已取消")
    exit()

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    page.goto("https://bvshop-manage.bvshop.tw/login", wait_until="networkidle")
    page.wait_for_timeout(2000)

    # 登入
    page.fill('input[name="email"]', "faisem.tw@gmail.com")
    page.fill('input.el-input__inner[type="password"]', "y18wl23p")
    page.wait_for_timeout(500)
    page.click('button[type="submit"]')
    print("登入中...")
    page.wait_for_timeout(8000)

    # 前往訂單頁
    page.goto("https://bvshop-manage.bvshop.tw/order", wait_until="networkidle")
    page.wait_for_timeout(3000)

    # 點選「進階查詢 +」
    buttons = page.query_selector_all("button")
    for btn in buttons:
        text = btn.inner_text()
        if "\u9032\u968e\u67e5\u8a62" in text:
            btn.click()
            print("已展開進階查詢")
            break
    page.wait_for_timeout(2000)

    # 點選日期範圍按鈕 (vue-daterange-picker)
    date_btn = page.query_selector(".vue-daterange-picker")
    if date_btn:
        date_btn.click()
        print("已開啟日期選擇器")
    page.wait_for_timeout(1000)

    # === 設定起始日期 (左側日曆) ===
    # 選擇起始月份
    left_month_select = page.query_selector(".drp-calendar.left .monthselect")
    if left_month_select:
        left_month_select.select_option(value=start_month)
    page.wait_for_timeout(300)

    # 設定起始年份
    left_year_input = page.query_selector(".drp-calendar.left .yearselect")
    if left_year_input:
        left_year_input.fill("")
        left_year_input.fill(start_year)
        left_year_input.press("Enter")
    page.wait_for_timeout(500)

    # 點選起始日期
    left_days = page.query_selector_all(".drp-calendar.left td.available")
    for td in left_days:
        if td.inner_text().strip() == start_day:
            td.click()
            print(f"已選擇起始日期: {start_year}-{start_month}-{start_day}")
            break
    page.wait_for_timeout(500)

    # === 設定結束日期 (右側日曆) ===
    # 選擇結束月份
    right_month_select = page.query_selector(".drp-calendar.right .monthselect")
    if right_month_select:
        right_month_select.select_option(value=end_month)
    page.wait_for_timeout(300)

    # 設定結束年份
    right_year_input = page.query_selector(".drp-calendar.right .yearselect")
    if right_year_input:
        right_year_input.fill("")
        right_year_input.fill(end_year)
        right_year_input.press("Enter")
    page.wait_for_timeout(500)

    # 點選結束日期
    right_days = page.query_selector_all(".drp-calendar.right td.available")
    for td in right_days:
        if td.inner_text().strip() == end_day:
            td.click()
            print(f"已選擇結束日期: {end_year}-{end_month}-{end_day}")
            break
    page.wait_for_timeout(500)

    # 點選套用按鈕
    apply_btn = page.query_selector("button.applyBtn")
    if apply_btn:
        apply_btn.click()
        print("已套用日期範圍")
    page.wait_for_timeout(2000)

    page.screenshot(path="date_result.png")
    print("完成！截圖已儲存為 date_result.png")

    input("按 Enter 關閉瀏覽器...")
    browser.close()
