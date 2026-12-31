"""Build the small TES3 start and journal plugin. No third-party assets needed."""
from pathlib import Path
from struct import pack
import json
import re
import sys

root = Path(__file__).resolve().parent
master = Path(sys.argv[1]) if len(sys.argv) > 1 else root.parents[1] / "game/Data Files/Morrowind.esm"
records = []


def sub(tag, data):
    if isinstance(data, str):
        data = data.encode("cp1252") + b"\0"
    return pack("<4sI", tag.encode(), len(data)) + data


def record(tag, data):
    return pack("<4sIII", tag.encode(), len(data), 0, 0) + data


# A separate race prevents human body slots being applied to the feline rig.
records.append(record("RACE", sub("NAME", "ak_alfiq") + sub("FNAM", "Alfiq")
    + sub("RADT", pack("<30i4fI", 8,5,11,5,20,5,25,5,26,5,10,5,14,5,
                      *([40]*16), 1,1,1,1,2))
    + sub("NPCS", pack("32s", b"eye of night")) + sub("NPCS", pack("32s", b"eye of fear"))
    + sub("DESC", "A four-legged Khajiit from Elsweyr, small enough to sleep in a coil of rope.")))
records.append(record("BODY", sub("NAME", "ak_skin") + sub("MODL", "alfiq\\xmiri.nif")
    + sub("FNAM", "ak_alfiq") + sub("BYDT", bytes(4))))
skills = [10] * 27
skills[8], skills[20] = 40, 40  # athletics, acrobatics
skills[25], skills[26] = 45, 25  # speechcraft, hand-to-hand
skills[10:16] = [34, 35, 30, 30, 34, 33]  # destruction through restoration
strength, intelligence, willpower, agility, speed, endurance, personality, luck = 2, 60, 60, 60, 80, 30, 40, 40
health = (strength + endurance) // 2
fatigue = strength + willpower + agility + endurance
stats = pack("<h8B27Bx3H4BI", 1, strength, intelligence, willpower, agility, speed, endurance,
             personality, luck, *skills, health, intelligence, fatigue, 50, 0, 0, 0, 0)
town_stats = pack("<h8B27Bx3H4BI", 1, 45, 40, 40, 40, 40, 40, 40, 40,
                  *([25]*27), 45, 40, 165, 50, 0, 0, 0, 0)
# Only the isolated launcher loads this override. Keep the shared ESP additive.
start_player = record("NPC_", sub("NAME", "player") + sub("MODL", "alfiq\\miri.nif")
    + sub("FNAM", "Miri") + sub("RNAM", "ak_alfiq") + sub("CNAM", "Mage")
    + sub("ANAM", "") + sub("BNAM", "ak_skin")
    + sub("KNAM", "") + sub("NPDT", stats)
    + sub("FLAG", pack("<I", 8)))

# Reversible Feather for other races: no writes to their Strength or other effects.
records.append(record("SPEL", sub("NAME", "ak_satchel_feather") + sub("FNAM", "Satchel")
    + sub("SPDT", pack("<III", 1, 0, 0))
    + sub("ENAM", pack("<Hbb5I", 8, -1, -1, 0, 0, 0, 10, 10))))

for ident, name, effect, target, duration, power, cost in [
    ("moonstep", "Moonstep - Levitate", 10, 0, 25, 55, 12),
    ("paw", "Far Paw - Telekinesis", 59, 0, 30, 35, 6),
    ("latch", "Whisker - Open", 13, 2, 0, 15, 5),
    ("spark", "Spitting Ember", 14, 2, 1, 15, 9),
    ("ice", "Spitting Ice", 16, 2, 1, 15, 9),
    ("purr", "Healing Purr", 75, 0, 4, 4, 8),
]:
    records.append(record("SPEL", sub("NAME", "ak_" + ident) + sub("FNAM", name)
        + sub("SPDT", pack("<III", 0, cost, 0))
        + sub("ENAM", pack("<Hbb5I", effect, -1, -1, target, 0, duration, power, power))))

# Older saves reference this guard. New games no longer place him.
records.append(record("NPC_", sub("NAME", "ak_watch") + sub("FNAM", "City Guard")
    + sub("RNAM", "Imperial") + sub("CNAM", "Guard") + sub("ANAM", "")
    + sub("BNAM", "b_n_imperial_m_head_01") + sub("KNAM", "b_n_imperial_m_hair_03")
    + sub("NPDT", town_stats) + sub("FLAG", pack("<I", 8))
    + b"".join(sub("NPCO", pack("<I32s", 1, item)) for item in
             (b"common_shirt_01", b"common_pants_01", b"imperial boots", b"imperial_greaves", b"steel_cuirass"))))

records.append(record("MISC", sub("NAME", "ak_satchel")
    + sub("MODL", "f\\Act_BM_seeds_01.NIF") + sub("FNAM", "Satchel")
    + sub("MCDT", pack("<fii", 0.0, 0, 0)) + sub("ITEX", "m\\misc_dwe_satchel00.dds")))

entries = {
    0: "The Lost Alfiq",
    10: "I fell asleep in a coil of rope on a boat. When I woke up, the sailors were calling out a name I'd never heard before. Seyda Neen. I'm a long way from Elsweyr, and I want to go home. I'll have a look around.",
    15: "I can smell moon sugar coming from Addamasartus cave. There must be a Khajit there",
    20: "Dra'Vashai says the key to the bracers is on the crates deep in the cave. I'll bring it back to him.",
    22: "Dra'Vashai is free. He asked me to unlock the bracers of Baadargo, Okaw and Banalz in the cell down the passage. They'll wait until everyone is free.",
    25: "The last lock clicked open. The freed prisoners have turned on their captors. I'll stay close until the cave is clear.",
    30: "The cave is clear. Dra'Vashai has gone to fetch his fur boots from the back of the cave. I'll speak to him when he finds them.",
    31: "Dra'Vashai has his boots back. I should ask him where he wants to go.",
    32: "Dra'Vashai asked me to take him to Arrille's Tradehouse in Seyda Neen. He has something hidden in his boots that will pay for fresh clothes.",
    33: "Dra'Vashai is trading an emerald for clothes at Arrille's Tradehouse. He asked me to come back in two hours.",
    34: "It's been two hours. I'll find Dra'Vashai at Arrille's Tradehouse and ask him about the way home.",
    35: "Dra'Vashai and I can walk to Ebonheart on Vvardenfell and look for a ship to Old Ebonheart on the mainland. Or Moonstep will carry us both across. I'll speak to him in town and again at the Elsweyr Mission in the Ebon Tower.",
    40: "Dra'Vashai is safe in Old Ebonheart. I'll speak to him again, then ask Prince Ji'Morashu-ri at the Elsweyr Mission about his brother, S'Khar-ra.",
    100: "S'Khar-ra is safe at the Mission. Tonight there are two Alfiq by the fire. He promises to save me a place on the next ship home to Elsweyr.",
}
def journal(name, entries, series):
    records.append(record("DIAL", sub("NAME", name) + sub("DATA", b"\4")))
    ids = [""] + [f"2939819476100{series}{n}" for n in entries] + [""]
    for i, (stage, text) in enumerate(entries.items(), 1):
        info = sub("INAM", ids[i]) + sub("PNAM", ids[i-1]) + sub("NNAM", ids[i+1])
        info += sub("DATA", pack("<IIbbbB", 4, stage, -1, -1, -1, 0))
        info += sub("NAME", text.encode("cp1252"))
        if stage in (0, max(entries)):
            info += sub("QSTN" if not stage else "QSTF", b"\1")
        records.append(record("INFO", info))

# Preserve existing journal INFO IDs independently of plugin record count.
journal("ak_overboard", entries, 12)
crossing = {
    0: "Passage to Old Ebonheart",
    10: "I gave Dra'Vashai ten drakes for passage. We'll walk to the boats at Ebonheart together. I'll find Domiah and let him do the talking.",
    20: "We've reached Old Ebonheart. I'll ask Dra'Vashai about the city before we visit the Mission.",
}
journal("ak_passage", crossing, 31)

def greetings():
    """Native red replies. In a greeting, Choice searches the same INFO list again."""
    source = (root / "scripts/alfiq/lines.lua").read_text()
    lines = {key: json.loads("[" + values + "]") for key, values in
             re.findall(r"^\s*(\w+)\s*=\s*\{(.*)\},$", source, re.M)}
    cues = {key: int(n) for key, n in re.findall(r'(\w+)\s*=\s*(\d+)', source.split("local cues = {")[1])}
    assert len(set(cues.values())) == len(cues) and all(k in lines for k in cues)
    for name in ("ak_greeting", "ak_board"):
        records.append(record("GLOB", sub("NAME", name) + sub("FNAM", b"s") + sub("FLTV", pack("<f", 0))))
    def ask(key, yes, later):
        _, _, leave, action = lines[key]
        return f'Choice "{action}" {yes} "{leave}" {later}'

    boots = "Vashai418_fur_boots"
    offer = ask("tradehouse", 3, 4)
    give = (f'Player->RemoveItem "{boots}" 1\r\nAddItem "{boots}" 1\r\n'
            f'Equip "{boots}"\r\nJournal "ak_overboard" 31\r\n' + offer)
    follow = 'AiFollow Player 0 0 0 0\r\nGoodbye'
    # (journal stage, line, extra conditions, result script). TES3 SCVR codes:
    # 4JX0 = journal equals, 1500 = Choice equals, 5IX3 = item count >=.
    # Answers precede the ordinary greetings, or the original question wins again.
    rows = [
        (30, "tradehouse", [("1500", 1), ("5IX3" + boots, 1)], give),
        (30, "waitHere", [("1500", 2)], "Goodbye"),
        (31, "toShop", [("1500", 3)], 'SetJournalIndex "Vashai418_Shoes" 20\r\nJournal "ak_overboard" 32\r\n' + follow),
        (31, "waitHere", [("1500", 4)], "Goodbye"),
        (34, "onward", [("1500", 5)], 'SetJournalIndex "Vashai418_Salvation" 10\r\nJournal "ak_overboard" 35\r\n' + follow),
        (34, "waitHere", [("1500", 6)], "Goodbye"),
        (30, "bootsFound", [("5IX3" + boots, 1)], ask("bootsFound", 1, 2)),
        (30, "fetching", [], "Goodbye"),
        (31, "tradehouse", [], offer),
        (32, "toShop", [], "Goodbye"),
        (33, "shopping", [], "Goodbye"),
        (34, "escort", [], ask("escort", 5, 6)),
    ]
    # A positive cue comes only from Alfiq activation. Keep it while the
    # player is choosing, then clear it before returning to world simulation.
    dra = "Dra-Vashai418"
    infos = [(dra, key, [("4JX0ak_overboard", stage), *tests], result)
             for stage, key, tests, result in rows]
    done = "Set ak_greeting to 0\r\nGoodbye"
    def greeting(key, actor=None, answers=()):
        cue = [("2sX0ak_greeting", cues[key])]
        for response, tests, script in answers:
            reply = lines[response][2]
            finish = done if reply == "Goodbye" else f'Choice "{reply}" 2'
            infos.append((actor, response, [*cue, ("1500", 1), *tests], script + finish))
        # A single red reply (including Purr...) ends the conversation.
        leave = lines[key][2]
        if leave == "Goodbye":
            result = done
        else:
            infos.append((actor, None, [*cue, ("1500", 2)], done))
            result = ask(key, 1, 2) if answers else f'Choice "{leave}" 2'
        infos.append((actor, key, cue, result))

    unlock = ('if ( slaveStatus != 3 )\r\nSet slaveStatus to 3\r\n'
              'Set FreedSlavesCounter to ( FreedSlavesCounter + 1 )\r\nendif\r\n')
    has_key = [("5IX3key_addamasartusslaves_01", 1)]
    greeting("captive", dra)
    greeting("key", dra, [("others", has_key, unlock + 'Journal "ak_overboard" 22\r\n')])
    greeting("others", dra)
    for actor in ("Baadargo", "Okaw", "Banalz"):
        greeting("baadargo" if actor == "Baadargo" else "bound", actor, [("freed", has_key, unlock)])
    greeting("ready")
    greeting("noKey")

    greeting("passage", dra, [
        ("fareReady", [("5IX3gold_001", 10)], 'Player->RemoveItem gold_001 10\r\nAddItem gold_001 10\r\nJournal "ak_passage" 10\r\n'),
        ("shortFare", [], ""),
    ])
    greeting("fareReady", dra)
    # Lua moves both actors after the dialogue closes, not mid-conversation.
    greeting("board", "TR_m0_Domiah", [("sailing", [("4JX0ak_passage", 10)], "Set ak_board to 1\r\n")])
    # The companion's "latest rumors" supplies Agning's cake and owns all stages.
    greeting("agning", "Agning", [
        ("sold", [("5IX3gold_001", 2), ("4JX0Vashai418_Cake", 10)],
         'Player->RemoveItem gold_001 2\r\nAddItem gold_001 2\r\n'
         'RemoveItem "T_IngFood_Cake_01" 1\r\nPlayer->AddItem "T_IngFood_Cake_01" 1\r\n')
    ])
    greeting("poor", "Agning")
    for key in cues:
        if key.startswith(("stray", "dreamer", "guard")):
            greeting(key)

    records.append(record("DIAL", sub("NAME", "Greeting 0") + sub("DATA", b"\2")))
    # Link our last response to Morrowind.esm's first Greeting 0 entry.
    ids = [""] + [f"29398194761990{i:02}" for i in range(len(infos))] + ["1224319899288117550"]
    for i, (actor, key, filters, result) in enumerate(infos, 1):
        info = sub("INAM", ids[i]) + sub("PNAM", ids[i-1]) + sub("NNAM", ids[i+1])
        info += sub("DATA", pack("<IIbbbB", 2, 0, -1, -1, -1, 0))
        if actor:
            info += sub("ONAM", actor)
        info += sub("NAME", lines[key][1].encode("cp1252") if key else b"")
        for index, (test, value) in enumerate(filters):
            info += sub("SCVR", f"{index}{test}".encode()) + sub("INTV", pack("<i", value))
        records.append(record("INFO", info + sub("BNAM", result.encode("cp1252"))))

greetings()

def write_plugin(path, contents, masters):
    header = sub("HEDR", pack("<fI32s256sI", 1.3, 0, b"The Lost Alfiq", b"The Lost Alfiq", len(contents)))
    for dependency in masters:
        header += sub("MAST", dependency.name) + sub("DATA", pack("<Q", dependency.stat().st_size))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(record("TES3", header) + b"".join(contents))


shared = root / "Alfiq.esp"
write_plugin(shared, records, [master])
write_plugin(root / "start/TheLostAlfiqStart.esp", [start_player], [master, shared])
