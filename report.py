"""Render the offline QC sheet from the same text used by the game."""
import ast
import base64
import html
import json
from pathlib import Path
import re
import struct

root = Path(__file__).resolve().parent
satchel_view = base64.b64encode((root / "satchel-preview.jpg").read_bytes()).decode()
boots_view = base64.b64encode((root / "boots-preview.png").read_bytes()).decode()

# Read the built plugin so the inventory describes what the launcher loads.
records = {}
with (root / "Alfiq.esp").open("rb") as plugin:
    while header := plugin.read(16):
        kind, size = struct.unpack_from("<4sI", header)
        data = plugin.read(size)
        if kind == b"TES3":
            continue
        tag, length = struct.unpack_from("<4sI", data)
        if tag not in (b"NAME", b"INAM"):
            raise ValueError(f"Unexpected identifier for {kind!r}: {tag!r}")
        identifier = data[8:8+length].rstrip(b"\0").decode("cp1252")
        records.setdefault(kind.decode(), []).append(identifier)
inventory = ""
for kind, ids in records.items():
    names = ", ".join(f"<code>{html.escape(i)}</code>" for i in ids)
    if kind == "INFO":
        names = f"<details><summary>Journal and greeting entries · show IDs</summary>{names}</details>"
    inventory += f"<tr><td><code>{kind}</code></td><td>{len(ids)}</td><td>{names}</td></tr>"
text = (root / "scripts/alfiq/lines.lua").read_text()
lines = [(k, json.loads("[" + vals + "]")) for k, vals in
         re.findall(r"^\s*(\w+)\s*=\s*\{(.*)\},$", text, re.M)]
dialogue = ""
for key, (name, words, leave, *options) in lines:
    answers = " · ".join(html.escape(s) for s in [*options, leave])
    dialogue += (f'<tr><td><b>{html.escape(name)}</b><br><code>{key}</code></td>'
                 f'<td>{html.escape(words)}</td><td>{answers}</td></tr>')

stages = ""
for node in ast.parse((root / "build.py").read_text()).body:
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("entries", "crossing"):
        table = ast.literal_eval(node.value)
        stages += f"<h3>{table.pop(0)}</h3><dl>"
        for number, entry in table.items():
            stages += f"<dt>{number}</dt><dd>{html.escape(entry)}</dd>"
        stages += "</dl>"

page = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Lost Alfiq • Development report</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#faf5e9;color:#262034;font:17px/1.55 system-ui}
header{background:#182636;color:#fff1c7;border-bottom:5px solid #c96a36}
main,.wrap{width:min(1040px,92%);margin:auto;padding:30px 0}
h1,h2,h3{font-family:Georgia,serif;line-height:1.13}h1{font-size:clamp(32px,5vw,62px);margin:.35em 0}
h2{font-size:33px;margin:1.5em 0 .5em}h3{font-size:23px;color:#913e28}
nav{display:flex;flex-wrap:wrap;gap:20px;clear:both}nav a,header small{color:#ffc565}
small{letter-spacing:.12em;font-weight:bold}code{font: .87em monospace;overflow-wrap:anywhere;color:#075e5b}
section{background:#fffdf7;border-left:4px solid #19847b;padding:12px 22px;margin:15px 0}
th,td{padding:12px;border-bottom:1px solid #d5cbb7;text-align:left;vertical-align:top}
th{background:#182636;color:white}tr:nth-child(even){background:#f1e9d8}table{width:100%;border-collapse:collapse;font-size:16px}
dt{float:left;font-weight:bold;color:#075e5b}dd{margin:0 0 12px 55px}li{margin-bottom:12px}
label{display:block;padding:10px 0;border-bottom:1px solid #d5cbb7}input{accent-color:#146a64;width:17px;height:17px}
@media(max-width:650px){td{display:block;border:0}th{display:none}td:last-child{border-bottom:1px solid #bda88d}}
@media print{body{font-size:11pt}nav{display:none}tr,section,label{break-inside:avoid}h2,h3{break-after:avoid}}
</style>
<header><div class="wrap">
<small>OPENMW 0.51 • DEVELOPMENT REPORT</small><h1>The Lost Alfiq</h1>
<p>From the deck at Seyda Neen to two Alfiq by the fire in Old Ebonheart.</p>
<nav><a href="#changes">Changes</a><a href="#compat">Compatibility</a><a href="#ideas">Proposals</a>
<a href="#route">Walkthrough</a><a href="#lines">Dialogue</a><a href="#journal">Journal</a>
<a href="#build">Development</a><a href="#test">Quality control</a></nav></div></header>
<main>
<section><b>Start here:</b> Run <code>./launcher.sh</code>, then choose New.
Save through OpenMW as usual. To resume, use Load and select your Miri save. Use New in the Alfiq launcher
for a fresh run, rather than the standard character creation menu. The Report option opens this page.</section>
<p>The launcher reads your installed data paths but creates its own settings, cache, load order and save directory:
<code>profile/data/openmw/saves/</code>.
No additions to your usual OpenMW content list are required. Script fallback:
<code>./play.sh</code> (append <code>menu</code> for saves).</p>
<h2 id="changes">Current changes</h2>
<section><b>Compatibility rule:</b> Story, controls, dialogue, AI, travel restrictions and quest changes
require the player race <code>ak_alfiq</code>. The one shared feature is the Satchel in Addamasartus.
The ordinary OpenMW profile has not been opted into this mod. The separate launcher still starts as Miri.</section>
<p><code>Alfiq.esp</code> contains RECORDCOUNT records, excluding its header. It adds responses
to Greeting 0 without replacing the original lines. Only the launcher loads <code>start/TheLostAlfiqStart.esp</code>, which contains
one override: <code>NPC_ player</code>. Keep that file out of ordinary load orders. The existing
journal ID is unchanged. Saves made with a different plugin filename may not load correctly.</p>
<h3>Launcher and files</h3>
<ul>
<li><code>launcher.sh</code> offers New, Load and Report. The standard OpenMW launcher remains separate.</li>
<li><code>play.sh</code> reads data paths, fallback settings, archives and encoding from the usual
<code>openmw.cfg</code>. It writes a separate configuration under <code>profile/config/openmw/</code>
and uses <code>profile/data/</code> and <code>profile/cache/</code>. New skips the menu and opening
sequence and starts at Seyda Neen. Load opens the demo menu.</li>
<li><b>Load order:</b> Morrowind.esm → Tribunal.esm → Bloodmoon.esm → Patch for Purists.esm →
Tamriel_Data.esm → TR_Mainland.esm → TR_Dra-Vashai-V3.esp → Alfiq.esp → TheLostAlfiqStart.esp →
Tamriel_Data.omwscripts → tamrielrebuilt.omwscripts → Alfiq.omwscripts.
Only Morrowind.esm is a declared master of Alfiq.esp. The list above includes runtime dependencies.</li>
<li><code>rig.py</code> sets <code>[Game] player movement ignores animation = true</code> in the
demo settings. Each launch creates temporary <code>meshes/alfiq/</code> files: a link to the installed
Alfiq model, an adapted skeleton and animation file, and the fitted Satchel. The launcher removes
that temporary directory on exit. The installed source models and master files are read only.</li>
</ul>
<h3>Plugin inventory</h3>
<table><tr><th>Type</th><th>Count</th><th>Record IDs from Alfiq.esp</th></tr>RECORDROWS</table>
<h3>Shared exception: the Satchel</h3>
<p>With the shared plugin and scripts loaded, each save receives one Satchel in Addamasartus.
Other races get a passive 10-point Feather effect while carrying it. This reduces effective
encumbrance by up to 10 rather than changing Strength or the displayed limit. Dropping it removes
only <code>ak_satchel_feather</code>. Other characters keep their normal model, equipment and controls.</p>
<h3>Alfiq player and controls</h3>
<ul>
<li><b>Identity.</b> Miri is a fixed Mage with the Alfiq race and a single skinned body part.
The race uses the beast flag, 40 for each default attribute, and +5 bonuses to Athletics, Alteration,
Acrobatics, Speechcraft, Hand-to-hand, Destruction and Mysticism. It lists Eye of Night and Eye of Fear.
The launcher-only player record supplies the actual starting stats. The story checks race alone
and reapplies scale 0.35 on load.</li>
<li><b>Starting values.</b> Health 16, magicka 60, fatigue 152, zero gold. Strength 2,
Intelligence 60, Willpower 60, Agility 60, Speed 80, Endurance 30, Personality 40, Luck 40.
Athletics and Acrobatics are 40, Speechcraft 45 and Hand-to-hand 25. See <a href="#magic">magic</a>
for the six schools, spell effects, costs and older-save upgrade. All other base skills are 10.</li>
<li><b>Appearance and camera.</b> The four-legged player uses Tamriel_Data's
<code>epos_r_alfiq_01</code> model family. The adapter maps feline tracks to movement, turning,
swimming, sneaking, spell and inventory poses. Third person starts at distance 135 with offset
(0, −11) and crosshair on. Standing preview and standard shoulder offset control are disabled.
There is no custom top-right HUD widget. Conversations use the standard Morrowind dialogue window.
Temporary quest and gameplay notifications still appear during play.</li>
<li><b>Combat.</b> <code>paws.lua</code> overrides combat controls, listening to ToggleWeapon,
ToggleSpell and Use. Claws require no equipped item. A scratch selects the nearest living target
in the forward arc with line of sight, under 90 units away and under 46 units of vertical separation.
It sends a successful melee hit for 6 base health damage with a 0.57-second cooldown. Third person
uses the attack animation's hit cue; first person resolves immediately. Magic uses the selected spell
and defaults to Moonstep when none is selected.</li>
<li><b>Items and travel.</b> Use is blocked for weapons, armor, clothing, lights, lockpicks and probes.
Any equipment assigned by other means is cleared on update. The Travel window closes automatically.
The Satchel is a zero-weight, zero-value miscellaneous item with a seed-bag ground model and
the installed Dwemer satchel icon. Carrying it changes base Strength to 4; removal restores 2.
Capacity is therefore 20 or 10 at normal multipliers. A third-person attachment follows
<code>bone04</code>; it uses no equipment slot.</li>
</ul>
<h3>Alfiq world and save changes</h3>
<table><tr><th>Where</th><th>What happens at runtime</th></tr>
<tr><td>Seyda Neen</td><td>On first setup, <code>chargenstate = -1</code> skips the tutorial and
<code>pcrace = 6</code> enables Khajiit dialogue checks. In exterior (−2, −9), the script enables the
ship and plank and disables matching tutorial barriers and guards. Miri moves to (−8466.706055, −73350.507812, 187.561981)
and receives the six spells. Neither former guide is spawned.</td></tr>
<tr><td>Addamasartus</td><td>The one-time exterior scent check uses the door at (−6651, −66866, 391).
The two added coins have been removed from new starts. Existing saves can retain previously
spawned coins. Both copies of the key are original: one on the crates and one on Tanisie Verethi.
The script uses the existing
<code>key_addamasartusslaves_01</code>. Each unlock sets that captive's <code>slavestatus = 3</code>
and increments <code>freedslavescounter</code> once. The original scripts drop the bracers.
Previously freed captives count without another increment.</td></tr>
<tr><td>Prisoner uprising</td><td>Stage 22 waits for individual releases. Stage 25 starts the fight
only after all living captives are free. <code>cave.lua</code> checks the existing actors in
Addamasartus, opens the cell and sends combat orders against Sedos Nelaron, Tanisie Verethi,
Melar Baram and Mulvisie Othril. Dead or absent enemies and a surrendered captor are skipped.
Stage 30 starts the search for the boots once no captors remain. No other race starts this encounter.
Older saves already at stage 30 or later skip the uprising.</td></tr>
<tr><td>Fight rules</td><td>The group focuses on the nearest captor to Dra'Vashai. OpenMW handles
movement and attacks. During the encounter, successful prisoner hits against the current target do
at least 12 base health damage. NPC hits on the freed group are capped at 2 health damage and
no fatigue damage. A temporary health floor of 36 helps them survive spells. The protection ends
when the fight stops. Dra'Vashai's own quest can fail if another prisoner dies.</td></tr>
<tr><td>Looting</td><td>Dead actors use OpenMW's normal container interface. Dialogue no longer
hides inventory windows. Drag items directly into the
inventory grid. This requires no spell and does not enable humanoid equipment.</td></tr>
<tr><td>Boots</td><td>If Miri picked up the boots, Dra'Vashai waits for her to hand them over.
Otherwise he recovers them after at least four simulation seconds within 155 units, with a 35-second
pathfinding fallback. If the quest boots are missing, he uses ordinary fur boots instead of
duplicating the unique pair. He equips them at stage 31. Stages 30–34 use the native dialogue
window. Choosing “Give Dra'Vashai his boots” leads directly to his escort request. Choosing
“Not just yet” leaves the boots with him and allows the offer to be resumed later.</td></tr>
<tr><td>Arrille's</td><td>Acceptance starts Follow and sets <code>Vashai418_Shoes</code> to 20
without the native entry claiming Miri fetched the boots. Arrival records Shoes 30. Dra'Vashai
stays in the shop for two game hours. On return after the deadline, he equips
<code>T_De_Cm_Shirt_08</code> and gains a minimum base Speed of 50. The first emerald pays for
the shirt in dialogue; the script supplies the shirt directly. It sets unstarted
<code>Vashai418_Money</code> to 30 without a loan entry, 100-drake charge or 120-drake repayment.</td></tr>
<tr><td>Escort</td><td><code>TR_Dra-Vashai-V3.esp</code> supplies the companion, travel dialogue,
arrival greetings and reward. Accepting the onward journey starts Follow on <code>dra-vashai418</code>
and sets unstarted <code>Vashai418_Salvation</code> to 10. Existing stage 35 saves continue directly.
During Follow, the script checks once per second for
separation involving an interior or a distance over 1,300 units. It moves him to Miri if needed;
otherwise it shares Moonstep. Dra'Vashai's topics remain accessible in Ebonheart.</td></tr>
<tr><td>Passage</td><td>During stage 35, a nearby, following Dra'Vashai proposes a ship in
Ebonheart. Giving him ten drakes starts <code>ak_passage</code>. Confirming with Domiah
(<code>tr_m0_domiah</code>) transfers them to her and moves both travellers to her TR destination
(60856, −144968, 418). This scripted crossing bypasses the normal Travel menu. Going to Old
Ebonheart another way returns the unused fare.</td></tr>
<tr><td>A Cake for a Cat</td><td>The companion plugin supplies the quest, cake stock and handoff.
At <code>Vashai418_Cake</code> 10 Agning accepts two drakes by gesture for his actual
<code>T_IngFood_Cake_01</code>. Giving it to Dra'Vashai raises disposition by 17 and finishes
the quest at 20. Settlement can close an unfinished request at 30.</td></tr>
<tr><td>Mission</td><td>The main journal watches the existing
Prince of Rats stage 110 after the escort; the script does not set that quest's stage.</td></tr>
<tr><td>All active areas</td><td>Activation, AI, item ownership and guard reactions apply across the demo,
including locations outside the story. See <a href="#compat">compatibility</a>.</td></tr>
<tr><td>Saved state</td><td>The two custom journals, placed objects, actor changes, inventory and globals persist
in the demo save. Lua also saves reaction rotation, companion reference, Satchel placement and training flags,
boot search progress, shopping deadline, pending theft reaction and individual peace/provocation flags. The ending adds a journal entry and
message; it does not force a quit.</td></tr></table>
<h2 id="compat">Compatibility priorities</h2>
<p><b>Keep the separate profile for now.</b> Its content list is isolated, but loose assets from all
inherited data paths can still override one another. The demo has not been tested against a full
mod list. These are the main places to check before integrating it.</p>
<table><tr><th>Potential conflict</th><th>Current scope and recommended limit</th></tr>
<tr><td>Character creation and alternate starts</td><td>The launcher-only start plugin sets the player.
The shared scripts leave tutorial and race globals alone for non-Alfiq characters. A future integrated
build should use the chosen character and normal start.
Check race-specific mods that read the actual race rather than <code>pcrace</code>.</td></tr>
<tr><td>AI, crime and greetings</td><td><code>peace.lua</code> runs on NPCs and creatures. For Miri,
it sets base Fight and Alarm to 0, sets Hello to 0 for actors outside the language group, and filters
player-targeted Combat and Pursue. A player hit sets Fight to 100 and starts Combat. Original values
are not restored. This can change unrelated encounters. Prefer temporary, player-specific behavior
before using alongside AI or crime mods.</td></tr>
<tr><td>Dialogue and services</td><td><code>story.lua</code> intercepts living actor activation.
Khajiit, <code>t_els_*</code> races, Alfiq creatures and S'Khar-ra retain native dialogue except for
special branches. All custom conversations use native Greeting 0 entries. For the rescue,
ferry, Agning and reactions, Lua sets <code>ak_greeting</code> to select the opening line.
The red replies run MWScript, clearing the cue on exit. Domiah sets <code>ak_board</code>
so Lua can move both travellers after the conversation closes.
The boots and tradehouse responses filter Greeting 0 by his actor ID and the Alfiq journal stage.
Other plugins that insert higher-priority greetings can take precedence.
Agning responds to gestures while he has the requested cake; other NPCs outside the group get stray reactions.
Other creatures' activation is consumed. This can block quests, merchants and scripted interactions.
Test explicit exceptions before expanding the route.</td></tr>
<tr><td>Ownership and economy</td><td>Loose, owned, unscripted stacks worth less than five drakes
lose owner and faction and move directly into inventory. Covered types: ingredients, miscellaneous
items, potions, books, clothing, armor, weapons, lockpicks, probes, repair tools and apparatus.
The exception is global. Consider limiting it to story items.</td></tr>
<tr><td>Controls and progression</td><td>Camera and input overrides, forced unequipping, Strength
changes and the movement setting overlap with camera, equipment and leveling mods.
Strength is assigned on initialization and bag changes, not added as a bonus. Prefer reversible bonuses
and restore camera and control ownership when leaving Alfiq mode.</td></tr>
<tr><td>Locations, companions and assets</td><td>Fixed coordinates depend on the installed layouts.
Companion overhauls may also write slave state, move Dra'Vashai or replace Follow. The adapter expects
specific loose Tamriel_Data files and NIF/KF layouts. Recheck those after updates. Keep new IDs and
assets namespaced and avoid duplicating native quests or editing source masters.</td></tr></table>
<h2 id="ideas">Design proposals · not implemented</h2>
<section><b>Future character creation.</b> Offer Alfiq in the normal character creator, with a choice
of fur colour and a short list of specializations such as Destruction, Healer and Conjuration.
Preserve the normal start, dialogue and encounters
for other characters. For now the two launchers stay separate and the demo skips the opening.</section>
<h2 id="route">The complete route</h2>
<ol>
<li><b>Stowaway.</b> Miri is a kitten who fell asleep in a coil of rope. Start on the deck, with no gold.
Read the journal (J) and explore Seyda Neen. Townsfolk see a stray; reply with <i>Purr...</i></li>
<li><b>Find Addamasartus.</b> Walk northeast toward the silt strider and look across the road.
Within 2,800 units of the entrance, Miri smells moon sugar. The clue appears once and adds a journal entry.
Talk to Dra'Vashai in the cave. He mentions only the key. Use Whisker on the simple locks. Slip past the smugglers to the deep store of crates.
Look for the slave key and Satchel. Use Far Paw and activate each object.
Picking up the satchel doubles carrying capacity. It is optional.</li>
<li><b>Four prisoners.</b> Unlock Dra'Vashai's bracers. He asks you to free Baadargo, Okaw and Banalz.
Use the same key to enter their cell. Activate each prisoner and choose “Unlock the bracers.”
Baadargo speaks to Miri; the Argonians respond to the sight of the key.</li>
<li><b>Uprising.</b> Stay in the cave as the freed group confronts their captors. When the cave is
clear, let Dra'Vashai fetch his boots or speak to him to hand them over if you took them. You can loot
the smugglers while he searches.</li>
<li><b>Arrille's Tradehouse.</b> Once he has his boots, choose “Come. Miri knows the way.”
Lead him back to Seyda Neen. When both of you are inside and the journal updates, wait two
in-game hours or go exploring and return. He trades one hidden emerald for clothes.
Speak to him again and choose “We go together, then.”</li>
<li><b>Optional: A Cake for a Cat.</b> In Ebonheart on Vvardenfell, ask Dra'Vashai about
“latest rumors”. Visit Agning at the Six Fishes and choose “Nudge two drakes toward him.”
Ask Dra'Vashai about “buy a real cake” and choose “Yes, take it. It's for you.”</li>
<li><b>Cross the water.</b> If you passed on the initial offer, approach Domiah to retry. Give Dra'Vashai ten drakes
for both of you. Find Domiah at the boats and let him pay her to sail to Old Ebonheart.
Alternatively, cast Moonstep (R, then click) and cross together for free. Renew before it wears off.</li>
<li><b>Old Ebonheart.</b> Speak to him at the docks for the city guide. Go to <b>Ebon Tower, Elsweyr Mission</b>
and speak to him there to complete Salvation for Dra'Vashai and receive an emerald.
The companion plugin also accepts the Hostel of Stendarr's Mercy as a safe destination.</li>
<li><b>The Prince of Rats.</b> Speak to Dro'jorr if you need the S'Khar-ra topic, then ask Prince
Ji'Morashu-ri about his missing brother and offer to help. Captain Maurrisha at the Imperial Guard Command Post
can give directions. Ask S'varr at the docks or Anjzhirra at her Rare Goods shop about S'Khar-ra.
Return with the clue to Ji'Morashu-ri. Search <b>Old Ebonheart, Sewers: East</b>, speak to Urkhu and then
to S'Khar-ra. With 45 Speechcraft and the Khajiit dialogue flag, appeal to his pride.
The warm Mission and hunting argument requires 65 Speechcraft.
Offering moon sugar is another option. Finish the conversation so the prince agrees to return.</li>
<li><b>Homeward.</b> Return to Ji'Morashu-ri for the safe-return reward. The new story ends here.
Simply reporting the location is a different ending. Keep a separate save before negotiating in the sewers.
Elsweyr itself is not a playable destination in this demo.</li></ol>
<h3 id="magic">Magic and movement</h3>
<p>Start in third person. Use the normal view toggle (Tab by default) to change perspective.
<b>F</b> selects claws; left-click for a short scratch. <b>R</b> selects magic; left-click to
cast the selected spell. Pressing the same mode key again keeps that mode. Equipment is disabled.
Carry the <b>Satchel</b> to see it on Miri's left flank in third person. Drop it to remove it.</p>
<img style="max-width:100%;height:auto" alt="In-game side view of the Satchel on Miri" src="data:image/jpeg;base64,POUCHVIEW">
<p>Miri starts with 80 Speed, 60 Agility, 40 Athletics and 40 Acrobatics.
Health is half the sum of Strength and Endurance. Fatigue is the sum of Strength, Willpower,
Agility and Endurance, rising to 154 while carrying the Satchel.
The temporary rig compresses the gallop and its animation markers together by a factor of 1.5.
This gives the paws a faster cadence at OpenMW's playback cap without increasing ground speed.</p>
<p>Intelligence and Willpower start at 60, like a Breton Mage. Miri has 60 magicka and uses
vanilla recovery. Rest or use Restore Magicka potions; time alone does not refill the pool.
Alteration starts at 35, Destruction and Mysticism at 34,
Restoration at 33, Illusion and Conjuration at 30. All six spells use OpenMW's normal success roll.
With 40 Luck and no penalties, Moonstep's base chance is 2 × 35 + 60/5 + 40/10 − 12 = 74%.
Full fatigue raises that to about 93%. Rest before flying and renew early over water.</p>
<p>On the first load of a previous Alfiq save, the script replaces exact matches to the old
attribute and skill presets. Skills already trained past those presets are preserved.
The old 45- or 21-point health pool scales to 16 while retaining the fraction of health remaining.</p>
<table><tr><th>Spell</th><th>Cost</th><th>Effect</th></tr>
<tr><td>Moonstep</td><td>12</td><td>Levitate 55 for 25 seconds.</td></tr>
<tr><td>Far Paw</td><td>6</td><td>Telekinesis 35 feet for 30 seconds. Activate distant items normally.</td></tr>
<tr><td>Whisker</td><td>5</td><td>Open a level 15 or lower lock at range.</td></tr>
<tr><td>Spitting Ember</td><td>9</td><td>15 fire damage at range. The target may retaliate.</td></tr>
<tr><td>Spitting Ice</td><td>9</td><td>15 frost damage at range. Use against fire-resistant enemies.</td></tr>
<tr><td>Healing Purr</td><td>8</td><td>Restore 4 health per second for 4 seconds.</td></tr></table>
<h2 id="lines">Current dialogue by speaker</h2>
<img style="max-width:100%;height:auto" alt="Native dialogue: the boots handover leads straight to the tradehouse offer" src="data:image/png;base64,BOOTSVIEW">
<p>All original conversation lines and player replies, read from <code>scripts/alfiq/lines.lua</code>.
Rebuild with <code>python3 mods-custom/AlfiqDemo/build.py</code> after editing any conversation
lines. These are compiled into native INFO records with MWScript Choice commands for red replies.
NPCs of the Dreamers class have six greetings of their own, independent of the six ordinary stray reactions.
Agning responds to gestures. Existing Morrowind and Tamriel Rebuilt conversations remain in their plugins.</p>
<table><tr><th>Speaker / cue</th><th>Spoken text</th><th>Miri's replies</th></tr>DIALOGUE</table>
<h3>On-screen story messages</h3><ul>MESSAGES</ul>
<h2 id="journal">Journal text and checkpoints</h2>STAGES
<h3>The Prince of Rats • native quest</h3>
<p><code>TR_m3_OE_AbductedAmbassador</code>: 10 accepted · 33 captain (optional) · 35 witness · 38 sewer lead ·
40 found · 45 refuses · 50 captors dead · 60 agrees to return · 100 location only · 110 safe return ·
120 S'Khar-ra dead · 130 Ji'Morashu-ri dead. Only 110 after the escort completes <code>ak_overboard</code>.</p>
<h2 id="build">Development record</h2>
<ol>
<li>Checked the installed OpenMW version, scripting API, content list and game records. Identified the original
captives, Dra'Vashai's separate plugin, the prince's creature record and the two different Ebonhearts.</li>
<li>Created an isolated launcher using XDG paths and an explicit save directory. Loaded Morrowind, Tribunal,
Bloodmoon, Patch for Purists, Tamriel_Data, TR_Mainland and TR_Dra-Vashai-V3, their relevant Lua scripts
and the two Alfiq files. Installed a desktop entry and checked application discovery.</li>
<li>Built both plugins with <code>build.py</code>. Isolated Miri's starting stats in the launcher-only
plugin. Defined the guard, Satchel, spells and journals in the shared plugin.
Set the Ta'agra dialogue global for Alfiq quest branches.
Bypassed the prisoner tutorial, restored the ship and removed the tutorial barriers.</li>
<li>Replaced the first-person prototype with a dedicated Alfiq race. OpenMW strips visible geometry
from an NPC skeleton and attaches named body parts. At launch <code>rig.py</code> binds the installed
Tamriel_Data Alfiq skin to a matching attachment and aliases animation keys for the player.
The temporary files are discarded on exit. Miri is the actual player, not a follower or a second actor.
<code>satchel.py</code> takes the pouch from the installed Tamriel_Data robe
<code>pc_fcot_rg_robe02_m.nif</code> at launch and fits a sling around Miri. The player script attaches it
to the animated spine in third person while the Satchel is in inventory. Removed the portrait
and pickup animation from the HUD; the in-world Satchel and capacity notification remain.</li>
<li>Added <code>paws.lua</code> to select claws and magic, time a scratch to the attack clip,
block equipment and open in third person. Replaced the town guides with an exterior distance check
at the Addamasartus door. The ship is less than one full exterior cell away.</li>
<li>Separated direction from the animation's forward motion using the demo's
<code>player movement ignores animation</code> setting. Tuned Speed and Intelligence, kept Athletics
and Acrobatics at 70 and added a frost alternative to Spitting Ember.</li>
<li>Added activation handlers, native conversations, non-Khajiit reactions, and actor-local peace rules.
Unprovoked actors lose player-targeted combat and pursuit packages. A hit from Miri releases the target from
the rule. The demo also lowers alarm, so its crime behavior differs from vanilla.</li>
<li>Replaced automatic group release with individual unlocks and a joint uprising. The key now
opens one set of bracers at a time through the existing slave scripts. Used the installed Dra'Vashai actor, a follow
package, levitation and catch-up positioning. Replaced the duplicate bakery errand with the original
companion quest. The old guard record remains for earlier saves; no new guard or roll is placed.
The cheap-item exception handles loose owned, unscripted items worth under five drakes per stack, not
containers or pickpocketing. A guard within 420 units in the same cell in the next 45 seconds reacts.
It does not erase earlier bounties.</li>
<li>Read the native prince journal rather than replacing its dialogue. Tested in offscreen OpenMW with
temporary drivers outside the playable mod. Fixed dynamic magicka calculation, Speechcraft indexing,
save scale clamping and race recognition. Rebuilt this report from the live text.</li></ol>
<h2 id="test">Quality control</h2>
<section>RESULTS</section>
<p>Manual pass list. Check each item during a run; reload to reset the boxes.</p>
CHECKS
<p><small>END OF DEMO • UNTIL ELSWEYR</small></p></main></html>"""
checks = [
    "Super finds the launcher. New starts on deck; Load lists only Alfiq saves.",
    "Check third person, rotate the camera around Miri and inspect the inventory preview.",
    "Explore town. Check that the journal stays at 10 and a stranger offers the red Purr... reply.",
    "Approach the cave, leave, and return. Expect one scent clue. Check that the captive mentions only the key.",
    "Try F and click, then R and click. Check movement, spell selection and blocked equipment.",
    "Test S and diagonal movement with both claws and magic selected; cast Spitting Ice at a target.",
    "Confirm 10 → 20 → 10 capacity. Check the left-flank Satchel appears and disappears, with no top-right portrait.",
    "Find the loose key and Satchel without added coins. Try Far Paw and Whisker.",
    "Without the start plugin, verify another race keeps normal quests and controls. Check Feather with and without the Satchel.",
    "Free Dra'Vashai, then two others. Check that nobody fights yet. Revisit a freed prisoner and check the counter.",
    "Free the last captive. Check the four captors, reload during the uprising, then verify only Dra'Vashai follows.",
    "Try an already-cleared cave and an older stage 30 save. Verify the escort can start without repeating the fight.",
    "After a conversation, open a dead smuggler and drag one item into Miri's inventory without dropping it.",
    "Check early boots dialogue, recovery with the boots in Miri's inventory, and save/reload during shopping.",
    "Use Wait for two hours at Arrille's. Confirm the shirt, no loan journal or gold change, and the onward offer.",
    "Save and reload while travelling. Test wait/resume. Speak to Dra'Vashai in town and at the Mission for his native reward.",
    "Try insufficient gold, reload with the fare entrusted, cancel at Domiah, then sail. Repeat by flying for a refund.",
    "Check Dreamer greetings rotate independently of ordinary townsfolk. Ask about latest rumors in Ebonheart.",
    "Try Agning without coins, buy his cake, check stock and gold, then give it to Dra'Vashai before sailing.",
    "Compare cheap-item and sweetroll guard lines. Check that 5-drake items do not get the exception.",
    "On a separate save test an unprovoked creature, a spell hit, and a second nearby enemy.",
    "Complete the native sewer dialogue without combat. Compare reporting and returning the prince.",
]
messages = []
for name in ("story", "player"):
    src = (root / f"scripts/alfiq/{name}.lua").read_text()
    for message in re.findall(r'(?:advance\(\d+, |ui\.showMessage\()"([^"]+)"', src):
        messages.append("<li>" + html.escape(message.replace("\\n", " — ")) + "</li>")
results = """<b>Rescue checks:</b> In an accelerated OpenMW run, unlocking Dra'Vashai, Okaw and
Baadargo brought the freed counter to three. Activating Okaw again left it at three. Unlocking
Banalz started the uprising at four. All four prisoners survived, cleared the four captors
without player attacks and unlocked the escort. Reloading a mid-fight save restored stage 25
and the counter of four; the group cleared the cave again.
<p><b>Boots and tradehouse:</b> Early activation showed the boots response. Dra'Vashai walked to
the original pair and equipped it. Another run recovered it from Miri. Removing the original
pair produced ordinary fur boots and no duplicate quest boots. Separate saves reloaded during
retrieval and shopping both progressed through the Mission. Accelerated game time
advanced shopping to stage 34 with the shirt equipped and Speed 50. Accepting the escort
set Salvation to 10. Mission dialogue advanced it to 40 with one emerald and zero gold.
Setting the native prince quest to 110 triggered the demo ending.</p>
<p><b>Rescue dialogue:</b> Automated OpenMW clicks freed four prisoners individually. Speaking
to Okaw twice left the count at three until Banalz was freed, then the uprising began at 25.</p>
<p><b>Native dialogue:</b> In an isolated OpenMW run, automated mouse clicks selected the boots
handover and the Arrille's offer in one window. The inventory check showed zero pairs on Miri,
one equipped pair on Dra'Vashai, Shoes 20 and Follow active. After shopping, the native onward
reply started Salvation 10 and Follow at stage 35.</p>
<p><b>A Cake for a Cat:</b> In an isolated OpenMW run, clicking “latest rumors” started stage 10.
With no gold, Miri left Agning's cake in stock. With twelve drakes, she paid two for one cake.
A second conversation produced no duplicate. The native handoff consumed the cake and reached 20.
The remaining ten drakes paid for passage through Domiah to Old Ebonheart.</p>
<p><b>Native ferry:</b> OpenMW mouse tests covered the automatic fare offer,
Domiah's crossing, the city guide and the Mission greeting. Passage reached 20; Salvation reached 40.</p>
<p><b>Ebonheart crossing:</b> An isolated OpenMW run started the escort at stage 34 and moved
both actors to the docks. A Dreamer cycled through three distinct greetings. With no gold,
Miri received the short-fare response. From twelve drakes she kept two; Dra'Vashai held ten
through a cancelled boarding and Domiah's gold rose from 14 to 24 on confirmation.
Both landed at Old Ebonheart, Docks. Native guide dialogue reached Salvation 30
and the Mission awarded one emerald.</p>
<p><b>Corpse inventory:</b> Reproduced the hidden inventory after a conversation. After the fix,
OpenMW reported Inventory visible in Container mode and a screenshot showed Miri's inventory
beside Sedos Nelaron's belongings. Mouse dragging remains a manual check.</p>
<p><b>Level-one balance:</b> Isolated OpenMW checks confirmed 16 health, 60 magicka and
152 fatigue on a new start. A copy of an older save with the Satchel loaded with Strength 4
and 154 fatigue. Both showed Speed 80, Endurance 30, Agility 60 and Speechcraft 45.</p>
<p><b>Alfiq build checks:</b> OpenMW rendered the feline player in third person.
With the shared plugin and scripts alone, a Dark Elf retained Strength 30 and a limit of 150.
Encumbrance went 87 → 77 → 87 with Satchel pickup and removal. The story stayed at stage 0
on approaching and entering Addamasartus, with no Alfiq spell grant or added coins.
In an Alfiq run, Dra'Vashai's native Mission greeting advanced Salvation to 40 and granted
one emerald.
The pouch appeared on the left flank and disappeared on removal. A fresh game and a previous
stage 10 save both stayed at 10 in town, advanced to 15 once on approach, and reached 20
when speaking with Dra'Vashai. OpenMW discarded the removed guide from the older save.
A scratch took a rat from 23 health to 17 and triggered retaliation.
Moonstep activated. S moved Miri backward in both modes. A fresh start and a pre-upgrade
Alfiq save both showed the six raised magic skills and Spitting Ice in the spellbook.
The frost cast spent nine magicka and reached its release key. Impact damage still needs a target test.
OpenMW logs missing humanoid bones when applying its standard NPC animations to the feline skeleton.</p>
<p><b>Earlier story checks:</b> Miri spawned on deck with zero gold, capacity 10, Speechcraft 70,
and the original five spells. The satchel changed capacity to 20,
then back to 10 on removal. Four captives were released. A simulated hit provoked only its target.
Dra'Vashai shared Moonstep, persisted across a mid-escort save and reload and reached the Mission.
Injecting native stage 100 did not trigger the
ending; stage 110 did. No Lua errors appeared in the final run. OpenMW logged a cell preload cache warning.</p>
<p><b>Still manual:</b> These checks used scripted activations, responses and location changes, not a
continuous playthrough. Verify the walking route, visual placement, dialogue buttons, escort pathfinding
and the full native sewer conversation in game.</p>"""
for token, value in [("RECORDCOUNT", str(sum(map(len, records.values())))), ("RECORDROWS", inventory),
                     ("POUCHVIEW",satchel_view), ("BOOTSVIEW",boots_view), ("DIALOGUE",dialogue), ("MESSAGES","".join(messages)),
                     ("STAGES",stages), ("RESULTS",results),
                     ("CHECKS","".join(f'<label><input type="checkbox"> {s}</label>' for s in checks))]:
    page = page.replace(token,value)
(root / "alfiq_report.html").write_text(page)
