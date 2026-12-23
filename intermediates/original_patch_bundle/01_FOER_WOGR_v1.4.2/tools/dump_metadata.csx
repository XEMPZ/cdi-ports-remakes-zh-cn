using System;
using System.IO;
using System.Linq;
using System.Text.Json;

EnsureDataLoaded();
string outputDir = Environment.GetEnvironmentVariable("GAME_OUTPUT") ?? throw new Exception("GAME_OUTPUT must be set");
Directory.CreateDirectory(outputDir);
var jsonOptions = new JsonSerializerOptions { WriteIndented = true };
var strings = Data.Strings.Select((s, i) => new { index = i, text = s.Content }).ToArray();
File.WriteAllText(Path.Combine(outputDir, "strings.json"), JsonSerializer.Serialize(strings, jsonOptions));
var fonts = Data.Fonts.Select((f, i) => new {
    index = i,
    name = f.Name?.Content,
    displayName = f.DisplayName,
    emSize = f.EmSize,
    bold = f.Bold,
    italic = f.Italic,
    charset = f.Charset,
    antiAliasing = f.AntiAliasing,
    scaleX = f.ScaleX,
    scaleY = f.ScaleY,
    glyphCount = f.Glyphs?.Count ?? 0,
    texturePageItem = f.Texture is null ? null : new {
        sourceX = f.Texture.SourceX,
        sourceY = f.Texture.SourceY,
        sourceWidth = f.Texture.SourceWidth,
        sourceHeight = f.Texture.SourceHeight,
        texturePage = f.Texture.TexturePage?.Name?.Content
    },
    glyphs = f.Glyphs?.Select(g => new { character = g.Character, sourceX = g.SourceX, sourceY = g.SourceY, sourceWidth = g.SourceWidth, sourceHeight = g.SourceHeight, shift = g.Shift, offset = g.Offset }).ToArray()
}).ToArray();
File.WriteAllText(Path.Combine(outputDir, "fonts.json"), JsonSerializer.Serialize(fonts, jsonOptions));
var textures = Data.EmbeddedTextures.Select((t, i) => new {
    index = i,
    name = t.Name?.Content,
    width = t.TextureData?.Image?.Width ?? 0,
    height = t.TextureData?.Image?.Height ?? 0
}).ToArray();
File.WriteAllText(Path.Combine(outputDir, "embedded_textures.json"), JsonSerializer.Serialize(textures, jsonOptions));
var summary = new {
    isYYC = Data.IsYYC(),
    strings = Data.Strings.Count,
    fonts = Data.Fonts.Count,
    embeddedTextures = Data.EmbeddedTextures.Count,
    sprites = Data.Sprites.Count,
    gameObjects = Data.GameObjects.Count,
    scripts = Data.Scripts.Count,
    rooms = Data.Rooms.Count
};
File.WriteAllText(Path.Combine(outputDir, "summary.json"), JsonSerializer.Serialize(summary, jsonOptions));
Console.WriteLine($"Exported {strings.Length} strings, {fonts.Length} fonts, {textures.Length} embedded textures to {outputDir}");
