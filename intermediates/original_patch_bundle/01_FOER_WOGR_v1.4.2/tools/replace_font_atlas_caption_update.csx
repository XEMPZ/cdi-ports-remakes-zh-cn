using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UndertaleModLib;
using UndertaleModLib.Models;
using UndertaleModLib.Util;

EnsureDataLoaded();
string game = Environment.GetEnvironmentVariable("GAME_ID") ?? throw new Exception("GAME_ID must be FOER or WOGR");
string atlasPath = Environment.GetEnvironmentVariable("FONT_ATLAS") ?? throw new Exception("FONT_ATLAS must be set");
string glyphMapPath = Environment.GetEnvironmentVariable("FONT_GLYPH_MAP") ?? throw new Exception("FONT_GLYPH_MAP must be set");
var font = Data.Fonts.First(f => f.Name?.Content == "font_mashanzheng");
var originalItem = font.Texture ?? throw new Exception("Target font has no texture page item");
var targetGroup = Data.TextureGroupInfo.FirstOrDefault(g => g.Name?.Content == "Default")
    ?? throw new Exception("Default texture group not found");
var image = GMImage.FromPng(File.ReadAllBytes(atlasPath), false);
if (image.Width != 2048 || image.Height != 512)
    throw new Exception($"Unexpected atlas size {image.Width}x{image.Height}; expected 2048x512");

UndertaleEmbeddedTexture page;
UndertaleTexturePageItem item;
if (originalItem.TexturePage?.TextureWidth == image.Width && originalItem.TexturePage?.TextureHeight == image.Height) {
    // Replace the existing injected page in-place so the Russian-slot translations remain intact
    // and the resource/group page count does not grow on each rebuild.
    page = originalItem.TexturePage;
    if (!Data.EmbeddedTextures.Any(t => t == page)) throw new Exception("Current font page is not in EmbeddedTextures");
    page.TextureData = new UndertaleEmbeddedTexture.TexData { Image = image };
    page.TextureLoaded = true;
    page.TextureWidth = image.Width;
    page.TextureHeight = image.Height;
    page.TextureInfo = targetGroup;
    if (!targetGroup.TexturePages.Any(r => r.Resource == page))
        targetGroup.TexturePages.Add(new UndertaleResourceById<UndertaleEmbeddedTexture, UndertaleChunkTXTR>(page));
    item = originalItem;
} else {
    // For a clean base data.win, add the new page and page item once.
    string pageName = "Texture " + Data.EmbeddedTextures.Count;
    string itemName = "PageItem " + Data.TexturePageItems.Count;
    Func<string, UndertaleString> getOrAddString = value => {
        var found = Data.Strings.FirstOrDefault(s => s.Content == value);
        if (found != null) return found;
        var created = new UndertaleString(value);
        Data.Strings.Add(created);
        return created;
    };
    page = new UndertaleEmbeddedTexture {
        Name = getOrAddString(pageName),
        TextureData = new UndertaleEmbeddedTexture.TexData { Image = image },
        TextureExternal = false,
        TextureLoaded = true,
        TextureWidth = image.Width,
        TextureHeight = image.Height,
        TextureInfo = targetGroup,
        IndexInGroup = targetGroup.TexturePages.Count
    };
    Data.EmbeddedTextures.Add(page);
    targetGroup.TexturePages.Add(new UndertaleResourceById<UndertaleEmbeddedTexture, UndertaleChunkTXTR>(page));
    item = new UndertaleTexturePageItem {
        Name = getOrAddString(itemName),
        TexturePage = page,
        SourceX = 0,
        SourceY = 0,
        SourceWidth = (ushort)image.Width,
        SourceHeight = (ushort)image.Height,
        TargetX = 0,
        TargetY = 0,
        TargetWidth = (ushort)image.Width,
        TargetHeight = (ushort)image.Height,
        BoundingWidth = (ushort)image.Width,
        BoundingHeight = (ushort)image.Height
    };
    Data.TexturePageItems.Add(item);
    font.Texture = item;
}

var mapped = new Dictionary<int, UndertaleFont.Glyph>();
foreach (string line in File.ReadAllLines(glyphMapPath)) {
    if (String.IsNullOrWhiteSpace(line)) continue;
    var p = line.Split('\t');
    if (p.Length != 7) throw new Exception("Malformed glyph map line: " + line);
    int cp = Int32.Parse(p[0], NumberStyles.HexNumber, CultureInfo.InvariantCulture);
    int x = Int32.Parse(p[1], CultureInfo.InvariantCulture);
    int y = Int32.Parse(p[2], CultureInfo.InvariantCulture);
    int w = Int32.Parse(p[3], CultureInfo.InvariantCulture);
    int h = Int32.Parse(p[4], CultureInfo.InvariantCulture);
    int shift = Int32.Parse(p[5], CultureInfo.InvariantCulture);
    int offset = Int32.Parse(p[6], CultureInfo.InvariantCulture);
    if (cp > UInt16.MaxValue) throw new Exception($"Code point U+{cp:X} exceeds GameMaker Glyph.Character");
    if (x < 0 || y < 0 || w <= 0 || h <= 0 || x + w > image.Width || y + h > image.Height)
        throw new Exception($"Glyph U+{cp:X4} exceeds atlas bounds");
    if (mapped.ContainsKey(cp)) throw new Exception($"Duplicate code point U+{cp:X4} in glyph map");
    mapped.Add(cp, new UndertaleFont.Glyph {
        Character = (ushort)cp,
        SourceX = (ushort)x,
        SourceY = (ushort)y,
        SourceWidth = (ushort)w,
        SourceHeight = (ushort)h,
        Shift = (short)shift,
        Offset = (short)offset
    });
}

// Keep legacy glyphs that are not represented in our generated map (e.g. uncommon symbols),
// but replace every mapped glyph so all coordinates match the new atlas layout.
var kept = font.Glyphs.Where(g => !mapped.ContainsKey((int)g.Character)).ToList();
font.Glyphs.Clear();
foreach (var glyph in kept.Concat(mapped.Values).OrderBy(g => g.Character)) font.Glyphs.Add(glyph);
font.RangeStart = 32;
font.RangeEnd = (uint)font.Glyphs.Max(g => g.Character);
foreach (var glyph in font.Glyphs) {
    if (glyph.SourceX + glyph.SourceWidth > item.SourceWidth || glyph.SourceY + glyph.SourceHeight > item.SourceHeight)
        throw new Exception($"Glyph bounds precheck failed for U+{glyph.Character:X4}");
}
Console.WriteLine($"{game}: mode={(item == originalItem && originalItem.TexturePage == page ? "replace-or-existing" : "add")}, mapped={mapped.Count}, preservedUnmapped={kept.Count}, finalGlyphs={font.Glyphs.Count}, page={page.Name.Content}, atlas={image.Width}x{image.Height}, groupPages={targetGroup.TexturePages.Count}");
