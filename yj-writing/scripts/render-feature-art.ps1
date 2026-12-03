param([Parameter(Mandatory)][string]$Plan)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$planFile = (Resolve-Path -LiteralPath $Plan).Path
$root = Split-Path -Parent $planFile
$skill = Split-Path -Parent $PSScriptRoot
$matrix = (Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $skill 'references\image-delivery-profiles.json') | ConvertFrom-Json).platforms
$entries = Get-Content -Raw -Encoding UTF8 -LiteralPath $planFile | ConvertFrom-Json
$sideAssets = @{}
foreach ($side in 'left','right') {
    $sideAssets[$side] = [Drawing.Image]::FromFile((Join-Path $skill "assets\robot-branded-$side.png"))
}

function Add-Headline($graphics, $text, $bounds, $angle) {
    $state=$graphics.Save()
    if ($angle) {
        $cx=$bounds.X+$bounds.Width/2
        $cy=$bounds.Y+$bounds.Height/2
        $graphics.TranslateTransform($cx,$cy)
        $graphics.RotateTransform([single]$angle)
        $graphics.TranslateTransform(-$cx,-$cy)
    }
    $pixels=[int]($bounds.Height*.86)
    $font=[Drawing.Font]::new('Microsoft YaHei',$pixels,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)
    $size=$graphics.MeasureString($text,$font)
    while (($size.Width -gt $bounds.Width -or $size.Height -gt $bounds.Height*1.08) -and $pixels -gt 14) {
        $font.Dispose()
        $pixels-=2
        $font=[Drawing.Font]::new('Microsoft YaHei',$pixels,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)
        $size=$graphics.MeasureString($text,$font)
    }
    $x=[single]$bounds.X
    $y=[single]($bounds.Y+($bounds.Height-$size.Height)/2)
    $shadow=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(165,45,5,12))
    $graphics.DrawString($text,$font,$shadow,[single]($x+3),[single]($y+4))
    $graphics.DrawString($text,$font,[Drawing.Brushes]::White,$x,$y)
    $graphics.Restore($state)
    $shadow.Dispose()
    $font.Dispose()
}

function Get-Bounds($box,$w,$h) {
    [Drawing.RectangleF]::new($w*$box[0],$h*$box[1],$w*$box[2],$h*$box[3])
}

foreach ($item in $entries) {
    $target = $matrix.($item.platform_id).ratio_targets.($item.role)
    if (!$target -or $target.pixels.Count -ne 2) {
        throw "图片交付矩阵缺少 $($item.platform_id)/$($item.role) 的画布。"
    }
    $w=[int]$target.pixels[0]
    $h=[int]$target.pixels[1]
    $art=[Drawing.Image]::FromFile((Join-Path $root $item.source))
    $canvas=[Drawing.Bitmap]::new($w,$h)
    $g=[Drawing.Graphics]::FromImage($canvas)
    $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.SmoothingMode=[Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $baseColor=[Drawing.ColorTranslator]::FromHtml('#0B1B2A')
    $g.Clear($baseColor)

    # 保留完整场景层，不拉伸。不同画幅拥有独立版面参数。
    $s=[Math]::Min($w/$art.Width,$h/$art.Height)
    $aw=[int]($art.Width*$s)
    $ah=[int]($art.Height*$s)
    $ax=[int](($w-$aw)/2)
    $ay=if ($h -gt $w -and !$item.native_title_surface) { $h-$ah } else { [int](($h-$ah)/2) }
    $g.DrawImage($art,$ax,$ay,$aw,$ah)
    if ($ay -gt 1 -and !$item.native_title_surface) {
        $strip=[Drawing.Rectangle]::new(0,$ay-1,$w,[int]($h*.13))
        $fade=[Drawing.Drawing2D.LinearGradientBrush]::new($strip,$baseColor,[Drawing.Color]::FromArgb(0,$baseColor),90.0)
        $g.FillRectangle($fade,$strip)
        $fade.Dispose()
    }

    if (!$item.native_title_surface) {
        $top=[int]($h*$item.band_top)
        $rise=[int]($h*$item.band_rise)
        $left=[int]($w*.047)
        $right=[int]($w*.948)
        $height=[int]($h*$item.band_height)
        $cut=[int]($w*.032)
        $bg=[Drawing.Rectangle]::new($left,$top-$rise,$right-$left,$height+$rise)
        $paint=[Drawing.Drawing2D.LinearGradientBrush]::new($bg,[Drawing.ColorTranslator]::FromHtml('#D8221F'),[Drawing.ColorTranslator]::FromHtml('#711323'),10.0)
        $rim=[Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml('#FD5A46'),[single]([Math]::Max(2,$w*.0026)))
        $outline=[Drawing.Point[]]@(
            [Drawing.Point]::new($left+$cut,$top),
            [Drawing.Point]::new($right,$top-$rise),
            [Drawing.Point]::new($right-$cut,$top-$rise+$height),
            [Drawing.Point]::new($left,$top+$height))
        $g.FillPolygon($paint,$outline)
        $g.DrawLine($rim,$outline[0],$outline[1])
        $paint.Dispose()
        $rim.Dispose()
    }

    $robot=$sideAssets[$item.robot_side]
    $rw=[int]($w*$item.robot_width)
    $rh=[int]($rw*$robot.Height/$robot.Width)
    $margin=[int]($w*.014)
    $rx=if ($item.robot_side -eq 'left') { $margin } else { $w-$rw-$margin }
    # 完整保留胸标，透明边缘随画布落在底部。
    $g.DrawImage($robot,$rx,$h-$rh,$rw,$rh)
    Add-Headline $g $item.title (Get-Bounds $item.title_box $w $h) $item.title_angle
    $out = Join-Path $root $item.path
    [IO.Directory]::CreateDirectory((Split-Path -Parent $out)) | Out-Null
    $canvas.Save($out,[Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $canvas.Dispose()
    $art.Dispose()
}
foreach ($r in $sideAssets.Values) { $r.Dispose() }
