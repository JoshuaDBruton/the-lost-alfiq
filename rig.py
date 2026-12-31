"""Bind the installed Tamriel_Data rig to OpenMW's NPC attachment conventions.

Build only in the launcher's temporary VFS. The source mod is read-only and
the local mesh and animation data are not part of the distributable plugin.
"""
from pathlib import Path
from struct import pack, pack_into, unpack_from
import re
import sys


def bind_skin(src):
    # The 4.0.0.2 NIF starts with a NiNode with two children: Root Bone
    # and the skinned geometry. Keep every original object index stable.
    if not (src.startswith(b'NetImmerse File Format, Version 4.0.0.2\n')
            and src[48:67] == pack('<I', 6) + b'NiNode' + pack('<I', 5) + b'Bip01'
            and unpack_from('<II', src, 149) == (2, 1)
            and src.count(b'Tri Alfiq ') == 2 and src[-8:] == pack('<II', 1, 0)):
        raise ValueError("Unsupported Tamriel_Data Alfiq skeleton layout")
    count, = unpack_from('<I', src, 44)
    # The root must not inherit humanoid Bip01 motion. The NPC renderer
    # strips geometry and reattaches skin via a named slot + Tri prefix.
    # Provide a Head attachment above the feline skeleton, leaving all
    # animation targets intact. Compensate for Miri's 0.35 actor scale.
    header = src[:44] + pack('<I', count+1)
    root = src[48:153].replace(b'Bip01', b'MRoot')
    skeleton = src[157:-8].replace(b'Tri Alfiq ', b'Tri Head  ')
    head = pack('<I6sI4siiH', 6, b'NiNode', 4, b'Head', -1, -1, 12)
    head += pack('<16f', 0,0,0, 1,0,0, 0,1,0, 0,0,1, 2.65, 0,0,0)
    head += pack('<5I', 0,0,1,1,0)
    return header + root + pack('<I', count) + skeleton + head + src[-8:]


def retime_run(src, start, stop):
    # The cat's eight-second gallop hits OpenMW's 10x movement playback
    # limit. Shorten it to ~0.53 s per stride at that limit. Move the
    # preceding walk intact so its final pose still meets the run.
    def time(t):
        if t >= stop:
            return t
        return t + (stop - max(t, start)) * (1 - 1/1.5)

    data = bytearray(src)
    blocks = list(re.finditer(b'NiKeyframeData|NiTextKeyExtraData', src))
    if len(blocks) < 2 or blocks[-1].group() != b'NiTextKeyExtraData':
        raise ValueError("Unsupported Alfiq keyframe blocks")
    for block, following in zip(blocks, blocks[1:]):
        pos = block.end()
        for width in (20, 16, 8):  # time + quaternion, translation, scale
            count, = unpack_from('<I', src, pos)
            pos += 4
            if not count:
                continue
            if unpack_from('<I', src, pos)[0] != 1:
                raise ValueError("Expected linear Alfiq keyframes")
            pos += 4
            for key in range(pos, pos + count * width, width):
                t, = unpack_from('<f', src, key)
                if t >= stop:
                    break
                pack_into('<f', data, key, time(t))
            pos += count * width
        if pos != following.start() - 4:
            raise ValueError("Unsupported Alfiq keyframe layout")
    return data, time


def bind_actions(src):
    # Alias the cat's existing tracks rather than trying to move feline
    # bones with humanoid keyframes when changing stance or direction.
    marker = b'NiTextKeyExtraData'
    offset = src.index(marker) + len(marker) + 8
    count, = unpack_from('<I', src, offset)
    pos = offset + 4
    output = []
    run = {}
    for _ in range(count):
        time, length = unpack_from('<fI', src, pos)
        pos += 8
        keys = src[pos:pos+length].decode('ascii').splitlines()
        pos += length
        aliases = []
        for key in keys:
            group, event = key.lower().split(': ', 1)
            if group in ('walkforward', 'runforward'):
                if group == 'runforward':
                    run[event] = time
                mode = group[:-7]
                for prefix in ('', 'swim', 'sneak'):
                    for direction in ('forward','back','left','right'):
                        for stance in ('', 'spell'):
                            alias = prefix + mode + direction + stance
                            if alias != group:
                                aliases.append(f'{alias}: {event}')
            elif group == 'idle':
                aliases.extend(f'{name}: {event}' for name in
                               ('idlespell','idlesneak','idleswim','idleswimspell','inventoryhandtohand'))
            elif group == 'attack2':
                release = 'release' if event == 'hit' else event
                aliases.extend(f'spellcast: {target} {release}' for target in ('self','touch','target'))
                if event == 'start':
                    output.append((time-.02, 'spellcast: equip start\r\nspellcast: unequip start'))
                    output.append((time-.01, 'spellcast: equip stop\r\nspellcast: unequip stop'))
        output.append((time, '\r\n'.join(keys + aliases)))
    if src[pos:] != pack('<II', 1, 0) or not any('spellcast: self release' in row for _,row in output):
        raise ValueError("Unsupported Tamriel_Data Alfiq animation layout")
    data, retime = retime_run(src, run['start'], run['stop'])
    return (data[:offset] + pack('<I', len(output)) +
            b''.join(pack('<fI', retime(t), len(row)) + row.encode('ascii') for t,row in output) + src[pos:])


def movement_settings(path):
    # Every feline stride travels forward in the source animation. Let
    # OpenMW use the input vector for physics, including reverse and strafe.
    text = path.read_text() if path.exists() else ''
    option = 'player movement ignores animation = true'
    key = r'(?im)^[ \t]*player movement ignores animation[ \t]*=.*$'
    group = r'(?im)^\[Game\][ \t]*$'
    if re.search(key, text):
        result = re.sub(key, option, text)
    elif re.search(group, text):
        result = re.sub(group, r'\g<0>\n' + option, text, count=1)
    else:
        result = text + '\n[Game]\n' + option + '\n'
    if text != result:
        path.write_text(result)


if __name__ == '__main__':
    import satchel
    cfg, target, settings = map(Path, sys.argv[1:])
    paths = [Path(line[5:].strip('"')) for line in cfg.read_text().splitlines() if line.startswith('data=')]
    relative = Path('meshes/epos/cr/xepos_r_alfiq_01.nif')
    source = next((p / relative for p in reversed(paths) if (p / relative).is_file()), None)
    if not source:
        sys.exit('Missing Tamriel_Data: ' + str(relative))
    folder = target / 'meshes/alfiq'
    folder.mkdir(parents=True, exist_ok=True)
    (folder/'miri.nif').symlink_to(source.with_name('epos_r_alfiq_01.nif'))
    (folder/'xmiri.nif').write_bytes(bind_skin(source.read_bytes()))
    (folder/'xmiri.kf').write_bytes(bind_actions(source.with_suffix('.kf').read_bytes()))
    robe = source.parents[2] / 'pc/c/pc_fcot_rg_robe02_m.nif'
    (folder/'satchel.nif').write_bytes(satchel.build(robe.read_bytes()))
    movement_settings(settings)
