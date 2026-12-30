# PC八作终审：ZA社区重编译（双EXE）及GameMaker玩家重制 ZAR（独立核验）
2026-12-30，独立只读验收。没有改 PC655、原始ROM、正式发布RAR、源码目录、用户存档；仅当前审计目录写入独立测试副本、报告/测试截图。无需额外模型API。所有原音源为用户本机文件；不转写歌唱、不下载外部游戏素材、不生成/添加音频。

## 1. 八作/构建范围
PC正式包为4个社区重编译包+3个GameMaker玩家重制包（包括ZAR v0.1.4）；GB/GBC同为第八作的两ROM构建。ZA社区重编译含两个正式exe，二者共享同一字幕文件。PC655 overlay待集成进社区源码及最终RAR，当前原文件仍为旧SHA，不能误称已发布。
- 原版BIN e085c631705160e36cff9ed0a0913c951c393341666879c587bd1d2cb0c8d238（本次两exe实际使用，与原盘基线相等）。
- zelda.exe baf685bd6a9ef9038e7e5e668f903e062aed2277ca66e7f76aa8dfdf80c6447d
- zelda_hd.exe e04598bee113c71cae7cd05d56b41aa9d903056b8349a0cc4a7f5c0c54c7cecf
- 旧字幕 0432a7d6168ec883ea3f63bff3dbd32ecd6bf62081322b7a011b41718781a583。
- PC655新overlay 6cd1a947028086847555587f461073d2cf5b43b6a3a61a3f33a78c9da2b9c407。两exe实际隔离加载该文件；正式源码/压缩包仍应由总控原子替换并重验。
- ZAR发布包既定SHA2c502691bd4de140d00ca0b5f58dd2a44ff4e06dd3b19addf3e845e89a4d98a3；现存相同资源与官方Astra审计吻合，不需改。

## 2. 社区重编译结构与完整性
独立 independent_static.py/.json：430个原物理入口中420有字幕；edge35 885个事件逐条对应PC655 883独立语音字幕（46/47物理共享尾段2个事件，采用47规范时序，起始/终止差在20/40个75Hz tick以内）。时钟按原声道首sector重算，非近似按行号。对全部987行（含104影片）检查半开区间起点/中点/末点和有序不重叠。1296实用字符映射于1444字形、非空真实atlas alpha。复制实际渲染换行算法检查384x280、640x480、768x560、854x480、960x720、1280x720、1440x1080、1920x1080八个尺寸，零截断/物理像素边界错误/顶端越界；少数窄屏行侵入原预留边距但可见字符完整。
movie_audit.py/.json：104个影片字幕与既有正式PC资源逐行相同，原CDFM的10个clip声道1且对应确实存在的原盘LSN，影片时轴在真实物理时长内；教程55、序章14、其余神殿/结尾35。原盘ZA953/954也已在PC voice16。注意未逐帧自然通关验证每部影片，官方原盘逐帧审计与PC source dispatch probe不能互相替代。
语义边界沿用edge35，未解决的外语和音乐/拟声例外保留。先前独立ZA语义审计见同CDI研究目录 DOT_ZA_SEMANTIC_20261230。PC字幕未覆盖疑似音频bank10短尾（确认不得乱译），原因有证据记录。

## 3. 实际社区EXE回归
classic_open/hd_open 两个实际正式exe，独立干净目录无头运行10500 fields、返回0、真实原盘，各自stdout.log复验14/14完整序章字幕依次输出；相同开场时间/语言切换；截图为原始游戏帧。无头模式明确关闭D3D字幕绘图，不能拿该截图冒充字幕显示。classic_game2实按方向和确认，创建A存档名后进入游戏地图，14500 fields退出0；未在该路线触发明确NPC对白，不把这个测试算自然NPC覆盖。
原源码GPU harness 独立无可见窗口、不打开音频、不抢用户焦点：gpu_harness.c 直接链接实际 render_d3d11.c 编译 classic/HD两个版本，真实Quadro P4000 D3D11载入正式512x1024 1444字Atlas；classic_gpu_00/01/02/clear.bmp、hd_gpu... 实际绘制三种字幕（普通、修正269、长句换行）以及清字。视觉确认无缺字、边界正常。此为真实GPU渲染源函数的测试图，不是实游戏UI截图。实际PC二进制源码函数、实际运行和独立GPU证据应分别陈述。
此前Astra runtime_probe已对885事件原声group lookup全覆盖，独立审计未重复写PC655。这仍不等价于每一句玩家自然触发/硬件听校。

## 4. ZAR玩家复刻 v0.1.4
Astra确认发布RAR和现存包资源逐项相同。独立解析实际data.win 与AudioGroup_Dialogue.dat：100条语音资源/100实际内嵌名称；99条有对应localization、312条CN对白文本；唯一Dialog_None slot55实解码0.997125秒，所有采样精确0，非漏译。99中3条歌唱资源（既有11字幕文本，仅统计不转写），96条非歌唱全部有CN。四个剧情影片104条CN文本及另1 Logo；Logo本机57声学窗46音乐、8静音、3效果，speech peak .0312且0个speech顶类，可排除漏翻。共103个实际GameMaker VM字幕脚本正好对应99语音/4影片，唯一KrebbTheWeary_Dagger vs KrebbTheWeary是明确alias，不是漏翻。现有ZAR实际为Demo v0.1.4，所含四个剧情影片/地区以其当前资源为准；不是原版全流程430入口，不能用原版未实现内容作漏翻。其正式版本具经典/重制设置，恢复删减与音频拼接属于本身内容而非汉化漏翻。
zar_voice_duration.csv 独立逐OGG/WAV payload SHA与实际时长校验，唯一低词密度长对白是Enid TooClever（7.573s恰与原入口22相同），原含停顿，未证明遗漏；没有把歌曲用于识别。
zar_sfx_events.json 98个SoundFX全量本地声学事件分类，8个短效果被误/可能标为speech，最长1.06s Llort同时为Grunt/Silence，其它均菜单按音、怪物、武器效果。无确定完整句，不能套ASR为声效制造新字幕。36 music资源只保留分类/资源映射，不转写。
zar_acoustic_matches.csv + zar_acoustic_partial.csv：对96条非歌唱实际资源做原盘波形相关性（只分析本机原音，不输出/转写音频），72条整段>0.85，1条整段>0.65。余23中21条有独立1.5秒>0.85（多数0.99）原盘同源片段，最后2条原盘30/46局部0.698/0.735。因此93/96强同源证据、3/96中等证据。恢复删减及拼接现象（Waldensop 127/128、TwinFather106/107、GhostFarmer Remastered29等）已定位，未发现可证实完全新增的PC独立录音。局部匹配不代表整段逐词对齐，不能说96/96都已经原文逐词校听。
zar_font_audit.json / zar_font_texture_audit.json：解析原data.win FONT、TPAG、TXTR六个实际Font_Subtitles_1x…6x。全部921个非空白实用字符在每种字体都有记录、源矩形合法、内嵌PNG纹理alpha非零（5526/5526），没有缺字或空纹理。在实际GameMaker可执行程序中未自然走遍所有字幕，故不宣称103个脚本均实际触发。GameMaker窗口无官方无头入口，本次未在用户前台启动，源码资源静态+实际媒体/纹理证据比伪造截图更可靠。
本轮没有发现需要ZAR新语义修补、没有另做虚假更新。建议按Astra已完成FOER/WOGR实际补丁和ZA唯一subtitles.txt overlay，由总控发布整合；ZAR保持现有包即可。

## 2026-12-30 07:30 最新edge38更正（以此为正式发布结论，上述edge35系历史中间验证）
官方PC655/pc38/overlay/zelda-adventures-static-recomp/subtitles.txt：SHA256 09adbc1a872e87bdee07351d622ecb4d3c34b2425724aa024f61ca402417264a，正式应采用此文件。原源0432A7…；pc38/za_apply.xdelta SHA4f55e6ac5f2b4d402577fb35417545b78e9fb8d64a1c8388d9dbff9f6f0c9137。不要发布前一edge35的6cd1…
独立 edge38_delta_verify.py/json 精确检查：与edge35仅表头注释和5实际文本差异，物理原入口21、90、201、203、225；885事件原idx/offset/first_tick/end_tick/count/break_after全部保持不变，全部对应新的PC物理行，场内独立883、原影片104不变。edge38独立静态 independent_static_edge38.py/json 对每个原事件重新匹配时间、文本及字库，1294实用字（比edge35减少2个），无缺字、非空、八种分辨率同样零实体像素越界和截断。源GPU渲染器/字库/双EXE文件SHA均未变化，之前独立GPU证据依旧有效。正在最新09ad…双正式EXE实际无头完整序章验证。

附加实际教程验证：classic_tutorial 使用原本机正式classic exe、独立edge35数据，真实方向键移动到玩法说明按钮并确认；原盘ch9教程全程25000 fields退出0，全部55/55句按顺序逐字完全匹配，见tutorial_runtime_verified.json和stdout.log。edge38电影104行逐字不变，故教程证据对edge38仍成立。headless不绘制字幕，GPU实际绘字另有独立证据，不混称。

最新edge38双正式EXE已独立运行完毕，各10500 fields、原BIN SHA一致、实际载入09adbc1a…新字幕、14/14完整片头字幕严格相同顺序，见edge38_runtime_verified.json以及edge38_classic_open/edge38_hd_open实际stdout.log/meta.json，前述edge35历史烟测不再是最新验收依据。无需重新编译EXE，只换subtitles.txt。
