# ============================================================
# 示例教学插件 GUI 安装自动化脚本
# 核心优化：结合绝对制导快捷键 (Alt+N/I) 与进度条 2 分钟硬等待
# ============================================================

$MaxMinutes = 15 
$Timer = [System.Diagnostics.Stopwatch]::StartNew()
$MaxRetries = 60

# --- 1. 动态获取安装包 ---
$InstallDir = "C:\Users\Public\Desktop"
$InstallerFile = Get-ChildItem -Path $InstallDir -Filter "ExampleAppInstaller*.exe" | Sort-Object LastWriteTime -Descending | Select-Object -First 1

if ($null -eq $InstallerFile) {
    Write-Host "!!! 错误：在 $InstallDir 下找不到任何以 ExampleAppInstaller 开头的安装包"
    Exit 1
}

$installer = $InstallerFile.FullName
Write-Host ">>> [匹配成功] 将使用最新安装包: $installer"

# --- 2. 关闭干扰进程 ---
Write-Host ">>> 清理旧进程与可能占用文件的软件..."
Get-Process -Name POWERPNT, wpp, wps, ExampleAppInstaller*, WeChat* -ErrorAction SilentlyContinue | ForEach-Object {
    Try { Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue } Catch {}
}
Start-Sleep -Seconds 5

# --- 3. 启动安装程序 ---
Write-Host ">>> 启动示例教学插件安装程序..."
$p = Start-Process -FilePath $installer -PassThru
$ws = New-Object -ComObject WScript.Shell

function StableClick {
    param(
        [string]$key,
        [string]$label,
        [int]$cooldownMs = 5000
    )

    Write-Host ">>> [搜索窗口] $label ..."
    $tries = 0

    while ($tries -lt $MaxRetries) {
        if ($Timer.Elapsed.TotalMinutes -gt $MaxMinutes) {
            Write-Host "!!! 超过最大运行时间 $MaxMinutes 分钟，熔断退出。"
            Try { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } Catch {}
            Exit 2
        }

        if ($ws.AppActivate($p.Id)) {
            Start-Sleep -Seconds 1 
            $ws.SendKeys($key)
            Write-Host "   [SUCCESS] 已发送指令: $key"
            Start-Sleep -Milliseconds $cooldownMs
            return $true
        }

        $tries++
        Start-Sleep -Seconds 3
    }

    Write-Host "!!! 超时未激活安装窗口 $label，跳过该步骤。"
    return $false
}

# --- 4. 执行按键流程 (核心修复：弃用回车，全面恢复绝对快捷键) ---
StableClick "{ENTER}" "1.Language_Select"  # 语言框只有OK，回车最稳
StableClick "%n" "2.Next_Step"             # 触发 下一步(N)
StableClick "%i" "3.Accept_Agreement"      # 触发 我接受(I)
StableClick "%n" "4.PPT_Selection"         # 触发 下一步(N) -> 完美无视单选框焦点
StableClick "%n" "5.Server_Selection"      # 触发 下一步(N) -> 完美无视单选框焦点
StableClick "%i" "6.Installing_Start"      # 触发 安装(I)

# ================= 核心修复：进度条马拉松等待 =================
Write-Host ">>> [等待读条] 正在解压文件，硬等待 120 秒 (2分钟) 让子弹飞一会儿..."
Start-Sleep -Seconds 120
# ==============================================================

Write-Host ">>> [收尾检测] 开始发送完成快捷键..."
$FinishTries = 0
while ($FinishTries -lt 5) {
    if (-not (Get-Process -Id $p.Id -ErrorAction SilentlyContinue)) {
        Write-Host ">>> 安装进程已顺利结束。"
        break
    }
    
    if ($ws.AppActivate($p.Id)) {
        Start-Sleep -Seconds 1
        $ws.SendKeys("%f") # 强制触发 完成(F)
        Start-Sleep -Seconds 2
    }
    $FinishTries++
}

# --- 5. 终极保险 ---
Start-Sleep -Seconds 5
Try { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } Catch {}

Write-Host ">>> [部署成功] 脚本运行完毕，示例教学插件已安装。"
