Add-Type -AssemblyName System.Drawing

$OutDir = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\docs\frontend\design"))
$W = 1440
$H = 960

function Brush($hex) {
    New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml($hex))
}

function Pen($hex, $width = 1) {
    New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml($hex), $width)
}

function Font-Ui($size, $style = [System.Drawing.FontStyle]::Regular) {
    New-Object System.Drawing.Font("Segoe UI", $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
}

function Round-Fill($g, $brush, $x, $y, $w, $h, $r) {
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    $p.AddArc($x, $y, $d, $d, 180, 90)
    $p.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $p.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $p.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $p.CloseFigure()
    $g.FillPath($brush, $p)
    $p.Dispose()
}

function Round-Stroke($g, $pen, $x, $y, $w, $h, $r) {
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    $p.AddArc($x, $y, $d, $d, 180, 90)
    $p.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $p.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $p.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $p.CloseFigure()
    $g.DrawPath($pen, $p)
    $p.Dispose()
}

function Text($g, $text, $x, $y, $size, $color = "#0f172a", $style = [System.Drawing.FontStyle]::Regular, $maxW = 1000, $maxH = 80) {
    $f = Font-Ui $size $style
    $b = Brush $color
    $rect = New-Object System.Drawing.RectangleF($x, $y, $maxW, $maxH)
    $fmt = New-Object System.Drawing.StringFormat
    $fmt.Trimming = [System.Drawing.StringTrimming]::EllipsisCharacter
    $g.DrawString($text, $f, $b, $rect, $fmt)
    $fmt.Dispose()
    $b.Dispose()
    $f.Dispose()
}

function Card($g, $x, $y, $w, $h, $title, $lines, $accent = "#0b5cff") {
    $white = Brush "#ffffff"
    $line = Pen "#dbe4f0" 2
    Round-Fill $g $white $x $y $w $h 12
    Round-Stroke $g $line $x $y $w $h 12
    $a = Brush $accent
    Round-Fill $g $a ($x + 22) ($y + 22) 42 42 10
    $a.Dispose()
    Text $g $title ($x + 80) ($y + 24) 24 "#0f172a" ([System.Drawing.FontStyle]::Bold) ($w - 104) 36
    $lineY = $y + 82
    foreach ($lineText in $lines) {
        $dot = Brush "#14b8a6"
        $g.FillEllipse($dot, $x + 28, $lineY + 8, 10, 10)
        $dot.Dispose()
        Text $g $lineText ($x + 48) $lineY 18 "#475569" ([System.Drawing.FontStyle]::Regular) ($w - 72) 30
        $lineY += 34
    }
    $line.Dispose()
    $white.Dispose()
}

function Header($g, $title, $subtitle, $kind) {
    $navy = Brush "#031b3f"
    Round-Fill $g $navy 32 28 1376 96 16
    $navy.Dispose()
    Text $g "UKImmigrationCompass" 64 58 28 "#ffffff" ([System.Drawing.FontStyle]::Bold) 260 40
    Text $g $kind 1160 58 22 "#bfdbfe" ([System.Drawing.FontStyle]::Regular) 200 40
    Text $g $title 64 160 42 "#031b3f" ([System.Drawing.FontStyle]::Bold) 860 60
    Text $g $subtitle 66 222 22 "#475569" ([System.Drawing.FontStyle]::Regular) 980 42
}

function Chart {
    param(
        $g,
        [int]$x,
        [int]$y,
        [int]$chartW,
        [int]$chartH
    )
    $x = [int]($x | Select-Object -First 1)
    $y = [int]($y | Select-Object -First 1)
    $chartW = [int]($chartW | Select-Object -First 1)
    $chartH = [int]($chartH | Select-Object -First 1)
    $panel = Brush "#eff6ff"
    Round-Fill $g $panel $x $y $chartW $chartH 12
    $panel.Dispose()
    $p = Pen "#0b5cff" 5
    $pts = @(
        (New-Object System.Drawing.Point -ArgumentList ($x + 32), ($y + $chartH - 46)),
        (New-Object System.Drawing.Point -ArgumentList ($x + 150), ($y + $chartH - 112)),
        (New-Object System.Drawing.Point -ArgumentList ($x + 260), ($y + $chartH - 82)),
        (New-Object System.Drawing.Point -ArgumentList ($x + 390), ($y + 72)),
        (New-Object System.Drawing.Point -ArgumentList ($x + $chartW - 36), ($y + 42))
    )
    $g.DrawLines($p, [System.Drawing.Point[]]$pts)
    $p.Dispose()
}

function Public-Page($file, $title, $subtitle, $cards, $mode = "cards") {
    $bmp = New-Object System.Drawing.Bitmap($W, $H)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::ClearTypeGridFit
    $bg = Brush "#f8fbff"
    $g.FillRectangle($bg, 0, 0, $W, $H)
    $bg.Dispose()
    Header $g $title $subtitle "Public Website"

    if ($mode -eq "timeline") {
        $x = 105
        $y = 330
        $step = 178
        $p = Pen "#bfdbfe" 6
        $g.DrawLine($p, $x + 32, $y + 42, 1288, $y + 42)
        $p.Dispose()
        for ($i = 0; $i -lt $cards.Count; $i++) {
            $circle = Brush "#0b5cff"
            $g.FillEllipse($circle, $x + ($i * $step), $y, 84, 84)
            $circle.Dispose()
            Text $g ([string]($i + 1)) ($x + ($i * $step) + 30) ($y + 24) 26 "#ffffff" ([System.Drawing.FontStyle]::Bold) 28 36
            Card $g ($x + ($i * $step) - 40) 470 156 240 $cards[$i][0] @($cards[$i][1], $cards[$i][2]) "#38bdf8"
        }
    } elseif ($mode -eq "pricing") {
        for ($i = 0; $i -lt $cards.Count; $i++) {
            $x = 96 + ($i * 426)
            $accent = @("#38bdf8", "#0b5cff", "#f59e0b")[$i]
            Card $g $x 340 360 420 $cards[$i][0] @($cards[$i][1], $cards[$i][2], $cards[$i][3], $cards[$i][4]) $accent
            Text $g $cards[$i][5] ($x + 28) 690 34 $accent ([System.Drawing.FontStyle]::Bold) 220 48
        }
    } else {
        $left = Brush "#e0f2fe"
        Round-Fill $g $left 76 322 530 466 18
        $left.Dispose()
        Text $g "Page structure preview" 120 368 30 "#031b3f" ([System.Drawing.FontStyle]::Bold) 380 46
        Chart -g $g -x 118 -y 446 -chartW 420 -chartH 190
        Text $g "Top navigation, hero, content modules, CTA and trust elements follow the shared public website system." 120 675 20 "#475569" ([System.Drawing.FontStyle]::Regular) 400 90
        for ($i = 0; $i -lt $cards.Count; $i++) {
            $cx = 664 + (($i % 2) * 342)
            $cy = 322 + ([math]::Floor($i / 2) * 224)
            Card $g $cx $cy 304 184 $cards[$i][0] @($cards[$i][1], $cards[$i][2]) "#0b5cff"
        }
    }

    $g.Dispose()
    $bmp.Save((Join-Path $OutDir $file), [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
}

function Workspace-Page($file, $title, $subtitle, $active, $mainCards, $railCards) {
    $bmp = New-Object System.Drawing.Bitmap($W, $H)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::ClearTypeGridFit
    $bg = Brush "#f8fbff"
    $g.FillRectangle($bg, 0, 0, $W, $H)
    $bg.Dispose()
    $side = Brush "#031b3f"
    $g.FillRectangle($side, 0, 0, 276, $H)
    $side.Dispose()
    Text $g "UKImmigrationCompass" 38 34 30 "#ffffff" ([System.Drawing.FontStyle]::Bold) 260 44
    $items = @("Workspace", "Chat", "Application", "Evaluation", "Materials", "Appointments", "Files", "Messages", "Settings")
    $y = 112
    foreach ($item in $items) {
        if ($item -eq $active) {
            $sel = Brush "#0b5cff"
            Round-Fill $g $sel 24 ($y - 10) 224 48 10
            $sel.Dispose()
            Text $g $item 54 $y 20 "#ffffff" ([System.Drawing.FontStyle]::Bold) 160 32
        } else {
            Text $g $item 54 $y 20 "#bfdbfe" ([System.Drawing.FontStyle]::Regular) 160 32
        }
        $y += 62
    }

    Text $g $title 326 46 34 "#031b3f" ([System.Drawing.FontStyle]::Bold) 620 48
    Text $g $subtitle 328 98 19 "#64748b" ([System.Drawing.FontStyle]::Regular) 720 42
    $pill = Brush "#e0f2fe"
    Round-Fill $g $pill 1160 46 188 48 24
    $pill.Dispose()
    Text $g "UK Visa Case" 1192 59 18 "#0b5cff" ([System.Drawing.FontStyle]::Bold) 132 26

    for ($i = 0; $i -lt $mainCards.Count; $i++) {
        $cx = 324 + (($i % 2) * 410)
        $cy = 170 + ([math]::Floor($i / 2) * 238)
        Card $g $cx $cy 370 202 $mainCards[$i][0] @($mainCards[$i][1], $mainCards[$i][2], $mainCards[$i][3]) "#0b5cff"
    }

    $rail = Brush "#ffffff"
    Round-Fill $g $rail 1112 170 276 620 14
    $rail.Dispose()
    $rp = Pen "#dbe4f0" 2
    Round-Stroke $g $rp 1112 170 276 620 14
    $rp.Dispose()
    Text $g "Right rail summary" 1140 206 24 "#031b3f" ([System.Drawing.FontStyle]::Bold) 210 34
    $ry = 268
    foreach ($card in $railCards) {
        $chip = Brush "#eff6ff"
        Round-Fill $g $chip 1140 $ry 220 78 10
        $chip.Dispose()
        Text $g $card[0] 1160 ($ry + 14) 18 "#0f172a" ([System.Drawing.FontStyle]::Bold) 180 24
        Text $g $card[1] 1160 ($ry + 42) 15 "#64748b" ([System.Drawing.FontStyle]::Regular) 170 22
        $ry += 104
    }
    $g.Dispose()
    $bmp.Save((Join-Path $OutDir $file), [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
}

Public-Page "process-page-reference.png" "Process Page" "End-to-end route from free assessment to review, booking and progress tracking." @(
    @("Initial", "Collect context", "Match route"),
    @("Case File", "Applicant facts", "Key dates"),
    @("AI Chat", "Fill gaps", "Flag risks"),
    @("Checklist", "Generate items", "Track status"),
    @("Advisor", "Book slot", "Human review"),
    @("Progress", "Task alerts", "Archive result")
) "timeline"

Public-Page "cases-page-reference.png" "Cases Page" "Scenario cards for common UK visa routes without promising outcomes." @(
    @("Student Visa", "CAS and funds", "Preparation rhythm"),
    @("Skilled Worker", "Sponsor checks", "Employment facts"),
    @("Family Partner", "Relationship proof", "Timeline evidence"),
    @("Visitor", "Visit purpose", "Return ties")
)

Public-Page "pricing-page-reference.png" "Pricing Page" "Three service tiers explain basic, standard and deep evaluation scopes." @(
    @("Basic", "AI report", "Eligibility check", "Risk hints", "Quick start", "Free"),
    @("Standard", "AI + expert review", "Success estimate", "Document advice", "Recommended", "GBP 49"),
    @("Deep", "One-to-one advisor", "Background analysis", "Strategy plan", "Follow-up advice", "GBP 149")
) "pricing"

Workspace-Page "workspace-application-reference.png" "Application" "Manage current visa case, facts, progress and linked documents." "Application" @(
    @("Summary", "Skilled Worker", "Stage: materials", "Deadline: 2026-06-20"),
    @("Applicant Facts", "Education and work", "Family members", "Funds status"),
    @("Timeline", "Assessment done", "Uploads pending", "Advisor review"),
    @("Linked Docs", "Passport scan", "Sponsor proof", "Bank statement")
) @(@("Completion", "68%"), @("Open tasks", "5 items"), @("Next booking", "Wed 14:00"))

Workspace-Page "workspace-evaluation-reference.png" "Evaluation" "Show assessment result, risk level, question history and next actions." "Evaluation" @(
    @("Current Result", "Route: Student", "Chance: higher", "Risk: funds"),
    @("Questions", "Study plan", "Source of funds", "Visa history"),
    @("Risk Factors", "Missing evidence", "Time pressure", "Translation"),
    @("History", "AI draft", "Expert review", "Report delivered")
) @(@("Status", "Reviewed"), @("Risk", "Medium"), @("Actions", "3 items"))

Workspace-Page "workspace-materials-reference.png" "Materials" "Turn visa requirements into an actionable checklist linked to upload and review." "Materials" @(
    @("Progress", "Completed 12", "Missing 4", "Pending 3"),
    @("Identity", "Passport", "BRP or eVisa", "Photo"),
    @("Route Docs", "CAS or CoS", "Offer proof", "Cover note"),
    @("Review Notes", "Format issue", "Translation", "Validity")
) @(@("Uploaded", "15/19"), @("To review", "3 files"), @("Booking", "Available"))

Workspace-Page "workspace-appointments-reference.png" "Appointments" "Choose service type, date, time slot and confirmation reminders." "Appointments" @(
    @("Service Type", "Material review", "Route check", "Advisor call"),
    @("Availability", "8 slots this week", "Chinese support", "Online meeting"),
    @("Calendar", "Date view", "AM and PM", "Timezone hint"),
    @("Confirmation", "Meeting link", "Prep list", "Reminder")
) @(@("Suggested", "Wed 14:00"), @("Duration", "45 min"), @("Status", "Pending"))

Workspace-Page "workspace-files-reference.png" "Files" "Central place for uploads, parsing status, review state and checklist links." "Files" @(
    @("Categories", "Identity", "Funds", "Route docs"),
    @("Documents", "File name", "Size", "Upload time"),
    @("Parsing", "Readable", "Key fields", "Exception"),
    @("Actions", "Preview", "Replace", "Download")
) @(@("Total", "24 files"), @("Parse fail", "1 file"), @("Unlinked", "2 files"))

Workspace-Page "workspace-messages-reference.png" "Messages" "System alerts, advisor replies, material feedback and booking notices." "Messages" @(
    @("Notification List", "System alerts", "Advisor messages", "Material feedback"),
    @("Detail", "Context summary", "Action link", "Related file"),
    @("Filters", "Unread", "Important", "Archived"),
    @("Quick Actions", "View material", "Book advisor", "Mark done")
) @(@("Unread", "6"), @("Important", "2"), @("Latest", "5 min ago"))

Workspace-Page "workspace-settings-reference.png" "Settings" "Manage profile, language, notifications, privacy data and billing." "Settings" @(
    @("Profile", "Name", "Contact", "Location"),
    @("Language", "Simplified Chinese", "English", "Autosave"),
    @("Notifications", "Email", "SMS", "In-app"),
    @("Privacy Billing", "Export data", "Delete account", "Current plan")
) @(@("Language", "Chinese"), @("Notify", "Enabled"), @("Plan", "Standard"))
