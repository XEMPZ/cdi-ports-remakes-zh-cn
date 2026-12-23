using System;
using System.Linq;
using UndertaleModLib.Models;

EnsureDataLoaded();
var matches = Data.Strings
    .Select((s, i) => new { String = s.Content ?? "", Index = i })
    .Where(x => x.String.Any(c => c >= '\u0400' && c <= '\u04FF'))
    .ToList();
Console.WriteLine($"STRG count={Data.Strings.Count}; cyrillic entries={matches.Count}");
foreach (var x in matches) Console.WriteLine($"[{x.Index}] {x.String}");
