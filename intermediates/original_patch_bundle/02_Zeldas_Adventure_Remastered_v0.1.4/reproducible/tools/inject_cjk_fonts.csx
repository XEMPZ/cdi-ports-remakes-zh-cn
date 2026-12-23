// Inject generated CJK bitmap atlases into the isolated ZAR v0.1.4 build.
// Run from /workspace/ZAR_CN_work with UndertaleModCli load <data.win> -s tools/inject_cjk_fonts.csx -o <output.win>.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json.Linq;
using UndertaleModLib.Util;

EnsureDataLoaded();

string assetsDir = Path.GetFullPath(Path.Combine(Environment.CurrentDirectory, "build", "font_assets"));
string manifestPath = Path.Combine(assetsDir, "manifest.json");
if (!File.Exists(manifestPath))
    throw new ScriptException($"Font manifest not found: {manifestPath}");

JObject manifest = JObject.Parse(File.ReadAllText(manifestPath));
JArray fontAssets = (JArray)manifest["font_assets"];
if (fontAssets == null || fontAssets.Count != 17)
    throw new ScriptException("Expected exactly 17 generated font assets.");
if (Data.Fonts.Count != 17)
    throw new ScriptException($"Unexpected source font count: {Data.Fonts.Count}; expected 17.");

int textureIndex = Data.EmbeddedTextures.Count;
int pageItemIndex = Data.TexturePageItems.Count;
int updatedFonts = 0;
int appendedGlyphs = 0;

foreach (JObject asset in fontAssets)
{
    string fontName = (string)asset["Name"];
    string atlasFile = (string)asset["AtlasFile"];
    string fontManifestFile = (string)asset["ManifestFile"];
    string atlasPath = Path.Combine(assetsDir, atlasFile);
    string fontManifestPath = Path.Combine(assetsDir, fontManifestFile);
    if (!File.Exists(atlasPath) || !File.Exists(fontManifestPath))
        throw new ScriptException($"Missing atlas or glyph manifest for {fontName}.");

    JObject fontMeta = JObject.Parse(File.ReadAllText(fontManifestPath));
    UndertaleFont font = Data.Fonts.ByName(fontName);
    if (font == null)
        throw new ScriptException($"Source font not found: {fontName}");
    if (font.Glyphs.Count != (int)fontMeta["OriginalGlyphCount"])
        throw new ScriptException($"Unexpected source glyph count for {fontName}: {font.Glyphs.Count}");

    int width = (int)fontMeta["AtlasWidth"];
    int height = (int)fontMeta["AtlasHeight"];
    if (width <= 0 || height <= 0 || width > 2048 || height > 2048)
        throw new ScriptException($"Invalid atlas dimensions for {fontName}: {width}x{height}");

    UndertaleEmbeddedTexture texture = new UndertaleEmbeddedTexture();
    texture.Name = new UndertaleString($"Texture {textureIndex++}");
    texture.TextureData.Image = GMImage.FromPng(File.ReadAllBytes(atlasPath));
    Data.EmbeddedTextures.Add(texture);

    UndertaleTexturePageItem pageItem = new UndertaleTexturePageItem();
    pageItem.Name = new UndertaleString($"PageItem {pageItemIndex++}");
    pageItem.TexturePage = texture;
    pageItem.SourceX = 0;
    pageItem.SourceY = 0;
    pageItem.SourceWidth = (ushort)width;
    pageItem.SourceHeight = (ushort)height;
    pageItem.TargetX = 0;
    pageItem.TargetY = 0;
    pageItem.TargetWidth = (ushort)width;
    pageItem.TargetHeight = (ushort)height;
    pageItem.BoundingWidth = (ushort)width;
    pageItem.BoundingHeight = (ushort)height;
    Data.TexturePageItems.Add(pageItem);

    Dictionary<ushort, UndertaleFont.Glyph> existing = font.Glyphs.ToDictionary(g => g.Character);
    JArray glyphMeta = (JArray)fontMeta["Glyphs"];
    if (glyphMeta == null || glyphMeta.Count != (int)fontMeta["GlyphCount"])
        throw new ScriptException($"Invalid glyph manifest for {fontName}.");

    HashSet<ushort> seen = new HashSet<ushort>();
    foreach (JObject g in glyphMeta)
    {
        ushort character = (ushort)(int)g["Character"];
        if (!seen.Add(character))
            throw new ScriptException($"Duplicate U+{character:X4} in {fontName} manifest.");

        UndertaleFont.Glyph glyph;
        if (!existing.TryGetValue(character, out glyph))
        {
            glyph = new UndertaleFont.Glyph();
            glyph.Character = character;
            font.Glyphs.Add(glyph);
            appendedGlyphs++;
        }
        glyph.SourceX = (ushort)(int)g["SourceX"];
        glyph.SourceY = (ushort)(int)g["SourceY"];
        glyph.SourceWidth = (ushort)(int)g["SourceWidth"];
        glyph.SourceHeight = (ushort)(int)g["SourceHeight"];
        glyph.Shift = (short)(int)g["Shift"];
        glyph.Offset = (short)(int)g["Offset"];
    }

    if (font.Glyphs.Count != (int)fontMeta["GlyphCount"])
        throw new ScriptException($"Final glyph count mismatch for {fontName}: {font.Glyphs.Count}");
    font.RangeStart = (ushort)(int)fontMeta["RangeStart"];
    font.RangeEnd = (uint)(int)fontMeta["RangeEnd"];
    font.Texture = pageItem;
    updatedFonts++;
}

if (updatedFonts != 17)
    throw new ScriptException($"Only updated {updatedFonts} fonts.");
ScriptMessage($"CJK font injection complete: {updatedFonts} fonts, {appendedGlyphs} new glyph records, {Data.EmbeddedTextures.Count} embedded textures.");
