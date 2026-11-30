# Draws the Steam Workshop preview image (512x512 PNG, original artwork, no game assets).
# Usage (Windows PowerShell): powershell -ExecutionPolicy Bypass -File tools/make_preview.ps1 [out.png]
param([string]$Out = (Join-Path $PSScriptRoot "..\dist\apocalyptic_3k.png"))

Add-Type -AssemblyName System.Drawing
$size = 512
$bmp = New-Object System.Drawing.Bitmap $size, $size
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

# Background: near-black at the top, ember red at the bottom.
$rect = New-Object System.Drawing.Rectangle 0, 0, $size, $size
$bg = New-Object System.Drawing.Drawing2D.LinearGradientBrush $rect,
    ([System.Drawing.Color]::FromArgb(255, 12, 8, 8)), ([System.Drawing.Color]::FromArgb(255, 120, 22, 8)), 90
$g.FillRectangle($bg, $rect)

# Embers: deterministic scatter of small glowing dots in the lower half.
$rng = New-Object System.Random 3
for ($i = 0; $i -lt 140; $i++) {
    $x = $rng.Next(0, $size); $y = $rng.Next(220, $size); $r = $rng.Next(1, 4)
    $a = $rng.Next(80, 220)
    $c = [System.Drawing.Color]::FromArgb($a, 255, $rng.Next(120, 200), 40)
    $b = New-Object System.Drawing.SolidBrush $c
    $g.FillEllipse($b, $x, $y, $r, $r)
}

# Burning horizon: three dark ridges with a bright edge.
$ridge = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 18, 10, 8))
$pts = @((0, 430), (70, 400), (140, 420), (220, 380), (300, 415), (380, 390), (450, 410), (512, 395), (512, 512), (0, 512))
$poly = $pts | ForEach-Object { New-Object System.Drawing.Point $_[0], $_[1] }
$g.FillPolygon($ridge, [System.Drawing.Point[]]$poly)
$edge = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(200, 255, 140, 40)), 2
$g.DrawLines($edge, [System.Drawing.Point[]]($poly[0..7]))

# Title.
$fmt = New-Object System.Drawing.StringFormat
$fmt.Alignment = [System.Drawing.StringAlignment]::Center
$gold = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 240, 200, 120))
$red = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 230, 60, 30))
$shadow = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(200, 0, 0, 0))
$f1 = New-Object System.Drawing.Font "Georgia", 40, ([System.Drawing.FontStyle]::Bold)
$f2 = New-Object System.Drawing.Font "Georgia", 30, ([System.Drawing.FontStyle]::Bold)
$f3 = New-Object System.Drawing.Font "Georgia", 15, ([System.Drawing.FontStyle]::Italic)
foreach ($o in @(@(3, 3, $shadow), @(0, 0, $null))) {
    $dx = $o[0]; $dy = $o[1]
    $b1 = if ($o[2]) { $o[2] } else { $red }
    $b2 = if ($o[2]) { $o[2] } else { $gold }
    $g.DrawString("APOCALYPTIC", $f1, $b1, (New-Object System.Drawing.RectangleF (0 + $dx), (120 + $dy), $size, 60), $fmt)
    $g.DrawString("THREE KINGDOMS", $f2, $b2, (New-Object System.Drawing.RectangleF (0 + $dx), (180 + $dy), $size, 50), $fmt)
}
$line = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(180, 240, 200, 120)), 1
$g.DrawLine($line, 120, 238, 392, 238)
$g.DrawString("fire  -  famine  -  slaughter", $f3, $gold, (New-Object System.Drawing.RectangleF 0, 248, $size, 30), $fmt)

New-Item -ItemType Directory -Force (Split-Path $Out) | Out-Null
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output "wrote $Out"
