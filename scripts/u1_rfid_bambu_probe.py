#!/usr/bin/env python3
"""Read-only Bambu RFID probe for the backed-up U1 reader, T3 only.

Does not flash firmware, install packages, change MultiACE settings, alter
RFID tags, change print-task metadata, or restart the printer. The 'install'
action replaces only the verified fm175xx_reader.py and leaves a backup.
The printer must be idle; reboot separately to load or unload the probe.

Public protocol reference:
https://github.com/Bambu-Research-Group/RFID-Tag-Guide/blob/main/deriveKeys.py
https://github.com/Bambu-Research-Group/RFID-Tag-Guide/blob/main/BambuLabRfid.md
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

def patched(original):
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

def atomic_replace(path, data):
    st = path.stat()
    if not stat.S_ISREG(st.st_mode) or path.is_symlink():
        raise RuntimeError("Target is not a regular non-symlink file.")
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
    reader = EXTRAS / 'fm175xx_reader.py'
    if reader.is_symlink():
        raise RuntimeError("Reader is a symlink: no change made.")
    current = reader.read_bytes()
    for name, sha in KNOWN.items():
        if name != reader.name:
            if digest((EXTRAS / name).read_bytes()) != sha:
                raise RuntimeError("Other RFID module version differs: " + name)
    if digest(current) == KNOWN[reader.name]:
        original = current
        state = "ORIGINAL"
    else:
        if not BACKUP.is_file():
            raise RuntimeError("Reader differs and verified backup is missing.")
        original = BACKUP.read_bytes()
        if current != patched(original):
            raise RuntimeError("Reader differs from this exact probe; no change made.")
        state = "PROBE_INSTALLED"
    updated = patched(original)
    print("Reader state:", state, flush=True)
    print("Original sha256:", digest(original), flush=True)
    print("Probe sha256:", digest(updated), flush=True)
    if action == 'check':
        print("CHECK OK; no changes made.")
        return
    if os.geteuid() != 0:
        raise RuntimeError("Run as root on the U1.")
    if action == 'install':
        if state == "PROBE_INSTALLED":
            print("Already installed; no changes made.")
            return
        BACKUP.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if BACKUP.exists():
            if not BACKUP.is_file() or BACKUP.is_symlink() or BACKUP.read_bytes() != original:
                raise RuntimeError("Existing backup differs; no change made.")
        else:
            with BACKUP.open('xb') as f:
                f.write(original)
                f.flush()
                os.fsync(f.fileno())
            BACKUP.chmod(0o600)
        if BACKUP.read_bytes() != original or reader.read_bytes() != current:
            raise RuntimeError("Backup/source changed; no change made to reader.")
        atomic_replace(reader, updated)
        if reader.read_bytes() != updated:
            raise RuntimeError("Written file does not match expected probe.")
        print("PROBE INSTALLED. Reboot ONLY when printer is idle.")
        print("Backup:", BACKUP)
    elif action == 'rollback':
        if state == "ORIGINAL":
            print("Already original; no changes made.")
            return
        if reader.read_bytes() != current:
            raise RuntimeError("Reader changed; refusing rollback.")
        atomic_replace(reader, original)
        if digest(reader.read_bytes()) != KNOWN[reader.name]:
            raise RuntimeError("Restored file does not match original hash.")
        print("ORIGINAL RESTORED. Reboot ONLY when printer is idle.")

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=('check', 'install', 'rollback'))
    args = ap.parse_args()
    try:
        run(args.action)
    except Exception as exc:
        ap.exit(1, "STOP: " + str(exc) + "\n")
