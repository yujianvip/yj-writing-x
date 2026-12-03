[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$ImagesDirectory,
    [switch]$Recurse
)

$ErrorActionPreference = 'Stop'
$renderer = Join-Path $PSScriptRoot 'compose_cover_title.ps1'
$root = (Resolve-Path -LiteralPath $ImagesDirectory).Path
$outputRoot = Split-Path -Parent $root
$manifestPath = Join-Path $outputRoot '图片清单.json'
$uploadRoot = Join-Path $outputRoot '上传交接'
$layouts = @(Get-ChildItem -LiteralPath $root -Filter 'cover.html' -File -Recurse:$Recurse)
if ($layouts.Count -eq 0) { throw "没有找到 cover.html：$root" }

$results = [System.Collections.Generic.List[object]]::new()
$failed = [System.Collections.Generic.List[string]]::new()
foreach ($layout in $layouts) {
    $output = Join-Path $layout.DirectoryName 'cover.png'
    try {
        $json = & $renderer -LayoutHtml $layout.FullName -OutputImage $output | ConvertFrom-Json
        $results.Add([pscustomobject]@{platform=$layout.Directory.Name; output=$json.output; width=$json.width; height=$json.height; bytes=$json.bytes; title=$json.title})
        $package = Join-Path $uploadRoot $layout.Directory.Name
        if (Test-Path -LiteralPath $package -PathType Container) {
            Copy-Item -LiteralPath $output -Destination (Join-Path $package 'cover.png') -Force
            Set-Content -LiteralPath (Join-Path $package '封面文字.txt') -Value $json.title -Encoding utf8NoBOM
            $readme = Join-Path $package '上传说明.md'
            if (Test-Path -LiteralPath $readme) {
                $readmeText = Get-Content -LiteralPath $readme -Raw
                $readmeText = [regex]::Replace($readmeText, '(?m)^- 封面图：.*$', '- 封面图：`cover.png`（主标题已合成；HTML 可编辑源保留在 `../../images/' + [regex]::Escape($layout.Directory.Name) + '/cover.html`）。')
                Set-Content -LiteralPath $readme -Value $readmeText -Encoding utf8NoBOM
            }
        }
    } catch {
        $failed.Add("$($layout.FullName): $($_.Exception.Message)")
    }
}
if ((Test-Path -LiteralPath $manifestPath -PathType Leaf) -and $failed.Count -eq 0) {
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    foreach ($result in $results) {
        $platform = $manifest.platforms | Where-Object platform_id -eq $result.platform
        $asset = $platform.assets | Where-Object role -eq 'cover' | Select-Object -First 1
        if ($asset) {
            $asset.text = $result.title
            $asset.alt_text = $result.title + '。配图为相关主题的AI概念插画。'
            $asset.width = $result.width
            $asset.height = $result.height
            $asset.bytes = $result.bytes
            if ($asset.status -ne 'reviewed') {
                $asset.status = 'generated'
                $asset.review_notes = '已由HTML可编辑源自动合成标题PNG；仍需目视检查原图与缩略图。'
                $asset.visual_review.composition_checked = $false
                $asset.visual_review.thumbnail_checked = $false
                $asset.visual_review.whitespace_checked = $false
                $asset.visual_review.reviewer_note = '自动渲染已完成，待目视检查标题可读性、构图与缩略图。'
            }
        }
    }
    $manifest | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $manifestPath -Encoding utf8NoBOM
}
$results | ConvertTo-Json -Depth 4
if ($failed.Count -gt 0) {
    $failed | ForEach-Object { [Console]::Error.WriteLine($_) }
    throw "$($failed.Count) 张封面渲染失败；成功 $($results.Count) 张。"
}
