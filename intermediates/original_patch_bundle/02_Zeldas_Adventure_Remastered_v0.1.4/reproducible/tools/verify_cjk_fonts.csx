// Read-back validation for the CJK bitmap-font injection.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Newtonsoft.Json.Linq;

EnsureDataLoaded();
string projectDir = Environment.CurrentDirectory;
string assetsDir = Path.Combine(projectDir, "build", "font_assets");
JObject manifest = JObject.Parse(File.ReadAllText(Path.Combine(assetsDir, "manifest.json")));
JArray required = (JArray)manifest["required_codepoints"];
JArray assets = (JArray)manifest["font_assets"];
if (Data.Fonts.Count != 17 || assets == null || assets.Count != 17)
    throw new ScriptException("Read-back did not find all 17 expected fonts.");

int checkedFonts = 0;
int requiredPairs = 0;
JArray reportFonts = new JArray();
foreach (JObject item in assets)
{
    string name = (string)item["Name"];
    UndertaleFont font = Data.Fonts.ByName(name);
    if (font == null)
        throw new ScriptException($"Read-back font missing: {name}");
    HashSet<int> glyphs = new HashSet<int>(font.Glyphs.Select(g => (int)g.Character));
    foreach (JToken token in required)
    {
        int cp = (int)token;
        if (!glyphs.Contains(cp))
            throw new ScriptException($"Read-back {name} missing U+{cp:X4}.");
        requiredPairs++;
    }
    string expectedManifestPath = Path.Combine(assetsDir, (string)item["ManifestFile"]);
    JObject expected = JObject.Parse(File.ReadAllText(expectedManifestPath));
    if (font.Glyphs.Count != (int)expected["GlyphCount"])
        throw new ScriptException($"Read-back glyph count mismatch for {name}.");
    if (font.Texture == null || font.Texture.SourceWidth != (ushort)(int)expected["AtlasWidth"] ||
        font.Texture.SourceHeight != (ushort)(int)expected["AtlasHeight"])
        throw new ScriptException($"Read-back atlas reference mismatch for {name}.");
    if (font.Texture.SourceWidth > 2048 || font.Texture.SourceHeight > 2048)
        throw new ScriptException($"Read-back atlas exceeds 2048x2048 for {name}.");
    if (font.RangeStart > (ushort)(int)expected["RangeStart"] || font.RangeEnd < (uint)(int)expected["RangeEnd"])
        throw new ScriptException($"Read-back character range mismatch for {name}.");
    reportFonts.Add(new JObject {
        ["name"] = name,
        ["glyph_count"] = font.Glyphs.Count,
        ["range_start"] = font.RangeStart,
        ["range_end"] = font.RangeEnd,
        ["atlas_width"] = font.Texture.SourceWidth,
        ["atlas_height"] = font.Texture.SourceHeight
    });
    checkedFonts++;
}

JObject report = new JObject {
    ["readback_ok"] = true,
    ["fonts_checked"] = checkedFonts,
    ["required_codepoints"] = required.Count,
    ["font_codepoint_pairs_checked"] = requiredPairs,
    ["fonts"] = reportFonts
};
string reportDir = Path.Combine(projectDir, "build", "metadata");
Directory.CreateDirectory(reportDir);
File.WriteAllText(Path.Combine(reportDir, "font_readback_validation.json"), report.ToString());
ScriptMessage($"Read-back validation passed: {checkedFonts} fonts; {requiredPairs} font/codepoint pairs; atlas references verified.");
