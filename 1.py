# -*- coding: utf-8 -*-
import requests
from bs4 import BeautifulSoup
import time
import os

INPUT_FILE = "domains.txt"     # 待查询的域名列表文件
OUTPUT_FILE = "备案结果.txt"    # 保存已备案结果
PROGRESS_FILE = "progress.txt" # 保存进度，用于断点续跑

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/129.0.0.0 Safari/537.36"
}

def load_progress():
    """读取上次处理到的进度"""
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    return 0

def save_progress(index):
    """保存进度"""
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        f.write(str(index))

def save_result(domain, icp, nature, company, date):
    """保存结果到文件"""
    with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
        f.write(f"{domain}\t{icp}\t{nature}\t{company}\t{date}\n")

def check_icp(domain):
    """查询备案信息"""
    url = f"http://aizhan.com/cha/{domain}/"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.encoding = "utf-8"
    except Exception as e:
        print(f"[SKIP] {domain} -> 请求失败: {e}")
        return None

    if resp.status_code != 200:
        print(f"[SKIP] {domain} -> 状态码异常 {resp.status_code}")
        return None

    soup = BeautifulSoup(resp.text, "html.parser")
    icp_number = soup.find("a", id="icp_icp")
    icp_type = soup.find("span", id="icp_type")
    icp_company = soup.find("span", id="icp_company")
    icp_date = soup.find("span", id="icp_passtime")

    if icp_number is None:
        print(f"[SKIP] {domain} -> 页面无备案信息")
        return None

    icp_text = icp_number.get_text(strip=True)

    # 判断是否为未备案
    if icp_text == "-" or icp_text == "":
        print(f"[SKIP] {domain} -> 未备案")
        return None

    return {
        "icp": icp_text,
        "type": icp_type.get_text(strip=True) if icp_type else "",
        "company": icp_company.get_text(strip=True) if icp_company else "",
        "date": icp_date.get_text(strip=True) if icp_date else ""
    }

def main():
    # 读取域名列表
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        domains = [line.strip() for line in f if line.strip()]

    start_index = load_progress()
    print(f"[INFO] 从第 {start_index} 个域名继续")

    for i, domain in enumerate(domains[start_index:], start=start_index):
        result = check_icp(domain)
        if result:
            save_result(domain, result["icp"], result["type"], result["company"], result["date"])
            print(f"[SAVE] {domain} -> 已备案，已写入文件")
        # 保存进度
        save_progress(i + 1)
        time.sleep(1)  # 避免请求过快被封

    print("[DONE] 全部域名处理完成")

if __name__ == "__main__":
    main()
