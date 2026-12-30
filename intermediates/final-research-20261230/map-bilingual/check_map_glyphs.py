from pathlib import Path
import struct
p=Path(__file__).parent.parent
maps={'FOER':{10977864:'卢佩',10977896:'火石湖',10978272:'格鲁特科',10978448:'塞里贡洞穴',10978424:'托伊库灯塔',10978344:'矛鱼瀑布'},'WOGR':{11245256:'泰科吉塔',11250496:'加梅隆神庙',11250632:'妖精之池'}}
for g,m in maps.items():
 b=(p/'玩家自制'/f'{g} v1.4.2 (zh-CN)'/'data.win').read_bytes();o=b.index(b'FONT')+8;u=lambda p:struct.unpack_from('<I',b,p)[0];s=lambda p:b[p:b.index(0,p)].decode('utf8','replace')
 j=next(j for j in [u(o+4+4*i)for i in range(u(o))]if s(u(j))=='font_mashanzheng')
 glyph={chr(u(u(j+56+4*i))&65535) for i in range(u(j+52))}
 orig=(p/'玩家自制'/f'{g} v1.4.2 (Windows)'/(g+'.exe')).read_bytes();current=(p/'DOT_PC8_FOE_WOG_FINAL_AUDIT_20261230/FINAL_PC_REMAKES'/g/(g+'.exe')).read_bytes()
 for pos,new in m.items():
  z=orig.index(0,pos)-pos;old=current[pos:current.index(0,pos)].decode('utf8')
  print(g,pos,old,new,'missing',set(new)-glyph,'cap',z,'bytes',len(new.encode('utf8')))
