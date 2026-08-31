# Cucloud(联通云)

## 一、常用命令
```shell
# 查看登陆状态
cucloud status 

# 打开无头浏览器并自动登陆后台
cucloud openbrw

# 自动登陆后台
cucloud loginiam 

# 获取RDS实例
cucloud getrds

# 下载备份RDS
cucloud backuprds --rds mysql_enjy 

# 创建快照
cucloud createsnapshot --expire 20 

# 修改LBS IP地址组/白名单ip
cucloud.sh ddns 
cucloud.sh ddns --ip 223.85.203.76
# --ipgname 指定ip组名称
cucloud.sh ddns --ipgname "办公内部ip" --ip 223.85.203.76

```

## 二、安装部署
### 1. 下载脚本
```shell
git clone https://github.com/qszrimke/cucloud /opt/cucloud
```
### 2. 创建隔离环境并下载依赖
```shell
/opt/cucloud
python3 -m   venv python_venv
source /opt/cucloud/python_venv/bin/activate
pip install playwright
pip install python-dotenv
```
### 3. 创建启动文件
```shell
cat << EOF >/usr/bin/cucloud
#!/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
source /opt/cucloud/python_venv/bin/activate
python3 /opt/cucloud/cucloud.py $@
deactivate

EOF
```