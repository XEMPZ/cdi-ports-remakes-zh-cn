using System;
using System.Linq;
using System.Text.RegularExpressions;

EnsureDataLoaded();
var re = new Regex("dialog|text|caption|subtitle|textbox|speech|message|\\bmsg\\b|\\btalk\\b|\\bbox\\b|panel|pause|menu|choice|button|option", RegexOptions.IgnoreCase);
var matches = Data.Sprites.Where(s => re.IsMatch(s.Name?.Content ?? "")).ToList();
Console.WriteLine($"sprites={Data.Sprites.Count}; matched={matches.Count}");
foreach (var s in matches) Console.WriteLine($"{s.Name?.Content}\t{s.Width}x{s.Height}\tframes={s.Textures.Count}\ttransparent={s.Transparent}\tsmooth={s.Smooth}");
