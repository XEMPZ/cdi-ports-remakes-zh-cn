using System;
using System.Linq;
using System.Reflection;

EnsureDataLoaded();
var dt = Data.GetType();
foreach (var p in dt.GetProperties(BindingFlags.Public | BindingFlags.Instance).Where(p => p.Name.IndexOf("general", StringComparison.OrdinalIgnoreCase) >= 0 || p.Name.IndexOf("option", StringComparison.OrdinalIgnoreCase) >= 0 || p.Name.IndexOf("room", StringComparison.OrdinalIgnoreCase) >= 0)) {
    object value = null;
    try { value = p.GetValue(Data); } catch { }
    Console.WriteLine($"DATA {p.Name}: {p.PropertyType.FullName} value={value}");
    if (value != null && !(value is System.Collections.IEnumerable)) {
        foreach (var q in value.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance)) {
            try { Console.WriteLine($"  {q.Name}={q.GetValue(value)}"); } catch { }
        }
    }
}
Console.WriteLine($"ROOMS={Data.Rooms.Count}");
foreach (var room in Data.Rooms.Take(20)) {
    Console.WriteLine($"ROOM {room.Name?.Content}");
    foreach (var p in room.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance).Where(p => p.PropertyType.IsPrimitive || p.PropertyType == typeof(string))) {
        try { Console.WriteLine($"  {p.Name}={p.GetValue(room)}"); } catch { }
    }
}
