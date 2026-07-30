

from playwright.sync_api import sync_playwright
from typing import Any
from datetime import datetime
from dotenv import load_dotenv

import argparse
import subprocess
import os
import sys
import time

def build_parser() -> argparse.ArgumentParser:
    parser= argparse.ArgumentParser(description="联通云工具集")
    parser.add_argument(
        "action"
        , choices=["openbrw", "status","loginiam", "status", "getrds", "backuprds", "createsnapshot"]
        , help="list rds object"
    )
    parser.add_argument(
                "--expire"
                , help="Validity period"
                , default=None
                , type=int
            )    
    parser.add_argument(
                "--rds"
                , help="id for mysql"
                , default=None
                , type=str
            )
    parser.add_argument(
            "--listport"
            , help="browser dev tool list port"
            , default=48099
            , type=int
        )
    
    parser.add_argument(
                "--masterid"
                , help="master id"
                , default=os.environ.get("masterid","")
                , type=str
            )
    parser.add_argument(
                "--user"
                , help="IAM user"
                , default=os.environ.get("iam_user","")
                , type=str
            )
    parser.add_argument(
            "--password"
            , help="IAM password"
            , default=os.environ.get("iam_password","")
            , type=str
        )
        
    return parser
def launch_browser(browser_path, endpoint, url) -> int:
    cmd=[
        browser_path,
        f"--remote-debugging-port={endpoint}",
        f"--user-data-dir=.cache/chromium/{endpoint}",
        "--no-first-run",
        "--no-default-browser-check",
        "--no-sandbox",
        url
    ]
    subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return 0

def status(page) -> int:
    try:
        val = page.locator(".console_char").is_visible(timeout=3000)
        return 0 if val else 1
    except Exception:
        return 1
# IAM 登陆
def iam_login(page, master_id, iam_user, iam_password) -> int:
    if status(page) == 0:
        return 0

    page.goto(
        url=F"https://console.cucloud.cn/iamLogin?id={master_id}",
        wait_until = "networkidle",
        timeout = 60*1000
    )
    # 主账号
    elMst = page.locator("#login_mainUserName")
    elMst.wait_for(state="visible", timeout=5*60*1000)
    elMst.fill(master_id)

    # IAM用户名
    elUsr = page.locator("#login_iamusername")
    elUsr.wait_for(state="visible", timeout=1000)
    elUsr.fill(iam_user)

    # 密码
    elPwd = page.locator("#login_password")
    elPwd.wait_for(state="visible", timeout=1000)
    elPwd.fill(iam_password)
    elPwd.press("Enter")


# 连接 Chromium dev tool 接口
def connect_page(port, url)  -> tuple[Any, Any, Any]:
    playwright = sync_playwright().start()
    browser = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
    pages: list[Any] = []
    for context in browser.contexts:
        pages.extend(context.pages)
    page = next((item for item in pages if url in item.url), None)
    return playwright, browser, page


def get_rds_list(page)->str:
    url = "https://console.cucloud.cn/console/mysql/main/instancemanage"
    page.goto(
        url=url,
        wait_until = "networkidle",
        timeout = 60*1000
        )
    btnResID=page.locator("tbody.ant-table-tbody .mysql-mysqlList-instanceName button")
    btnResID.first.wait_for(state="visible", timeout=60*1000)
    for btn in btnResID.all():
        print(btn.text_content().strip())
    return ""

def backup_rds_last(page, id) -> int:
    if id == "" :
        print("E: rds ID can't be empty")
        return 1
    url = "https://console.cucloud.cn/console/mysql/main/instancemanage"
    print("open rds web ...")
    page.goto(
        url=url,
        wait_until = "networkidle",
        timeout = 60*1000
        )

    print("Go to the RDS details page...")
    btn = page.locator(F"text={id}")
    btn.wait_for(state="visible", timeout=60*1000)
    btn.click()

    print("Go to backup and restore...")
    btn = page.locator(F"text=备份恢复")
    btn.wait_for(state="visible", timeout=60*1000)
    btn.click()
    time.sleep(5)
    loc = page.locator('#rc-tabs-0-panel-1  table > tbody > tr:nth-child(1) > td:nth-child(1) > div')
    loc.wait_for(state="visible", timeout=30000)
    backup_name = loc.text_content().strip()
    if backup_name == "暂无数据":
        print(backup_name)
        sys.exit(0)
    print("click download last backup ...")
    btn = page.locator(F"text=下载")
    btn.first.wait_for(state="visible", timeout=60*1000)
    btn.first.click()

    print("get remote url ...")
    divOutDUrl = page.locator("div.ant-modal-body > div.BackUpRevert-content-wrap > div:nth-child(3) > div:nth-child(2)")
    divOutDUrl.wait_for(state="visible", timeout=60*1000)
    script_path = "/root/Documents/THM/om/bin/backup-oa-mysql.sh"
    pn=""
    if id == "mysql_enjy":
        pn="cd-oa.dyjk.cn"
    if id == "mysql_xxzf":
        pn="oa.dyjk.cn"
    proc=subprocess.Popen(
        [script_path, pn, divOutDUrl.text_content(), backup_name],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    print([script_path, pn, divOutDUrl.text_content()])
    # stdout, stderr = proc.communicate()
    # print("stdout:",stdout)
    # print("stderr:",stderr)
    return 0
def keepLive(page)->int:
    js_code = """
    (function(){
        var ifm = document.createElement('iframe');
        ifm.style.width = '1px';
        ifm.style.height = '1px';
        ifm.style.opacity = '0';
        ifm.style.position = 'fixed';
        document.body.appendChild(ifm);
        ifm.src = location.href;

        window._sessionKeepTimer = setInterval(function(){
            try {
                ifm.contentWindow.location.reload();
                console.log("iframe保活刷新成功");
            } catch (err) {
                console.log("保活刷新异常，重建iframe:", err);
                // 出现跨域异常，重新创建iframe
                ifm.remove();
                ifm = document.createElement('iframe');
                ifm.style.width = '1px';
                ifm.style.height = '1px';
                ifm.style.opacity = '0';
                ifm.style.position = 'fixed';
                document.body.appendChild(ifm);
                ifm.src = location.href;
            }
        }, 10 * 60 * 1000);
    })();
    """
    page.evaluate(js_code)
    return 0

def create_snapshot(page, expire) -> int:
  url="https://console.cucloud.cn/console/ecs/snapshot"
  page.goto(
    url=url,
    wait_until = "networkidle",
    timeout = 30000
    )
  btnCreate = page.locator("text=快照")
  btnCreate.first.wait_for(state="visible", timeout=60*1000)
  btnCreate.first.click()

  btnCreate = page.locator("text=创 建")
  btnCreate.wait_for(state="visible", timeout=60*1000)
  btnCreate.click()
  ant_modal = page.locator(".ant-modal")
  for i in range(1, 4):    
    loc=ant_modal.locator(F'.ant-pagination-item-{i} a')
    loc.wait_for(state="visible", timeout=60*1000)
    loc.click()
    loc=ant_modal.locator(".ant-table-cell-fix-left > div > label > span > input")
    loc.wait_for(state="visible", timeout=60*1000)
    loc.click()


  # 快照名字
  loc = ant_modal.locator("#SnapShotDeleteModal")
  loc.wait_for(state="visible", timeout=60*1000)
  now = datetime.now()
  loc.fill(now.strftime("%Y%m%d_%H%M%S"))

  # 自动释放
  loc = ant_modal.locator("div.ant-modal-content > div.ant-modal-body > form > div:nth-child(3) > div > label > span.ant-checkbox > input")
  loc.wait_for(state="visible", timeout=60*1000)
  loc.click()

  # 保留天数
  loc = ant_modal.locator("#retainDatesRul")
  loc.wait_for(state="visible", timeout=60*1000)
  now = datetime.now()
  loc.fill(F"{expire}")

   # 确定
  loc = ant_modal.locator("div.ant-modal-footer > button.ant-btn.ant-btn-primary > span")
  loc.wait_for(state="visible", timeout=60*1000)
  loc.click()



def main() -> int:
    # 加载当前目录 .env 文件
    load_dotenv()

    parser = build_parser()
    args = parser.parse_args()


    if args.action == "openbrw":
        launch_browser(
            browser_path="/usr/bin/chromium",
            endpoint=args.listport,
            url=F"https://console.cucloud.cn/iamLogin?id={args.masterid}"
            )
    try:
        playwright = None
        browser = None
        page = None
        playwright, browser, page  = connect_page(args.listport, "console.cucloud.cn")
    except Exception as exc:
        sys.exit(1)

    if args.action == "openbrw" or args.action == "loginiam":
        iam_login(page, args.masterid, args.user, args.password)

    if args.action == "status":
        if status(page) == 0:
            print(F"已经登陆")
        else:
            print(F"未登陆")


    if args.action == "getrds":
        get_rds_list(page)
    if args.action == "backuprds":
        backup_rds_last(page, args.rds)
    if args.action == "createsnapshot":
            create_snapshot(page, args.expire)

    keepLive(page)
    return 0

if __name__ == "__main__":
    sys.exit(main())

