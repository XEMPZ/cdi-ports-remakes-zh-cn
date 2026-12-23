using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UndertaleModLib.Models;

EnsureDataLoaded();
string game = Environment.GetEnvironmentVariable("GAME_ID") ?? throw new Exception("GAME_ID must be FOER or WOGR");
string glyphMapPath = Environment.GetEnvironmentVariable("FONT_GLYPH_MAP") ?? throw new Exception("FONT_GLYPH_MAP must be set");
string exportPath = Environment.GetEnvironmentVariable("FONT_READBACK_PNG") ?? throw new Exception("FONT_READBACK_PNG must be set");
var font = Data.Fonts.First(f => f.Name?.Content == "font_mashanzheng");
var item = font.Texture ?? throw new Exception("Font texture page item is null");
var page = item.TexturePage ?? throw new Exception("Font texture page is null");
var group = Data.TextureGroupInfo.FirstOrDefault(g => g.Name?.Content == "Default")
    ?? throw new Exception("Default texture group not found");
if (!Data.EmbeddedTextures.Any(t => t == page)) throw new Exception("Font texture page is not in EmbeddedTextures");
if (item.TexturePage != page) throw new Exception("Font does not point at injected texture page");
if (page.TextureInfo != group) throw new Exception("Texture page is not attached to Default group");
if (!group.TexturePages.Any(r => r.Resource == page)) throw new Exception("Default group resource list omits injected page");
if (page.TextureWidth != 2048 || page.TextureHeight != 512) throw new Exception("Texture dimensions mismatch");
if (item.SourceX != 0 || item.SourceY != 0 || item.SourceWidth != 2048 || item.SourceHeight != 512)
    throw new Exception("Font texture page item bounds mismatch");
if (page.TextureData?.Image == null) throw new Exception("Injected image data is unavailable after reload");

var codes = new HashSet<int>();
foreach (string line in File.ReadAllLines(glyphMapPath)) {
    if (String.IsNullOrWhiteSpace(line)) continue;
    var p = line.Split('\t');
    int cp = Int32.Parse(p[0], NumberStyles.HexNumber, CultureInfo.InvariantCulture);
    if (!codes.Add(cp)) throw new Exception($"Duplicate code point U+{cp:X4} in glyph map");
    var g = font.Glyphs.FirstOrDefault(x => x.Character == cp);
    if (g == null) throw new Exception($"Missing glyph U+{cp:X4}");
    if (g.SourceX + g.SourceWidth > item.SourceWidth || g.SourceY + g.SourceHeight > item.SourceHeight)
        throw new Exception($"Glyph U+{cp:X4} is outside the font page item");
}
var missingAscii = Enumerable.Range(32, 95).Where(cp => !font.Glyphs.Any(g => g.Character == cp)).ToArray();
if (missingAscii.Length > 0) throw new Exception("Missing printable ASCII: " + String.Join(",", missingAscii.Select(cp => ((char)cp).ToString())));
var sorted = font.Glyphs.Select(g => (int)g.Character).ToArray();
if (!sorted.SequenceEqual(sorted.OrderBy(cp => cp))) throw new Exception("Font glyph list is not sorted by code point");
Directory.CreateDirectory(Path.GetDirectoryName(exportPath));
using (var output = File.Create(exportPath)) page.TextureData.Image.SavePng(output);
Console.WriteLine($"{game}: READBACK_OK page={page.Name.Content} {page.TextureWidth}x{page.TextureHeight} groupPages={group.TexturePages.Count} glyphs={font.Glyphs.Count} mapCoverage={codes.Count}/{codes.Count} ascii=95/95 range=U+{font.RangeStart:X4}..U+{font.RangeEnd:X4} exported={exportPath}");
