# Draws one Steam Workshop preview image per pack (512x512 PNG, original artwork, no game
# assets), each with its own colours and motif so the four mods are easy to tell apart.
# Usage (Windows PowerShell): powershell -ExecutionPolicy Bypass -File tools/make_preview.ps1 [outdir]
# Writes <outdir>/<pack>.png (default dist/). The launcher wants it next to <pack>.pack.
param([string]$OutDir = (Join-Path $PSScriptRoot "..\dist"))

Add-Type -AssemblyName System.Drawing
$size = 512

function Col($a, $r, $g, $b) { [System.Drawing.Color]::FromArgb($a, $r, $g, $b) }

$packs = @(
    @{ name = "apoc3k_rout_command"; line1 = "ROUT"; line2 = "& COMMAND"; tag = "no mercy for the fleeing";
       top = (Col 255 8 10 18); bottom = (Col 255 40 60 95); title = (Col 255 200 215 235); accent = (Col 255 190 40 40);
       motif = "spears"; seed = 1 },
    @{ name = "apoc3k_fire"; line1 = "DEVASTATING"; line2 = "FIRE"; tag = "the field burns";
       top = (Col 255 20 6 4); bottom = (Col 255 200 70 10); title = (Col 255 255 220 140); accent = (Col 255 255 120 20);
       motif = "embers"; seed = 2 },
    @{ name = "apoc3k_battle_scale"; line1 = "MASSIVE"; line2 = "BATTLES"; tag = "bigger - deadlier - wearier";
       top = (Col 255 18 14 8); bottom = (Col 255 110 85 40); title = (Col 255 240 205 130); accent = (Col 255 160 30 20);
       motif = "ranks"; seed = 3 },
    @{ name = "apoc3k_supply"; line1 = "SUPPLY"; line2 = "& SEASONS"; tag = "famine - winter - scorched earth";
       top = (Col 255 30 38 48); bottom = (Col 255 150 165 180); title = (Col 255 245 248 252); accent = (Col 255 120 30 25);
       motif = "snow"; seed = 4 }
)

New-Item -ItemType Directory -Force $OutDir | Out-Null
foreach ($p in $packs) {
    $bmp = New-Object System.Drawing.Bitmap $size, $size
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $rect = New-Object System.Drawing.Rectangle 0, 0, $size, $size
    $bg = New-Object System.Drawing.Drawing2D.LinearGradientBrush $rect, $p.top, $p.bottom, 90
    $g.FillRectangle($bg, $rect)
    $rng = New-Object System.Random $p.seed

    switch ($p.motif) {
        "embers" {
            for ($i = 0; $i -lt 220; $i++) {
                $r = $rng.Next(2, 6)
                $b = New-Object System.Drawing.SolidBrush (Col ($rng.Next(90, 230)) 255 ($rng.Next(110, 210)) 30)
                $g.FillEllipse($b, $rng.Next(0, $size), $rng.Next(200, $size), $r, $r)
            }
            # flame tongues along the bottom
            for ($x = -20; $x -lt $size; $x += 34) {
                $h = $rng.Next(60, 150)
                $pts = @((New-Object System.Drawing.Point $x, $size), (New-Object System.Drawing.Point ($x + 22), ($size - $h)),
                         (New-Object System.Drawing.Point ($x + 50), $size))
                $g.FillPolygon((New-Object System.Drawing.SolidBrush (Col 200 255 ($rng.Next(60, 150)) 10)), [System.Drawing.Point[]]$pts)
            }
        }
        "spears" {
            # a broken line of spears, some fallen
            $pen = New-Object System.Drawing.Pen (Col 220 15 18 25), 4
            for ($x = 10; $x -lt $size; $x += 22) {
                $lean = $rng.Next(-30, 30)
                if ($rng.Next(0, 4) -eq 0) { $lean = $rng.Next(80, 160) }
                $g.DrawLine($pen, $x, $size, $x + $lean, 330 + $rng.Next(0, 60))
            }
            $g.FillRectangle((New-Object System.Drawing.SolidBrush $p.accent), 0, 470, $size, 6)
        }
        "ranks" {
            # dense blocks of soldiers (rows of small heads)
            $b = New-Object System.Drawing.SolidBrush (Col 230 20 15 10)
            for ($row = 0; $row -lt 7; $row++) {
                for ($x = 4; $x -lt $size; $x += 9) {
                    $g.FillEllipse($b, $x + ($row % 2) * 4, 360 + $row * 20, 7, 7)
                    $g.FillRectangle($b, $x + ($row % 2) * 4 + 1, 367 + $row * 20, 5, 10)
                }
            }
        }
        "snow" {
            $b = New-Object System.Drawing.SolidBrush (Col 255 30 34 40)
            $pts = @((New-Object System.Drawing.Point 0, 420), (New-Object System.Drawing.Point 120, 330), (New-Object System.Drawing.Point 210, 400),
                     (New-Object System.Drawing.Point 330, 300), (New-Object System.Drawing.Point 512, 410), (New-Object System.Drawing.Point 512, 512),
                     (New-Object System.Drawing.Point 0, 512))
            $g.FillPolygon($b, [System.Drawing.Point[]]$pts)
            for ($i = 0; $i -lt 260; $i++) {
                $r = $rng.Next(2, 5)
                $g.FillEllipse((New-Object System.Drawing.SolidBrush (Col ($rng.Next(120, 255)) 255 255 255)),
                    $rng.Next(0, $size), $rng.Next(0, $size), $r, $r)
            }
        }
    }

    $fmt = New-Object System.Drawing.StringFormat
    $fmt.Alignment = [System.Drawing.StringAlignment]::Center
    $shadow = New-Object System.Drawing.SolidBrush (Col 210 0 0 0)
    $titleB = New-Object System.Drawing.SolidBrush $p.title
    $accentB = New-Object System.Drawing.SolidBrush $p.accent
    $fTop = New-Object System.Drawing.Font "Georgia", 20, ([System.Drawing.FontStyle]::Bold)
    # largest title size (max 46) at which both title lines fit inside the margins
    $fs = 46
    do {
        $f1 = New-Object System.Drawing.Font "Georgia", $fs, ([System.Drawing.FontStyle]::Bold)
        $w = [Math]::Max($g.MeasureString($p.line1, $f1).Width, $g.MeasureString($p.line2, $f1).Width)
        $fs -= 2
    } while ($w -gt ($size - 40) -and $fs -gt 12)
    $f3 = New-Object System.Drawing.Font "Georgia", 16, ([System.Drawing.FontStyle]::Italic)
    foreach ($d in @(3, 0)) {
        $b1 = if ($d) { $shadow } else { $titleB }
        $b2 = if ($d) { $shadow } else { $titleB }
        $g.DrawString("APOCALYPTIC THREE KINGDOMS", $fTop, $b1, (New-Object System.Drawing.RectangleF $d, (60 + $d), $size, 36), $fmt)
        $g.DrawString($p.line1, $f1, $b2, (New-Object System.Drawing.RectangleF $d, (120 + $d), $size, 70), $fmt)
        $g.DrawString($p.line2, $f1, $b2, (New-Object System.Drawing.RectangleF $d, (185 + $d), $size, 70), $fmt)
    }
    $g.FillRectangle($accentB, 140, 104, ($size - 280), 3)
    $g.DrawString($p.tag, $f3, $titleB, (New-Object System.Drawing.RectangleF 0, 262, $size, 30), $fmt)

    $out = Join-Path $OutDir ($p.name + ".png")
    $bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Output "wrote $out"
}
