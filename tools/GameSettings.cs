using System;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;

// Build with the .NET Framework 4 compiler. Never write a game slot.
internal sealed class GameIni {
    readonly string path;
    readonly byte[] original;
    readonly Encoding encoding;
    readonly string newline;
    string text;

    public GameIni(string filename) {
        path = filename;
        original = File.Exists(path) ? File.ReadAllBytes(path) : null;
        byte[] bytes = original ?? new byte[0];
        bool bom = bytes.Take(3).SequenceEqual(new byte[] {239,187,191});
        encoding = new UTF8Encoding(bom,true);
        int skip = bom ? 3 : 0;
        text = encoding.GetString(bytes, skip, bytes.Length-skip);
        newline = text.Contains("\r\n") || text.Length==0 ? "\r\n" : "\n";
    }
    Match Section(string name) {
        var sections = Regex.Matches(text, @"(?im)^\[" + Regex.Escape(name) + @"\][ \t]*\r?$(?:\n(?!\[)[^\n]*)*");
        if (sections.Count > 1) throw new InvalidDataException("发现重复配置区，请先检查 " + path);
        return sections.Count > 0 ? sections[0] : Match.Empty;
    }
    static Match Find(string section, string key) {
        var keys = Regex.Matches(section, @"(?im)^[ \t]*" + Regex.Escape(key) + @"[ \t]*=[ \t]*([^\r\n]*)");
        if (keys.Count>1) throw new InvalidDataException("发现重复配置项 " + key);
        return keys.Count>0 ? keys[0] : Match.Empty;
    }
    public int Get(string section, string key, int fallback) {
        var match = Find(Section(section).Value, key);
        if (!match.Success) return fallback;
        double value;
        if (!double.TryParse(match.Groups[1].Value.Trim().Trim('"'), NumberStyles.Float, CultureInfo.InvariantCulture, out value))
            throw new InvalidDataException("配置项无法识别 " + key);
        return (int)value;
    }
    public void Set(string section, string key, int value) {
        if (Get(section, key, -100)==value) return;
        var block = Section(section);
        string entry = key+"=\""+value+"\"";
        if (!block.Success) {
            if (text.Length>0 && !text.EndsWith("\n")) text += newline;
            text += "["+section+"]"+newline+entry+newline;
            return;
        }
        var m = Find(block.Value, key);
        if (m.Success)
            text = text.Remove(block.Index+m.Index,m.Length).Insert(block.Index+m.Index,entry);
        else {
            int head = text.IndexOf('\n',block.Index);
            if (head<0) text+=newline+entry+newline;
            else text=text.Insert(head+1,entry+newline);
        }
    }
    public void Debug(bool enable) {
        // Only restore flags we supplied. Keep previously earned character access.
        foreach(string k in new[]{"unlocked","cheats_u"}) {
            if(enable && Get("extras",k,0)==0) {
                Set("cdi_zh",k,1);
                Set("extras",k,1);
            } else if(!enable && Get("cdi_zh",k,0)==1) {
                Set("extras",k,0);
                Set("cdi_zh",k,0);
            }
        }
    }
    public void Save() {
        byte[] data=encoding.GetPreamble().Concat(encoding.GetBytes(text)).ToArray();
        if (original != null && data.SequenceEqual(original)) return;
        Directory.CreateDirectory(Path.GetDirectoryName(path));
        string tmp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
        try {
            File.WriteAllBytes(tmp,data);
            if (original==null) File.Move(tmp,path);
            else {
                if (!File.ReadAllBytes(path).SequenceEqual(original))
                    throw new IOException("存档已变更，请关闭游戏后重新打开设置。");
                string backup=Path.Combine(Path.GetDirectoryName(path),"CDI-Backup");
                Directory.CreateDirectory(backup);
                File.Replace(tmp,path,Path.Combine(backup,DateTime.Now.ToString("yyyyMMdd-HHmmss-fff")+"-"+Path.GetFileName(path)));
            }
        } finally { if(File.Exists(tmp)) File.Delete(tmp); }
    }
}

internal sealed class Settings : Form {
    readonly string game, folder, exe;
    readonly GameIni saves, lang;
    readonly ComboBox size = new ComboBox();
    readonly CheckBox debug, auto, skip, chinese;
    const string Opt="options";
    static readonly Color Ink=Color.FromArgb(34,50,66), Accent=Color.FromArgb(17,99,87);

    Label TextLine(string text,int y,int points,Color color,bool strong) {
        var l=new Label { Text=text, Left=23, Top=y, Width=444, Height=32, ForeColor=color,
            Font=new Font(Font.FontFamily, points, strong?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel) };
        Controls.Add(l);
        return l;
    }
    CheckBox Choice(string text, int y, bool on) {
        var c=new CheckBox { Text=text, Checked=on, Left=24, Top=y, AutoSize=true };
        Controls.Add(c);
        return c;
    }
    Button ActionButton(string text, int x, int width, Color bg, EventHandler action) {
        var b=new Button { Text=text,Left=x,Top=375,Width=width,Height=38,BackColor=bg, ForeColor=bg==Accent?Color.White:Ink,FlatStyle=FlatStyle.Flat};
        b.FlatAppearance.BorderSize=0;
        b.Click+=action;
        Controls.Add(b);
        return b;
    }
    const int MaxScale=6;
    readonly int fit;
    [DllImport("gdi32.dll")] static extern int GetDeviceCaps(IntPtr device,int index);

    // WinForms uses logical pixels, while the runner uses physical pixels.
    static Size AvailableClient() {
        var screen=Screen.PrimaryScreen;
        var area=screen.WorkingArea;
        var border=SystemInformation.FrameBorderSize;
        int width=area.Width-2*border.Width-8;
        int height=area.Height-SystemInformation.CaptionHeight-2*border.Height-8;
        using(var g=Graphics.FromHwnd(IntPtr.Zero)) {
            var dc=g.GetHdc();
            try {
                int x=GetDeviceCaps(dc,118), y=GetDeviceCaps(dc,117);
                if(x>0 && y>0) {
                    width=width*x/screen.Bounds.Width;
                    height=height*y/screen.Bounds.Height;
                }
            } finally { g.ReleaseHdc(dc); }
        }
        return new Size(width,height);
    }
    internal static int FitScale(Size available,int baseWidth) {
        return Math.Max(1,Math.Min(MaxScale, Math.Min(available.Width/baseWidth,available.Height/240)));
    }
    internal static int PreferredScale(int saved,int limit) {
        return Math.Max(1,Math.Min(limit,saved));
    }

    public Settings(string name, string dir) {
        game=name;
        exe=Path.Combine(dir,game+".exe");
        folder=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),game);
        saves=new GameIni(Path.Combine(folder,"savedata.ini"));
        lang=new GameIni(Path.Combine(folder,"language.ini"));
        AutoScaleMode=AutoScaleMode.None;
        Font=new Font("Microsoft YaHei UI",15,FontStyle.Regular,GraphicsUnit.Pixel);
        AutoScroll=true;
        var work=Screen.PrimaryScreen.WorkingArea;
        ClientSize=new Size(Math.Min(490,work.Width-24),Math.Min(436,work.Height-48));
        BackColor=Color.White;
        ForeColor=Ink;
        MaximizeBox=false;
        FormBorderStyle=FormBorderStyle.FixedDialog;
        StartPosition=FormStartPosition.CenterScreen;
        Text="中文设置 · "+name+" 1.4.2";
        TextLine((name=="FOER"?"邪恶之颜":"加梅隆之杖")+"  ·  重制版",18,21,Ink,true);
        TextLine("显示模式",71,15,Ink,true).Width=95;
        size.SetBounds(124,65,338,32);
        size.DropDownStyle=ComboBoxStyle.DropDownList;
        int baseWidth=saves.Get(Opt,"wide",0)==1 ? 430 : (saves.Get(Opt,"aspect",0)==0 ? 384 : 320);
        fit=FitScale(AvailableClient(),baseWidth);
        for (int i=1;i<=MaxScale;i++)
            size.Items.Add(String.Format("窗口  {0} 倍      {1} × {2}{3}",i,i*baseWidth,i*240,i>fit?"   可能超出屏幕":""));
        size.Items.Add("全屏");
        int scale=PreferredScale(saves.Get(Opt,"window_scale",2),fit);
        size.SelectedIndex=saves.Get(Opt,"fullscreen",0)==1?MaxScale:scale-1;
        Controls.Add(size);
        TextLine("启动画面结束后窗口会自动居中。建议不超过 "+fit+" 倍。",104,14,Color.DimGray,false);
        chinese=Choice("使用简体中文并开启字幕",144,true);
        skip=Choice("跳过开场",181,saves.Get(Opt,"intro_skip",0)==1);
        auto=Choice("回到游戏菜单时自动保存到最近使用的存档槽",218,saves.Get(Opt,"autosave",1)==1);
        debug=Choice("调试开关　解锁「奖励」中的角色和作弊选项",266,
            saves.Get("extras","unlocked",0)==1 && saves.Get("extras","cheats_u",0)==1);
        if (debug.Checked && saves.Get("cdi_zh","cheats_u",0)==0 && saves.Get("cdi_zh","unlocked",0)==0) {
            debug.Enabled=false;
            debug.Text="奖励已解锁，保留已有进度";
        }
        TextLine("进游戏后在「奖励」里用 Z 切换上帝模式和无限物品。",298,14,Accent,false);
        TextLine("改动前会把原文件备份到存档目录中的 CDI-Backup。",329,14,Color.DimGray,false);
        var gray=Color.FromArgb(232,240,242);
        ActionButton("打开存档目录",24,147,gray,delegate {
            try { Directory.CreateDirectory(folder); Process.Start("explorer.exe","\""+folder+"\""); }
            catch(Exception e) { MessageBox.Show(e.Message,Text); }
        });
        ActionButton("保存设置",205,110,gray,delegate { Apply(false); });
        ActionButton("保存并启动",327,135,Accent,delegate { Apply(true); });
    }
    void Apply(bool launch) {
        try {
            if(Process.GetProcessesByName(game).Length>0) throw new IOException("请先退出游戏，再保存设置。");
            if (size.SelectedIndex<MaxScale && size.SelectedIndex>=fit &&
                MessageBox.Show("所选窗口可能超出屏幕。仍要使用这个倍率吗？",Text,MessageBoxButtons.YesNo,
                    MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
            if (size.SelectedIndex<MaxScale) saves.Set(Opt,"window_scale",size.SelectedIndex+1);
            saves.Set(Opt,"fullscreen",size.SelectedIndex==MaxScale?1:0);
            saves.Set(Opt,"intro_skip",skip.Checked?1:0);
            saves.Set(Opt,"autosave",auto.Checked?1:0);
            if(debug.Enabled) saves.Debug(debug.Checked);
            if(chinese.Checked) {
                saves.Set(Opt,"subtitles",1);
                lang.Set("settings","language",6);
            }
            saves.Save();
            if(chinese.Checked) lang.Save();
            if (launch) Process.Start(new ProcessStartInfo(exe) { WorkingDirectory=Path.GetDirectoryName(exe) });
            else MessageBox.Show("设置已保存，下次启动生效。",Text);
            Close();
        } catch(Exception e) { MessageBox.Show(e.Message, Text,MessageBoxButtons.OK,MessageBoxIcon.Warning); }
    }
    [STAThread] public static void Main() {
        try {
            string dir=AppDomain.CurrentDomain.BaseDirectory;
            var games=new[]{"FOER","WOGR"}.Where(g=>File.Exists(Path.Combine(dir,g+".exe"))).ToArray();
            if(games.Length!=1) throw new IOException("请将本工具放在 FOER.exe 或 WOGR.exe 的独立游戏目录中。");
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new Settings(games[0],dir));
        } catch(Exception e) { MessageBox.Show(e.Message,"中文设置",MessageBoxButtons.OK,MessageBoxIcon.Error); }
    }
}
