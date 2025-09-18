# pythermalcomfort 环境设置脚本 (PowerShell)
# 运行此脚本可以永久设置 PYTHONPATH 环境变量

Write-Host "正在设置 pythermalcomfort 环境..." -ForegroundColor Green

# 获取当前脚本所在目录
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = $scriptPath

Write-Host "项目根目录: $projectRoot" -ForegroundColor Yellow

# 检查 pythermalcomfort 包是否存在
if (Test-Path "$projectRoot\pythermalcomfort\__init__.py") {
    Write-Host "✓ 找到 pythermalcomfort 包" -ForegroundColor Green
} else {
    Write-Host "✗ 未找到 pythermalcomfort 包，请检查路径" -ForegroundColor Red
    exit 1
}

# 设置用户级环境变量（永久性）
try {
    [Environment]::SetEnvironmentVariable("PYTHONPATH", "$projectRoot;$env:PYTHONPATH", "User")
    Write-Host "✓ 已设置用户级 PYTHONPATH 环境变量" -ForegroundColor Green
} catch {
    Write-Host "✗ 设置环境变量失败: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# 设置当前会话的环境变量
$env:PYTHONPATH = "$projectRoot;$env:PYTHONPATH"

# 测试导入
Write-Host "正在测试导入..." -ForegroundColor Yellow
try {
    python -c "import pythermalcomfort; print('✓ pythermalcomfort 导入成功')"
    Write-Host "✓ 环境设置成功！" -ForegroundColor Green
} catch {
    Write-Host "✗ 导入测试失败" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "=== 设置完成 ===" -ForegroundColor Cyan
Write-Host "现在您可以在任何地方运行 pythermalcomfort 代码了！" -ForegroundColor Green
Write-Host ""
Write-Host "注意：您需要重新启动命令行或IDE才能使环境变量生效。" -ForegroundColor Yellow
Write-Host ""
Write-Host "要验证设置，请运行: python -c 'import pythermalcomfort; print(\"成功!\")'" -ForegroundColor Cyan



