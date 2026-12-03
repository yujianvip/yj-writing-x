[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$LayoutHtml,
    [Parameter(Mandatory=$true)][string]$OutputImage,
    [string]$SourceImage,
    [string]$PreviewImage
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

function Get-CssValue([string]$Style, [string]$Property) {
    $match = [regex]::Match($Style, "(?:^|;)\s*$([regex]::Escape($Property))\s*:\s*([^;]+)")
    if (-not $match.Success) { throw "CSS 缺少属性：$Property" }
    return $match.Groups[1].Value.Trim()
}

function Get-Pixels([string]$Value, [float]$CanvasDimension, [float]$CanvasCssWidth) {
    if ($Value -match '^([0-9]+(?:\.[0-9]+)?)%$') { return [single]($CanvasDimension * [single]$Matches[1] / 100) }
    if ($Value -match '^([0-9]+(?:\.[0-9]+)?)px$') { return [single]([single]$Matches[1] * $CanvasDimension / $CanvasCssWidth) }
    throw "不支持的 CSS 尺寸：$Value"
}

function Wrap-Title([string]$Text, [System.Drawing.Font]$Font, [System.Drawing.Graphics]$Graphics, [single]$MaxWidth) {
    $lines = [System.Collections.Generic.List[string]]::new()
    $current = ''
    $enumerator = [System.Globalization.StringInfo]::GetTextElementEnumerator($Text)
    while ($enumerator.MoveNext()) {
        $element = [string]$enumerator.GetTextElement()
        if ($element -eq "`n") { $lines.Add($current.TrimEnd()); $current = ''; continue }
        $candidate = $current + $element
        $measure = $Graphics.MeasureString($candidate, $Font)
        if ($current.Length -gt 0 -and $measure.Width -gt $MaxWidth) {
            $lines.Add($current.TrimEnd())
            $current = $element.TrimStart()
        } else { $current = $candidate }
    }
    if ($current.Length -gt 0) { $lines.Add($current.TrimEnd()) }
    return ($lines -join "`n")
}

$layoutPath = (Resolve-Path -LiteralPath $LayoutHtml).Path
$layoutText = [System.IO.File]::ReadAllText($layoutPath, [System.Text.Encoding]::UTF8)
$bodyMatch = [regex]::Match($layoutText, 'body\s*\{(?<css>[^}]+)\}')
$titleStyleMatch = [regex]::Match($layoutText, '\.title\s*\{(?<css>[^}]+)\}')
$barStyleMatch = [regex]::Match($layoutText, '\.bar\s*\{(?<css>[^}]+)\}')
$titleMatch = [regex]::Match($layoutText, '<div\s+class="title">\s*<div\s+class="bar"\s*>\s*</div>(?<text>.*?)</div>', [System.Text.RegularExpressions.RegexOptions]::Singleline)
$imageMatch = [regex]::Match($layoutText, '<img\s+src="(?<src>[^"]+)"')
if (-not $bodyMatch.Success -or -not $titleStyleMatch.Success -or -not $barStyleMatch.Success -or -not $titleMatch.Success -or -not $imageMatch.Success) {
    throw '封面 HTML 不符合可编辑模板结构；没有改动任何图片。'
}

$title = $titleMatch.Groups['text'].Value -replace '(?i)<br\s*/?>', "`n"
$title = [System.Net.WebUtility]::HtmlDecode(([regex]::Replace($title, '<[^>]+>', '')).Trim())
if ([string]::IsNullOrWhiteSpace($title)) { throw '封面主标题为空；没有改动任何图片。' }

$outputPath = [System.IO.Path]::GetFullPath($OutputImage)
if ([string]::IsNullOrWhiteSpace($SourceImage)) {
    $relativeImage = [System.Net.WebUtility]::HtmlDecode($imageMatch.Groups['src'].Value)
    $SourceImage = [System.IO.Path]::GetFullPath((Join-Path (Split-Path -Parent $layoutPath) $relativeImage))
} else { $SourceImage = (Resolve-Path -LiteralPath $SourceImage).Path }
if (-not (Test-Path -LiteralPath $SourceImage -PathType Leaf)) { throw "封面底图不存在：$SourceImage" }
if ([string]::Equals($SourceImage, $outputPath, [System.StringComparison]::OrdinalIgnoreCase)) { throw '输出路径不能覆盖封面底图。' }

$source = [System.Drawing.Image]::FromFile($SourceImage)
$bitmap = $null
$graphics = $null
$font = $null
$format = $null
$tempOutput = Join-Path (Split-Path -Parent $outputPath) ('.' + [System.IO.Path]::GetFileNameWithoutExtension($outputPath) + '.rendering.png')
try {
    $width = $source.Width
    $height = $source.Height
    $bitmap = [System.Drawing.Bitmap]::new($width, $height, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $bitmap.SetResolution($source.HorizontalResolution, $source.VerticalResolution)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $graphics.DrawImage($source, 0, 0, $width, $height)

    $bodyCss = $bodyMatch.Groups['css'].Value
    $titleCss = $titleStyleMatch.Groups['css'].Value
    $barCss = $barStyleMatch.Groups['css'].Value
    $canvasCssWidth = [single]([regex]::Match((Get-CssValue $bodyCss 'width'), '[0-9]+(?:\.[0-9]+)?').Value)
    $scale = [single]($width / $canvasCssWidth)
    $left = Get-Pixels (Get-CssValue $titleCss 'left') $width $canvasCssWidth
    $top = Get-Pixels (Get-CssValue $titleCss 'top') $height $canvasCssWidth
    $boxWidth = Get-Pixels (Get-CssValue $titleCss 'width') $width $canvasCssWidth
    $baseFontSize = Get-Pixels (Get-CssValue $titleCss 'font-size') $width $canvasCssWidth
    $barWidth = Get-Pixels (Get-CssValue $barCss 'width') $width $canvasCssWidth
    $barHeight = Get-Pixels (Get-CssValue $barCss 'height') $width $canvasCssWidth
    $barMargin = Get-Pixels (Get-CssValue $barCss 'margin-bottom') $width $canvasCssWidth
    $maxTextHeight = [single]($height - $top - $barHeight - $barMargin - ($height * 0.06))
    $fontName = [regex]::Match($bodyCss, "font-family:\s*'([^']+)'").Groups[1].Value
    if ([string]::IsNullOrWhiteSpace($fontName)) { $fontName = 'Microsoft YaHei UI' }

    $barColor = [regex]::Match($barCss, 'background:\s*(#[0-9a-fA-F]{6})').Groups[1].Value
    if ([string]::IsNullOrWhiteSpace($barColor)) { $barColor = '#2FD4E0' }
    $barColor = [System.Drawing.ColorTranslator]::FromHtml($barColor)
    $barBrush = [System.Drawing.SolidBrush]::new($barColor)
    $barRect = [System.Drawing.RectangleF]::new($left, $top, $barWidth, $barHeight)
    $barPath = [System.Drawing.Drawing2D.GraphicsPath]::new()
    $radius = [single]($barHeight / 2)
    $barPath.AddArc($barRect.X, $barRect.Y, 2*$radius, 2*$radius, 180, 90)
    $barPath.AddArc($barRect.Right-2*$radius, $barRect.Y, 2*$radius, 2*$radius, 270, 90)
    $barPath.AddArc($barRect.Right-2*$radius, $barRect.Bottom-2*$radius, 2*$radius, 2*$radius, 0, 90)
    $barPath.AddArc($barRect.X, $barRect.Bottom-2*$radius, 2*$radius, 2*$radius, 90, 90)
    $barPath.CloseFigure()
    $graphics.FillPath($barBrush, $barPath)

    $format = [System.Drawing.StringFormat]::new([System.Drawing.StringFormat]::GenericDefault)
    $format.Trimming = [System.Drawing.StringTrimming]::None
    $fontSize = $baseFontSize
    $wrapped = ''
    do {
        if ($font) { $font.Dispose() }
        $font = [System.Drawing.Font]::new($fontName, $fontSize, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
        $wrapped = Wrap-Title $title $font $graphics $boxWidth
        $measure = $graphics.MeasureString($wrapped, $font, [System.Drawing.SizeF]::new($boxWidth, $maxTextHeight), $format)
        if ($measure.Height -le $maxTextHeight) { break }
        $fontSize -= [single](2 * $scale)
    } while ($fontSize -gt [single](36 * $scale))
    if ($measure.Height -gt $maxTextHeight) { throw '主标题无法在封面标题区完整排下；请缩短 HTML 主标题。' }

    $textRect = [System.Drawing.RectangleF]::new($left, $top + $barHeight + $barMargin, $boxWidth, $maxTextHeight)
    $shadowBrush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(220, 0, 0, 0))
    $titleBrush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::White)
    $shadowOffset = [single](4 * $scale)
    $shadowRect = [System.Drawing.RectangleF]::new($textRect.X + $shadowOffset, $textRect.Y + $shadowOffset, $textRect.Width, $textRect.Height)
    $graphics.DrawString($wrapped, $font, $shadowBrush, $shadowRect, $format)
    $graphics.DrawString($wrapped, $font, $titleBrush, $textRect, $format)

    $outputDir = Split-Path -Parent $outputPath
    if (-not (Test-Path -LiteralPath $outputDir)) { New-Item -ItemType Directory -Path $outputDir -Force | Out-Null }
    $bitmap.Save($tempOutput, [System.Drawing.Imaging.ImageFormat]::Png)
    Move-Item -LiteralPath $tempOutput -Destination $outputPath -Force

    if ($PreviewImage) {
        $previewPath = [System.IO.Path]::GetFullPath($PreviewImage)
        $previewWidth = [Math]::Max(1, [int][Math]::Round($width / 4))
        $previewHeight = [Math]::Max(1, [int][Math]::Round($height / 4))
        $preview = [System.Drawing.Bitmap]::new($previewWidth, $previewHeight)
        $previewGraphics = [System.Drawing.Graphics]::FromImage($preview)
        $previewGraphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $previewGraphics.DrawImage($bitmap, 0, 0, $previewWidth, $previewHeight)
        $previewDir = Split-Path -Parent $previewPath
        if (-not (Test-Path -LiteralPath $previewDir)) { New-Item -ItemType Directory -Path $previewDir -Force | Out-Null }
        $preview.Save($previewPath, [System.Drawing.Imaging.ImageFormat]::Png)
        $previewGraphics.Dispose()
        $preview.Dispose()
    }

    $result = Get-Item -LiteralPath $outputPath
    [pscustomobject]@{
        output = $outputPath
        source = $SourceImage
        title = $title
        width = $width
        height = $height
        bytes = $result.Length
        font_size = [Math]::Round($fontSize, 1)
        wrapped_title = $wrapped
        preview = $PreviewImage
    } | ConvertTo-Json -Compress
} finally {
    if (Test-Path -LiteralPath $tempOutput) { Remove-Item -LiteralPath $tempOutput -Force }
    if ($font) { $font.Dispose() }
    if ($format) { $format.Dispose() }
    if ($graphics) { $graphics.Dispose() }
    if ($bitmap) { $bitmap.Dispose() }
    if ($source) { $source.Dispose() }
}
