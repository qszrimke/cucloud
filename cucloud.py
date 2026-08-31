

from playwright.sync_api import sync_playwright
from typing import Any
from datetime import datetime
from dotenv import load_dotenv

import argparse
import subprocess
import os
import sys
import time
import socket
import requests
import io
import contextlib

def log(d)->int:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S %s")
    print(f"{now} {d}")

def build_parser() -> argparse.ArgumentParser:
    parser= argparse.ArgumentParser(description="联通云工具集")
    parser.add_argument(
        "action"
        , choices=["openbrw", "status", "ddns","loginiam", "status", "getrds", "backuprds", "createsnapshot"]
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
                "--ipgname"
                , help="ip group name"
                , default=None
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
    parser.add_argument(
            "--ip"
            , help="ddns ip"
            , default=None
            , type=str
        )
        
    return parser
def is_port_listening(host: str, port: int) ->int:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.3)
        s.connect((host, port))
        s.close()
        return 0
    except ( ConnectionRefusedError, TimeoutError, OSError ):
        return 1

def launch_browser(browser_path, endpoint, url) -> int:
    if is_port_listening("127.0.0.1", endpoint) == 0:
        return 0
    cmd=[
        browser_path,
        f"--remote-debugging-port={endpoint}",
        f"--user-data-dir=.cache/chromium/{endpoint}",
        "--no-first-run",
        "--no-default-browser-check",
        "--no-sandbox",
        "--window-size=800,600",
        # "--headless=new",       # ✅无头模式，不会创建任何窗口
        # "--disable-background-timer-throttling",  # 禁止后台页面定时器冻结
        # "--disable-background-networking",
        # "--disable-renderer-backgrounding",
        # "--force-color-profile=srgb",  # 修复截图透明/颜色异常
        # "--virtual-time-budget=5000",  # 虚拟时间，给页面5s执行JS
        url
    ]
    subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    log("browser is runing...")
    

    return 0

def status(page) -> int:
    try:
        log("goto overview page...")
        page.goto(
            url="https://console.cucloud.cn/console/home/monitor",
            wait_until = "domcontentloaded",
            timeout = 60*1000
        )
        log("waite loaded...")
        time.sleep(3)
        log("get status flag ...")
        val = page.locator(".console_char").is_visible(timeout=5000)
        return 0 if val else 1
    except Exception:
        return 1
# IAM 登陆
def iam_login(page, master_id, iam_user, iam_password) -> int:
    if status(page) == 0:
        return 0
    log('go to iam login page ..')
    page.goto(
        url=F"https://console.cucloud.cn/iamLogin?id={master_id}",
        wait_until = "domcontentloaded",
        timeout = 60*1000
    )
    
    # 主账号
    log('type masterid...')
    elMst = page.locator("#login_mainUserName")
    elMst.wait_for(state="visible", timeout=5*60*1000)
    elMst.fill(master_id)

    # IAM用户名
    log('type user...')
    elUsr = page.locator("#login_iamusername")
    elUsr.wait_for(state="visible", timeout=1000)
    elUsr.fill(iam_user)

    # 密码
    log('type password...')
    elPwd = page.locator("#login_password")
    elPwd.wait_for(state="visible", timeout=1000)
    elPwd.fill(iam_password)
    elPwd.press("Enter")
    log('Logged in')
    time.sleep(8)


# 连接 Chromium dev tool 接口
def connect_page(port, url)  -> tuple[Any, Any, Any]:
    playwright = sync_playwright().start()
    browser = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
    pages: list[Any] = []
    for context in browser.contexts:
        pages.extend(context.pages)
    page = next((item for item in pages if url in item.url), None)
    if page is None:
        if len(browser.contexts) > 0:
            ctx = browser.contexts[0]
            page = ctx.new_page()  # 手动新建页面
    return playwright, browser, page


def get_rds_list(page)->str:
    url = "https://console.cucloud.cn/console/mysql/main/instancemanage"
    page.goto(
        url=url,
        wait_until = "domcontentloaded",
        timeout = 60*1000
        )
    btnResID=page.locator("tbody.ant-table-tbody .mysql-mysqlList-instanceName button")
    btnResID.first.wait_for(state="visible", timeout=60*1000)
    for btn in btnResID.all():
        print(btn.text_content().strip())
    return ""

def backup_rds_last(page, id) -> int:
    if id == "" :
        log("E: rds ID can't be empty")
        return 1
    url = "https://console.cucloud.cn/console/mysql/main/instancemanage"
    log("open rds web ...")
    page.goto(
        url=url,
        wait_until = "domcontentloaded",
        timeout = 60*1000
        )

    log("Go to the RDS details page...")
    btn = page.locator(F"text={id}")
    btn.wait_for(state="visible", timeout=60*1000)
    btn.click()

    log("Go to backup and restore...")
    btn = page.locator(F"text=备份恢复")
    btn.wait_for(state="visible", timeout=60*1000)
    btn.click()
    time.sleep(5)
    loc = page.locator('#rc-tabs-0-panel-1  table > tbody > tr:nth-child(1) > td:nth-child(1) > div')
    loc.wait_for(state="visible", timeout=30000)
    backup_name = loc.text_content().strip()
    if backup_name == "暂无数据":
        log(backup_name)
        sys.exit(0)
    log("click download last backup ...")
    btn = page.locator(F"text=下载")
    btn.first.wait_for(state="visible", timeout=60*1000)
    btn.first.click()

    log("get remote url ...")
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
    log([script_path, pn, divOutDUrl.text_content()])
    # stdout, stderr = proc.communicate()
    # log("stdout:",stdout)
    # log("stderr:",stderr)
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
    wait_until = "domcontentloaded",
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

def get_public_ip():
    try:
        res = requests.get('http://ifconfig.me', timeout=8)
        return res.text
    except Exception as e:
        return f"获取失败:{e}"
    
def get_last_log_ip():
    try:
        with open("/var/log/ip.log", "r", encoding="utf-8") as f:
            lines = f.readlines()
            if not lines:
                return None
            last_line = lines[-1].strip()
            ip = last_line.split("] ")[-1]
            return ip
    except FileNotFoundError:
        # 日志文件不存在
        return None
    except Exception:
        return None
    
def update_ddns(page, ipgname, ip) ->int:
    if ip==None:
        ip_addr=get_public_ip()
    else:
        ip_addr=ip
    last_ip= get_last_log_ip()

    if  last_ip != None :
        if  ip_addr == last_ip :
            log("W: IP hasn't been updated!")
            return 1
    
    current_time = time.strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{current_time}] {ip_addr}\n"
    with open("/var/log/ip.log", "a", encoding="utf-8") as f:
        f.write(log_line)


    page.goto(
        url=f"https://console.cucloud.cn/console/slb/instance",
        wait_until = "domcontentloaded",
        timeout = 30000
    )
    loc = page.locator('text="IP地址组"')
    loc.wait_for(state="visible", timeout=60*1000)
    loc.click()

    time.sleep(0.5)
    tbls = page.locator('table')
    tbls.wait_for(state="visible", timeout=60*1000)
    c=tbls.count()
    for i, tbl in enumerate(tbls.all()):
        trs = tbl.locator('tbody tr')
        for n, tr in enumerate(trs.all()):
            locName=tr.locator('.name')
            name = locName.text_content()
            lbl=f"table[{i}/{c}] rows: [ {n} / {trs.count()}] {name}..."
            # print(f"ipgname: {ipgname}\nname: {name}")
            if ipgname is not None and ipgname != name:
                log(f"{lbl} ... skp")
                continue
            loc = tr.locator('text="修改"')
            loc.wait_for(state="visible", timeout=60*1000)
            loc.click()
    
            loc = page.locator('textarea')
            loc.nth(0).wait_for(state="visible", timeout=60*1000)
            iplst=loc.nth(0).text_content()
            log(iplst)
            
            lines = iplst.splitlines()
            new_lines = [line for line in lines if line.strip() != last_ip.strip() and line.strip() != ip_addr.strip()]
            iplst = f"{ip_addr}\n" + "\n".join(new_lines)
            loc.nth(0).fill(iplst)
            

            loc = page.locator('text="确 定"')
            loc.wait_for(state="visible", timeout=60*1000)
            loc.click()
            log("finish!")
    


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
        time.sleep(3)
    try:
        playwright = None
        browser = None
        page = None
        playwright, browser, page  = connect_page(args.listport, "console.cucloud.cn")
    except Exception as exc:
        log(exc)
        sys.exit(1)

    if args.action == "openbrw" or args.action == "loginiam":
        iam_login(page, args.masterid, args.user, args.password)

    if args.action == "status":
        if status(page) == 0:
            log(F"已经登陆")
        else:
            log(F"未登陆")


    if args.action == "getrds":
        f = io.StringIO()
        with contextlib.redirect_stdout(f), contextlib.redirect_stderr(f):
          iam_login(page, args.masterid, args.user, args.password)
        get_rds_list(page)
    if args.action == "backuprds":
        log(F"download rds backup with {args.rds}... ")
        iam_login(page, args.masterid, args.user, args.password)
        backup_rds_last(page, args.rds)
    if args.action == "createsnapshot":
        log("create ecs snapshot... ")
        iam_login(page, args.masterid, args.user, args.password)
        create_snapshot(page, args.expire)
    
    if args.action == "ddns":
        log("upgrade ddns... ")
        iam_login(page, args.masterid, args.user, args.password)
        update_ddns(page, args.ipgname, args.ip)

    keepLive(page)
    return 0

if __name__ == "__main__":
    sys.exit(main())

