using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json;
using UndertaleModLib.Util;

EnsureDataLoaded();
string outDir = "/workspace/ZAR_CN_work/build/metadata/font_export";
Directory.CreateDirectory(outDir);
var rows = new List<object>();
using (TextureWorker worker = new TextureWorker())
{
    foreach (var font in Data.Fonts)
    {
        if (font == null) continue;
        string name = font.Name?.Content ?? "unnamed";
        string displayName = font.DisplayName?.Content ?? "";
        string png = Path.Combine(outDir, name + ".png");
        if (font.Texture != null) worker.ExportAsPNG(font.Texture, png);
        var glyphs = font.Glyphs.Select(g => new {
            Character = (int)g.Character, SourceX = (int)g.SourceX, SourceY = (int)g.SourceY,
            SourceWidth = (int)g.SourceWidth, SourceHeight = (int)g.SourceHeight,
            Shift = (int)g.Shift, Offset = (int)g.Offset
        }).ToArray();
        var entry = new {
            Name = name, DisplayName = displayName, EmSize = font.EmSize,
            Bold = font.Bold, Italic = font.Italic, Charset = font.Charset,
            AntiAliasing = font.AntiAliasing, ScaleX = font.ScaleX, ScaleY = font.ScaleY,
            RangeStart = font.RangeStart, RangeEnd = font.RangeEnd,
            GlyphCount = font.Glyphs.Count, Glyphs = glyphs, TexturePNG = Path.GetFileName(png)
        };
        rows.Add(entry);
        File.WriteAllText(Path.Combine(outDir, name + ".json"), JsonConvert.SerializeObject(entry, Formatting.Indented));
        Console.WriteLine($"FONT {name} size={font.EmSize} glyphs={font.Glyphs.Count} tex={font.Texture?.SourceWidth}x{font.Texture?.SourceHeight}");
    }
}
File.WriteAllText(Path.Combine(outDir, "fonts.json"), JsonConvert.SerializeObject(rows, Formatting.Indented));
Console.WriteLine($"Exported {rows.Count} fonts to {outDir}");
