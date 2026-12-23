using System;
using System.IO;
using System.Linq;

EnsureDataLoaded();
string output = Environment.GetEnvironmentVariable("FONT_METRICS_OUT") ?? throw new Exception("FONT_METRICS_OUT must be set");
var font = Data.Fonts.First(f => f.Name?.Content == "font_mashanzheng");
Directory.CreateDirectory(Path.GetDirectoryName(output));
using (var w = new StreamWriter(output, false, new System.Text.UTF8Encoding(false))) {
    w.WriteLine($"# font={font.Name.Content}\tem={font.EmSize}\tlineHeight={font.LineHeight}\tascender={font.Ascender}\trangeStart={font.RangeStart}\trangeEnd={font.RangeEnd}");
    w.WriteLine("codepoint\tx\ty\tw\th\tshift\toffset");
    foreach (var g in font.Glyphs.OrderBy(g => g.Character))
        w.WriteLine($"{(int)g.Character:X}\t{g.SourceX}\t{g.SourceY}\t{g.SourceWidth}\t{g.SourceHeight}\t{g.Shift}\t{g.Offset}");
}
Console.WriteLine($"Exported {font.Glyphs.Count} glyph metrics to {output}");
