from pathlib import Path
import sys, types, threading, tempfile, copy, logging
from unittest.mock import patch
import argparse
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import u1_rfid_bambu_integracao as p

parser = argparse.ArgumentParser(description="Offline regression test using the user's own original U1 modules.")
parser.add_argument('--fixtures-dir', type=Path, required=True, help="Directory containing the five original, unmodified U1 Python modules.")
args = parser.parse_args()
sources = {name: (args.fixtures_dir / name).read_bytes() for name in p.KNOWN}
for name, data in sources.items():
    if p.digest(data) != p.KNOWN[name]:
        raise SystemExit(f"Fixture hash mismatch: {name}")

for n in ('spidev','gpiod'):
    sys.modules[n]=types.ModuleType(n)
pkg=types.ModuleType('mock_extras');pkg.__path__=[]; sys.modules['mock_extras']=pkg
for n in ('filament_feed',):
    m=types.ModuleType('mock_extras.'+n); sys.modules[m.__name__]=m
def module(name,data):
    m=types.ModuleType('mock_extras.'+name);sys.modules[m.__name__]=m
    exec(compile(data,name+'.py','exec'),m.__dict__)
    return m
proto=module('filament_protocol',sources['filament_protocol.py'])
reader=module('fm175xx_reader',p.patch_reader(sources['fm175xx_reader.py']))
det=module('filament_detect',p.patch_detector(sources['filament_detect.py']))
ptc=module('print_task_config',p.patch_ptc(sources['print_task_config.py']))
param=module('filament_parameters',sources['filament_parameters.py'])
R=reader.FM175XXReader
r=R.__new__(R); pref='_FM175XXReader__'
uid=b'\x12\x34\x56\x78'
picc=reader.Fm175xxPiccMetaData()
setattr(r,pref+'stop_event',threading.Event()); setattr(r,pref+'picc_a',picc)
blocks={1:b'A18-K0\x00\x00GFA18\x00\x00\x00',2:b'PLA'.ljust(16,b'\x00'),4:b'PLA Lite'.ljust(16,b'\x00'),5:bytes.fromhex('8C8B8CFFE80300000000E03F00000000')}
assert all(len(x)==16 for x in blocks.values())
calls=[]
def activate():
    picc.UID[:4]=list(uid);picc.SAK[0]=8;return 0
def auth(mode,sec,key,u):
    calls.append(('auth',sec));return 0
def read(block):
    calls.append(('read',block));return types.SimpleNamespace(err_code=0,out_param=blocks[block])
for name,fn in {'set_carrier_wave':lambda x:None,'reader_a_init':lambda:None,'reader_a_activate':activate,'reader_a_mifare_auth':auth,'reader_a_m1_block_read':read}.items():setattr(r,pref+name,fn)
meta=getattr(r,pref+'voxel_bambu_probe')(2,uid)
assert meta['id']=='GFA18' and meta['rgba']=='8C8B8CFF' and meta['nominal_g']==1000
assert [c for c in calls if c[0]=='read']==[('read',1),('read',2),('read',4),('read',5)]
ace=types.SimpleNamespace(head_is_feeder=lambda c:c in (1,2,3),head_is_manual=lambda c:False)
stats=types.SimpleNamespace(state='standby')
saves=[]
printer=types.SimpleNamespace(lookup_object=lambda key,default=None:{'ace':ace,'print_stats':stats}.get(key,default),
    update_snapmaker_config_file=lambda *a:(saves.append(copy.deepcopy(a[1])) or True))
D=det.FilamentDetector; d=D.__new__(D)
d.printer=printer;d._channel_nums=4;d._state=[0]*4;d._self_test_success_cnt=0
d._filament_info=[dict(proto.FILAMENT_INFO_STRUCT) for _ in range(4)]
d._notify_data_update_cb=[];d.reactor=types.SimpleNamespace(register_async_callback=lambda cb:cb(0))
C=ptc.PrintTaskConfig;c=C.__new__(C)
c.printer=printer;c.config_path='mock';c.print_task_config=copy.deepcopy(ptc.DEFAULT_PRINT_TASK_CONFIG)
c.filament_param_obj=types.SimpleNamespace(get_is_soft=lambda *a:False)
gcodes=[];c.gcode=types.SimpleNamespace(run_script=lambda s:gcodes.append(s))
d.register_cb_2_update_filament_info(c._rfid_filament_info_update_cb)
cfg=c.print_task_config
cfg['filament_vendor'][0]='ACE-unchanged';cfg['filament_type'][0]='PLA'
cfg['filament_vendor'][2]='Generic';cfg['filament_type'][2]='PLA'
cfg['filament_sub_type'][2]='Basic'
def send(head,payload=meta):
    d._fm175xx_card_info_deal_callback(head,reader.FM175XX_CARD_INFO_READ,reader.FM175XX_OK,reader.FM175XX_VOXEL_BAMBU_CARD_TYPE,payload)
send(2)
assert c.print_task_config['filament_vendor']==['ACE-unchanged','NONE','BambuLab','NONE']
assert c.print_task_config['filament_sub_type'][2]=='Lite'
assert c.print_task_config['filament_color_rgba'][2]=='8C8B8CFF'
assert c.print_task_config['filament_official'][2] is False
assert d._filament_info[2]['BAMBU_NOMINAL_G']==1000
assert len(saves)==1 and gcodes==['FLOW_RESET_K EXTRUDER=2\r\n']
send(2);assert len(saves)==1 and len(gcodes)==1
send(0);assert c.print_task_config['filament_vendor'][0]=='ACE-unchanged'
assert len(saves)==1
send(1,{**meta,'detail':'Unknown PLA'});assert c.print_task_config['filament_vendor'][1]=='NONE'
assert len(saves)==1
stats.state='printing';send(1);assert c.print_task_config['filament_vendor'][1]=='NONE'
stats.state='paused';send(3);assert c.print_task_config['filament_vendor'][3]=='NONE'
stats.state='standby';send(1);send(3)
assert c.print_task_config['filament_vendor']==['ACE-unchanged','BambuLab','BambuLab','BambuLab']
assert len(saves)==3
# Ensure stock signed parser callback still follows original behavior.
official=dict(proto.FILAMENT_INFO_STRUCT);official.update(VENDOR='Snapmaker',MAIN_TYPE='PLA',SUB_TYPE='Basic',OFFICIAL=True,SKU=123)
with patch.object(proto,'m1_proto_data_parse',return_value=(proto.FILAMENT_PROTO_OK,official)):
    d._fm175xx_card_info_deal_callback(2,reader.FM175XX_CARD_INFO_READ,reader.FM175XX_OK,reader.FM175XX_MIFARE_CARD_TYPE_M1,[])
assert c.print_task_config['filament_vendor'][2]=='Snapmaker' and c.print_task_config['filament_official'][2]
# Stock generic material parameter lookup, independent of BambuLab vendor.
F=param.FilamentParameters if hasattr(param,'FilamentParameters') else next(k for k in vars(param).values() if isinstance(k,type) and hasattr(k,'_search_filament_param_value'))
fp=F.__new__(F)
for key in ('load_temp','unload_temp','is_soft','print_temp','flow_k','vol_speed'):
    a=fp._search_filament_param_value(param.FILAMENT_PARA_CFG_STANDARD_04_DEFAULT,'BambuLab','PLA','Lite',key)
    b=fp._search_filament_param_value(param.FILAMENT_PARA_CFG_STANDARD_04_DEFAULT,'generic','PLA','generic',key)
    assert a==b and a is not None,(key,a,b)
# Install from the exact tested probe; restore original byte-for-byte.
with tempfile.TemporaryDirectory() as td:
    base=Path(td);p.EXTRAS=base/'extras';p.EXTRAS.mkdir()
    p.BACKUPS=base/'backup';p.BACKUP=p.BACKUPS/'fm175xx_reader.py';p.INTEGRATION_BACKUPS=p.BACKUPS/'integration_original'
    p.BACKUPS.mkdir();p.BACKUP.write_bytes(sources['fm175xx_reader.py'])
    for n,b in sources.items():(p.EXTRAS/n).write_bytes(b)
    (p.EXTRAS/'fm175xx_reader.py').write_bytes(p.patched_probe(sources['fm175xx_reader.py']))
    with patch.object(p.os,'geteuid',return_value=0):
        p.run('check');p.run('install');p.run('check');p.run('install');p.run('rollback');p.run('check')
        for n,b in sources.items():assert (p.EXTRAS/n).read_bytes()==b
        (p.EXTRAS/'print_task_config.py').write_bytes(b'unexpected')
        try:p.run('install')
        except RuntimeError:pass
        else:raise AssertionError('Unknown version accepted')
        assert (p.EXTRAS/'fm175xx_reader.py').read_bytes()==sources['fm175xx_reader.py']
print('PASS: decoded real observed fields (simulated tag), T2/T3/T4 native only, duplicate, unknown, printing/paused, signed Snapmaker path, generic profiles, installer/rollback and version rejection.')
