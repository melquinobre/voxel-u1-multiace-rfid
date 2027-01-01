#!/usr/bin/env python3
"""Experimental native RFID integration for this exact U1 + MultiACE setup.

Read-only on the tag. Reader fallback on T2/T3/T4 only; metadata is published
only to current stock feeders in Head mode, not during printing/paused.
Never writes ACE config, calibration, firmware image, or RFID tags.
Install and reboot ONLY with the printer idle. Rollback restores stock code.
Public Bambu tag format: Bambu-Research-Group/RFID-Tag-Guide on GitHub.
"""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import tempfile

EXTRAS = Path('/home/lava/klipper/klippy/extras')
BACKUP = Path('/oem/voxel_rfid_backup/fm175xx_reader.py')
KNOWN = {
    'fm175xx_reader.py': 'fae7b5fd507ac0080ca7bc409c574973acf4d833ec7ba70954c437722b88b061',
    'filament_detect.py': '2d1050a8923f76872ebd976b0ae510a03a7a8630cf48be3661cd3cc2934573bf',
    'filament_protocol.py': '32c1fe71a6dac6e9fb4e4c6a55e5fd4d6dc5bb2821a3d797c4e6513fd94b0549',
}

PROBE = r'''
    # Voxel experimental diagnostic: read only, original T3 reader thread.
    @staticmethod
    def _voxel_bambu_keys(uid):
        # Public Bambu MIFARE Classic format, HKDF-SHA256 per sector.
        salt = bytes.fromhex("9a759cf2c4f7caff222cb9769b41bc96")
        prk = hmac.new(salt, bytes(uid), hashlib.sha256).digest()
        t = b""
        output = b""
        for i in range(1, 4):
            t = hmac.new(prk, t + b"RFID-A\0" + bytes([i]), hashlib.sha256).digest()
            output += t
        return [list(output[i:i+6]) for i in range(0, 96, 6)]

    @staticmethod
    def _voxel_bambu_metadata(blocks):
        def field(b):
            value = bytes(b).rstrip(b"\x00 ").decode("ascii").strip()
            if not value or not all(32 <= ord(c) < 127 for c in value):
                raise ValueError("invalid text field")
            return value
        idx = field(blocks[1][8:16])
        variant = field(blocks[1][:8])
        material = field(blocks[2])
        detail = field(blocks[4])
        if not idx.startswith("GF") or not variant.startswith(idx[2:]):
            raise ValueError("unexpected Bambu material ID")
        rgba = bytes(blocks[5][:4]).hex().upper()
        grams = int.from_bytes(bytes(blocks[5][4:6]), "little")
        return idx, material, detail, rgba, grams

    def __voxel_bambu_probe(self, ch, uid):
        # RF reset is necessary after authentication with the stock key fails.
        # Do not touch the separate ACE driver or publish spool data yet.
        try:
            if self.__stop_event.is_set() or len(uid) != 4:
                return
            self.__set_carrier_wave(FM175XX_CW_DISABLE)
            if self.__stop_event.wait(0.10):
                return
            self.__picc_a.reset()
            self.__reader_a_init()
            self.__set_carrier_wave(FM175XX_CW_ENABLE)
            if self.__stop_event.wait(0.04):
                return
            ret = self.__reader_a_activate()
            if ret != FM175XX_OK:
                logging.info("BAMBU_RFID_PROBE T%d reactivate failed: %d", ch+1, ret)
                return
            if (self.__picc_a.CASCADE_LEVEL != 0
                    or self.__picc_a.SAK[0] != FM175XX_MIFARE_CARD_TYPE_M1
                    or bytes(self.__picc_a.UID[:4]) != bytes(uid)):
                logging.info("BAMBU_RFID_PROBE T%d tag changed/unsupported", ch+1)
                return
            keys = self._voxel_bambu_keys(uid)
            blocks = {}
            for sector, block_ids in ((0, (1, 2)), (1, (4, 5))):
                if self.__stop_event.is_set():
                    return
                ret = self.__reader_a_mifare_auth(
                    FM175XX_M1_CARD_AUTH_MODE_A, sector, keys[sector], list(uid))
                if ret != FM175XX_OK:
                    logging.info("BAMBU_RFID_PROBE T%d auth sector %d failed: %d", ch+1, sector, ret)
                    return
                for block in block_ids:
                    if self.__stop_event.is_set():
                        return
                    result = self.__reader_a_m1_block_read(block)
                    if result.err_code != FM175XX_OK:
                        logging.info("BAMBU_RFID_PROBE T%d read block %d failed: %d", ch+1, block, result.err_code)
                        return
                    if len(result.out_param) != 16:
                        logging.info("BAMBU_RFID_PROBE T%d invalid block length", ch+1)
                        return
                    blocks[block] = bytes(result.out_param)
            idx, material, detail, rgba, grams = self._voxel_bambu_metadata(blocks)
            logging.info("BAMBU_RFID_PROBE T%d OK: id=%s material=%s detail=%s RGBA=%s nominal_g=%d",
                         ch+1, idx, material, detail, rgba, grams)
        except Exception:
            logging.exception("BAMBU_RFID_PROBE T%d exception", ch+1)

'''

def digest(data):
    return hashlib.sha256(data).hexdigest()

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError("Unexpected reader layout; not modifying.")
    return text.replace(old, new, 1)

def patched_probe(original):
    if digest(original) != KNOWN['fm175xx_reader.py']:
        raise RuntimeError("Unexpected original hash; not modifying.")
    text = original.decode('utf-8')
    text = replace_once(text, '    def __bg_thread(self):', PROBE + '    def __bg_thread(self):')
    text = replace_once(text, '                no_card = False\n', '                no_card = False\n                voxel_probe_attempted = False\n')
    old = '''                            if (FM175XX_OK != ret.err_code):
                                card_op_result = FM175XX_CARD_READ_ERR
                            else:
'''
    new = '''                            if (FM175XX_OK != ret.err_code):
                                card_op_result = FM175XX_CARD_READ_ERR
                                if (ch == FM175XX_CHANNEL_3
                                        and ret.err_code == FM175XX_CARD_AUTH_ERR
                                        and self.__picc_a.CASCADE_LEVEL == 0
                                        and not voxel_probe_attempted
                                        and self.__self_test_stage != FM175XX_SELF_TEST_STAGE_DOING):
                                    voxel_probe_attempted = True
                                    self.__voxel_bambu_probe(ch, bytes(self.__picc_a.UID[:4]))
                            else:
'''
    text = replace_once(text, old, new)
    compile(text, 'fm175xx_reader.py', 'exec')
    return text.encode('utf-8')

# Additional verified modules supplied by the owner, not upstream guesses.
KNOWN.update({
    'print_task_config.py': 'ffbe3060201de0dedff439a3079aac1c623ccc923690a0affc6405ee94423f1a',
    'filament_parameters.py': 'c68b5732608ab5bab509db96ef28d9d47bd74d8680afcf07acd5b05d4e19aa26',
})
PROBE_HASH = '807c93ded748cb4cf4701796230cb89da1cfba4223838e7defca7cbc606f410d'
TARGETS = ('fm175xx_reader.py', 'filament_detect.py', 'print_task_config.py')
BACKUPS = BACKUP.parent
INTEGRATION_BACKUPS = BACKUPS / 'integration_original'

def patch_reader(original):
    probe = patched_probe(original)
    if digest(probe) != PROBE_HASH:
        raise RuntimeError('Previously tested probe hash mismatch.')
    text = probe.decode('utf-8')
    text = replace_once(text, 'FM175XX_MIFARE_CARD_TYPE_M1             = 0x08  # M1\n',
                        'FM175XX_MIFARE_CARD_TYPE_M1             = 0x08  # M1\n'
                        'FM175XX_VOXEL_BAMBU_CARD_TYPE           = 0x100  # internal decoded-data marker\n')
    text = replace_once(text, '# Voxel experimental diagnostic: read only, original T3 reader thread.',
                        '# Voxel experimental integration: read only, T2/T3/T4 reader thread.')
    text = replace_once(text, '# Do not touch the separate ACE driver or publish spool data yet.',
                        '# Do not touch the separate ACE driver; publish decoded metadata only.')
    old = '''                         ch+1, idx, material, detail, rgba, grams)
        except Exception:
'''
    new = '''                         ch+1, idx, material, detail, rgba, grams)
            return {"id": idx, "material": material, "detail": detail,
                    "rgba": rgba, "nominal_g": grams, "uid": list(uid)}
        except Exception:
'''
    text = replace_once(text, old, new)
    text = replace_once(text, 'if (ch == FM175XX_CHANNEL_3\n',
                        'if (ch in (FM175XX_CHANNEL_2, FM175XX_CHANNEL_3, FM175XX_CHANNEL_4)\n')
    text = replace_once(text, '                                    self.__voxel_bambu_probe(ch, bytes(self.__picc_a.UID[:4]))\n',
                        '''                                    voxel_meta = self.__voxel_bambu_probe(ch, bytes(self.__picc_a.UID[:4]))
                                    if voxel_meta is not None:
                                        card_type = FM175XX_VOXEL_BAMBU_CARD_TYPE
                                        card_data = voxel_meta
                                        card_op_result = FM175XX_OK
                                        self.__card_info_read_flag &= ~(1 << ch) & 0xFFFFFFFF
''')
    compile(text, 'fm175xx_reader.py', 'exec')
    return text.encode('utf-8')

DETECT_METHODS = r'''
    def _voxel_bambu_filament_info(self, channel, meta):
        # Do not infer unknown or specialty profiles. Stock material names
        # retain their normal U1 generic per-material parameter fallbacks.
        # The tag's original subtype is preserved for explicit known aliases.
        profiles = {
            "PLA Basic": ("PLA", "Basic"),
            "PLA Lite": ("PLA", "Lite"),
            "PLA Matte": ("PLA", "Matte"),
            "PLA Silk": ("PLA", "Silk"),
            "PLA Silk+": ("PLA", "Silk"),
            "PLA Glow": ("PLA", "Glow"),
            "PLA Marble": ("PLA", "Marble"),
            "PLA Wood": ("PLA", "Wood"),
            "PLA-CF": ("PLA-CF", "Basic"),
            "PETG": ("PETG", "Basic"),
            "PETG Basic": ("PETG", "Basic"),
            "PETG HF": ("PETG", "HF"),
            "PETG Translucent": ("PETG", "Translucent"),
            "PETG-CF": ("PETG-CF", "Basic"),
            "ABS": ("ABS", "Basic"),
            "ABS Basic": ("ABS", "Basic"),
            "ASA": ("ASA", "Basic"),
            "ASA Basic": ("ASA", "Basic"),
        }
        try:
            # This installation uses the multiACE Head mode. If the mapping
            # changes, refuse to publish on any non-native head, including T1.
            ace = self.printer.lookup_object("ace", None)
            if (channel not in (1, 2, 3) or ace is None
                    or not ace.head_is_feeder(channel) or ace.head_is_manual(channel)):
                logging.info("BAMBU_RFID_INTEGRATION T%d skipped: not a stock feeder", channel+1)
                return None
            detail = meta["detail"].strip()
            material = meta["material"].strip().upper()
            if detail not in profiles:
                logging.info("BAMBU_RFID_INTEGRATION T%d unsupported profile: %s (%s)",
                             channel+1, detail, material)
                return None
            main, subtype = profiles[detail]
            if material != main:
                # Composite tags may put the base polymer in the short field.
                if not (main in ("PLA-CF", "PETG-CF") and material == main[:-3]):
                    logging.info("BAMBU_RFID_INTEGRATION T%d inconsistent material/profile", channel+1)
                    return None
            rgba = meta["rgba"]
            if not isinstance(rgba, str) or len(rgba) != 8:
                return None
            rgb = int(rgba[:6], 16)
            alpha = int(rgba[6:], 16)
            uid = meta["uid"]
            if len(uid) != 4:
                return None
            info = dict(filament_protocol.FILAMENT_INFO_STRUCT)
            info.update({
                "VENDOR": "BambuLab", "MANUFACTURER": "BambuLab",
                "MAIN_TYPE": main, "SUB_TYPE": subtype,
                "RGB_1": rgb, "ALPHA": alpha, "ARGB_COLOR": (alpha << 24) | rgb,
                "COLOR_NUMS": 1, "MULTI_MODE": 0,
                "CARD_UID": list(uid), "SKU": 0, "OFFICIAL": False,
                "VOXEL_BAMBU_RFID": True, "BAMBU_DETAIL": detail,
                "BAMBU_MATERIAL_ID": meta["id"],
                "BAMBU_NOMINAL_G": int(meta["nominal_g"]),
            })
            return info
        except Exception:
            logging.exception("BAMBU_RFID_INTEGRATION T%d metadata rejected", channel+1)
            return None

'''

def patch_detector(original):
    if digest(original) != KNOWN['filament_detect.py']:
        raise RuntimeError('Unexpected filament_detect.py hash.')
    text = original.decode('utf-8')
    anchor = '    def _fm175xx_card_info_deal_callback(self, channel, operation, result, card_type, card_data):'
    text = replace_once(text, anchor, DETECT_METHODS + anchor)
    old = '''        if (fm175xx_reader.FM175XX_CARD_INFO_READ == operation):
            if (fm175xx_reader.FM175XX_MIFARE_CARD_TYPE_M1 == card_type and  fm175xx_reader.FM175XX_OK == result):
'''
    new = '''        if (fm175xx_reader.FM175XX_CARD_INFO_READ == operation):
            if (fm175xx_reader.FM175XX_VOXEL_BAMBU_CARD_TYPE == card_type
                    and fm175xx_reader.FM175XX_OK == result):
                filament_info = self._voxel_bambu_filament_info(channel, card_data)
                if filament_info is None:
                    # No update to existing metadata for unknown/unsafe tags.
                    self._state[channel] = FILAMENT_DT_STATE_IDLE
                    return
            elif (fm175xx_reader.FM175XX_MIFARE_CARD_TYPE_M1 == card_type and  fm175xx_reader.FM175XX_OK == result):
'''
    text = replace_once(text, old, new)
    compile(text, 'filament_detect.py', 'exec')
    return text.encode('utf-8')

def patch_ptc(original):
    if digest(original) != KNOWN['print_task_config.py']:
        raise RuntimeError('Unexpected print_task_config.py hash.')
    text = original.decode('utf-8')
    old = '''        if is_clear == False and info['OFFICIAL'] == False and \\
                self.print_task_config['filament_vendor'][channel] != 'NONE':
            return
'''
    new = '''        voxel_bambu = (not is_clear and info.get("VOXEL_BAMBU_RFID") is True
                       and info.get("VENDOR") == "BambuLab" and info.get("OFFICIAL") is False)
        if voxel_bambu:
            # Called on the Klipper reactor: recheck mapping and print state
            # before updating the operator's current filament configuration.
            try:
                ace = self.printer.lookup_object("ace", None)
                print_stats = self.printer.lookup_object("print_stats", None)
                if (channel not in (1, 2, 3) or ace is None
                        or not ace.head_is_feeder(channel) or ace.head_is_manual(channel)
                        or print_stats is None or print_stats.state in ("printing", "paused")):
                    logging.info("BAMBU_RFID_INTEGRATION T%d skipped: non-native or active print", channel+1)
                    return
                cfg = self.print_task_config
                rgba = f"{info['RGB_1']:06X}{info['ALPHA']:02X}"
                if (cfg['filament_vendor'][channel] == info['VENDOR']
                        and cfg['filament_type'][channel] == info['MAIN_TYPE']
                        and cfg['filament_sub_type'][channel] == info['SUB_TYPE']
                        and cfg['filament_color_rgba'][channel] == rgba
                        and not cfg['filament_official'][channel]):
                    logging.info("BAMBU_RFID_INTEGRATION T%d already set: %s %s %s",
                                 channel+1, info['VENDOR'], info['MAIN_TYPE'], info['SUB_TYPE'])
                    return
            except Exception:
                logging.exception("BAMBU_RFID_INTEGRATION T%d mapping/state guard failed", channel+1)
                return
        if not voxel_bambu and is_clear == False and info['OFFICIAL'] == False and \\
                self.print_task_config['filament_vendor'][channel] != 'NONE':
            return
'''
    text = replace_once(text, old, new)
    old = '''            self.print_task_config = tmp_print_task_config
            if not self.printer.update_snapmaker_config_file(self.config_path,
                    self.print_task_config, DEFAULT_PRINT_TASK_CONFIG):
                logging.error("[print_task_config] save print_task_config failed\\r\\n")

            if info['OFFICIAL'] == True:
                logging.info(f"[print_task_config] rfid info: {info['VENDOR']} {info['MAIN_TYPE']} {info['SUB_TYPE']} {color_multi}")
'''
    new = '''            self.print_task_config = tmp_print_task_config
            voxel_saved = self.printer.update_snapmaker_config_file(self.config_path,
                    self.print_task_config, DEFAULT_PRINT_TASK_CONFIG)
            if not voxel_saved:
                logging.error("[print_task_config] save print_task_config failed\\r\\n")

            if info['OFFICIAL'] == True:
                logging.info(f"[print_task_config] rfid info: {info['VENDOR']} {info['MAIN_TYPE']} {info['SUB_TYPE']} {color_multi}")
            if voxel_bambu:
                logging.info("BAMBU_RFID_INTEGRATION T%d %s: %s %s %s RGBA=%s",
                             channel+1, "applied" if voxel_saved else "save failed",
                             info['VENDOR'], info['MAIN_TYPE'], info['SUB_TYPE'], filament_color_rgba)
'''
    text = replace_once(text, old, new)
    compile(text, 'print_task_config.py', 'exec')
    return text.encode('utf-8')

def stock_backup(name):
    return BACKUP if name == 'fm175xx_reader.py' else INTEGRATION_BACKUPS / name

def get_original(name, current):
    if digest(current) == KNOWN[name]:
        return current
    backup = stock_backup(name)
    if backup.is_symlink() or not backup.is_file():
        raise RuntimeError("Verified original backup missing: " + name)
    original = backup.read_bytes()
    if digest(original) != KNOWN[name]:
        raise RuntimeError("Original backup hash mismatch: " + name)
    return original

def verify_regular(path):
    if path.is_symlink() or not path.is_file():
        raise RuntimeError("Unexpected non-regular path: " + str(path))

def save_backup(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        verify_regular(path)
        if path.read_bytes() != data:
            raise RuntimeError('Existing backup differs: ' + str(path))
    else:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    if path.read_bytes() != data:
        raise RuntimeError('Backup verification failed: ' + str(path))

def atomic_replace(path, data):
    verify_regular(path)
    st = path.stat()
    fd, temp = tempfile.mkstemp(prefix='.voxel-rfid-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            os.fchown(f.fileno(), st.st_uid, st.st_gid)
            os.fchmod(f.fileno(), stat.S_IMODE(st.st_mode))
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def run(action):
    for name in ('filament_protocol.py', 'filament_parameters.py'):
        verify_regular(EXTRAS / name)
        if digest((EXTRAS / name).read_bytes()) != KNOWN[name]:
            raise RuntimeError('Unmodified dependency differs: ' + name)
    current, original, integrated, states = {}, {}, {}, {}
    patchers = dict(zip(TARGETS, (patch_reader, patch_detector, patch_ptc)))
    for name in TARGETS:
        path = EXTRAS / name
        verify_regular(path)
        current[name] = path.read_bytes()
        original[name] = get_original(name, current[name])
        integrated[name] = patchers[name](original[name])
        if current[name] == original[name]:
            state = 'ORIGINAL'
        elif current[name] == integrated[name]:
            state = 'INTEGRATED'
        elif name == 'fm175xx_reader.py' and digest(current[name]) == PROBE_HASH:
            state = 'PROBE'
        else:
            raise RuntimeError('Unrecognized version, no changes made: ' + name)
        states[name] = state
        print(name, state, flush=True)
    if action == 'check':
        print('CHECK OK; no changes made.')
        return
    if os.geteuid() != 0:
        raise RuntimeError('Run as root on the U1.')
    # Verify every original backup before touching any source file.
    for name in TARGETS:
        save_backup(stock_backup(name), original[name])
    if action == 'install':
        desired = integrated
    elif action == 'rollback':
        desired = original
    else:
        raise RuntimeError('Unknown action.')
    # All sources are known, compiled, and backed up. Recheck them together.
    for name in TARGETS:
        if (EXTRAS / name).read_bytes() != current[name]:
            raise RuntimeError('Source changed during preparation: ' + name)
    changed = []
    try:
        for name in TARGETS:
            if current[name] == desired[name]:
                continue
            atomic_replace(EXTRAS / name, desired[name])
            changed.append(name)
            if (EXTRAS / name).read_bytes() != desired[name]:
                raise RuntimeError('Write verification failed: ' + name)
    except Exception:
        for name in reversed(changed):
            atomic_replace(EXTRAS / name, current[name])
        raise
    print('INTEGRATION INSTALLED' if action == 'install' else 'ORIGINAL RFID MODULES RESTORED')
    print('Backups:', BACKUPS)
    print('Reboot ONLY when the printer is idle. No ACE configuration changed.')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=('check', 'install', 'rollback'))
    args = ap.parse_args()
    try:
        run(args.action)
    except Exception as exc:
        ap.exit(1, 'STOP: ' + str(exc) + '\n')
