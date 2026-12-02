$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$final = Split-Path -Parent $repo
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    foreach ($name in @('Articulo_ES_v3.docx', 'Articulo_ES_v3_ANONIMO.docx')) {
        $path = Join-Path $final $name
        $document = $word.Documents.Open($path, $false, $false)
        try {
            for ($i = $document.InlineShapes.Count; $i -ge 1; $i--) {
                $document.InlineShapes.Item($i).Delete()
            }
            foreach ($number in @(1, 2)) {
                $caption = $null
                foreach ($paragraph in $document.Paragraphs) {
                    if ($paragraph.Range.Text.StartsWith("Figura $number.")) {
                        $caption = $paragraph
                        break
                    }
                }
                if ($null -eq $caption) { throw "No se encontró la leyenda de la Figura $number en $name" }
                $figure = if ($number -eq 1) { 'figura1_aprobacion_por_control.png' } else { 'figura2_latencia_invocaciones.png' }
                $imagePath = Join-Path $repo "docs\figuras\$figure"
                $range = $caption.Range.Duplicate
                $range.Collapse(1)
                $image = $document.InlineShapes.AddPicture($imagePath, $false, $true, $range)
                $image.LockAspectRatio = -1
                $image.Width = 430
                $range = $caption.Range.Duplicate
                $range.Collapse(1)
                $range.InsertBefore("`r")
            }
            $document.Save()
        }
        finally { $document.Close() }
    }
}
finally { $word.Quit() }
