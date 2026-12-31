local world = require('openmw.world')
local types = require('openmw.types')
local I = require('openmw.interfaces')
local util = require('openmw.util')
local cave = require('scripts.alfiq.cave')
local lines = require('scripts.alfiq.lines')
local v = util.vector3
-- Distance to the exterior door. A whole cell would include the ship.
local caveDoor = v(-6651, -66866, 391)
local draId, key = 'dra-vashai418', 'key_addamasartusslaves_01'
local boots, shirt = 'vashai418_fur_boots', 't_de_cm_shirt_08'
local tradehouse = "seyda neen, arrille's tradehouse"
local cake = 't_ingfood_cake_01'
local shipmaster, fare = 'tr_m0_domiah', 10
local crossing
local player, quest, salvation, shoes, money, inv, dra, globals
local state = {stray=0}
local timer, followTimer = 0, 0

local function tell(text)
    player:sendEvent('AlfiqText', text)
end

local function advance(stage, text)
    if quest.stage >= stage then return end
    quest:addJournalEntry(stage)
    if text then tell(text) end
    print('[Alfiq] Journal ' .. stage)
end

local cueTimeout = 0
local function say(id, speaker)
    -- Let OpenMW run Greeting 0 and its Choice scripts, including for
    -- unsolicited greetings. Never open two conversations in one frame.
    if globals.ak_greeting ~= 0 then return end
    globals.ak_greeting = assert(lines[id].cue)
    cueTimeout = 1
    player:sendEvent('AddUiMode', {mode='Dialogue', target=speaker})
end

local function khajiit(obj)
    if obj.type == types.Creature then
        return obj.recordId == "tr_m3_s'khara" or obj.recordId:find('alfiq', 1, true)
    end
    local race = types.NPC.record(obj).race:lower()
    return race == 'khajiit' or race:match('^t_els_')
end

local function place(id, cell, pos, count)
    local item = world.createObject(id, count or 1)
    item:teleport(cell, pos)
    return item
end

local function setup()
    globals.chargenstate = -1
    globals.pcrace = 6 -- Khajiit, for Ta'agra dialogue before the vanilla intro runs
    for _, obj in ipairs(world.getExteriorCell(-2, -9):getAll()) do
        local id = obj.recordId
        if id:match('^chargencollision') or id:match('^chargen .*guard') then
            obj.enabled = false
        elseif id == 'chargen boat' or id == 'chargen_plank' then
            obj.enabled = true
        end
    end
    player:teleport('', v(-8466.706055, -73350.507812, 187.561981), util.transform.rotateZ(math.rad(-55)))
    for _, id in ipairs({'moonstep', 'paw', 'latch', 'spark', 'ice', 'purr'}) do
        types.Actor.spells(player):add('ak_' .. id)
    end
    advance(10, "The Lost Alfiq  |  Seyda Neen\nExplore Seyda Neen.")
end

local function actorActive(obj)
    if not player or obj == player or (obj.type ~= types.NPC and obj.type ~= types.Creature) then return end
    if obj.recordId == draId then dra = obj end
    obj:sendEvent('AlfiqPeace', khajiit(obj) and true or false)
end

local function onPlayerAdded(p)
    local alfiq = types.NPC.record(p).race:lower() == 'ak_alfiq'
    -- Previous Alfiq saves already placed the Satchel during story setup.
    if not state.satchelPlaced then
        if not alfiq or types.Player.quests(p)['ak_overboard'].stage == 0 then
            place('ak_satchel', 'Addamasartus', v(-463, 3779, -481))
        end
        state.satchelPlaced = true
    end
    if not alfiq then
        p:sendEvent('AlfiqSatchelOnly')
        return
    end
    player = p
    globals = world.mwscript.getGlobalVariables(p)
    globals.ak_greeting = 0
    p:setScale(0.35) -- the save loader clamps scales under 0.5
    inv = types.Actor.inventory(p)
    quest = types.Player.quests(p)['ak_overboard']
    types.Player.addTopic(p, 'latest rumors')
    crossing = types.Player.quests(p)['ak_passage']
    salvation = types.Player.quests(p)['vashai418_salvation']
    shoes = types.Player.quests(p)['vashai418_shoes']
    money = types.Player.quests(p)['vashai418_money']
    if quest.stage == 0 then
        setup()
    elseif state.levelOneBalance ~= 2 then
        local magic = not state.levelOneBalance and not state.mageBalance
        local legacy = magic and not state.mageTraining
        if legacy then types.Actor.spells(p):add('ak_ice') end
        p:sendEvent('AlfiqTraining', {legacy=legacy, magic=magic, balanced=state.levelOneBalance})
    end
    state.levelOneBalance = 2
    dra = state.companion
    -- Saves already travelling to Old Ebonheart predate the tradehouse leg.
    if quest.stage == 35 then
        if shoes.stage == 0 then shoes.stage = 30 end
        if salvation.stage == 0 then salvation.stage = 10 end
    end
    for _, obj in ipairs(world.activeActors) do actorActive(obj) end
    p:sendEvent('AlfiqStart')
end

local function speakDra(obj)
    dra = obj
    if quest.stage < 22 then
        advance(20)
        say(inv:countOf(key) > 0 and 'key' or 'captive', obj)
    elseif quest.stage == 22 then say('others', obj)
    end
end

local function oldTown()
    return player.cell.isExterior and player.cell.name:lower():match('^old ebonheart')
end

local function atPort()
    return quest.stage == 35 and crossing.stage < 20 and salvation.stage < 30 and player.cell.isExterior
        and player.cell.name:lower() == 'ebonheart' and dra and dra:isValid()
        and not types.Actor.isDead(dra) and dra.cell.isExterior
        and (dra.position - player.position):length() < 700
        and world.mwscript.getGlobalVariables(player).vashai418followglobal == 1
end

local function offerPassage()
    state.offeredPassage = true
    say(crossing.stage == 10 and 'fareReady' or 'passage', dra)
end

local function pay(from, to)
    if from:countOf('gold_001') < fare then return false end
    local remaining = fare
    for _, coins in ipairs(from:findAll('gold_001')) do
        local n = math.min(remaining, coins.count)
        if n < coins.count then coins = coins:split(n) end
        coins:moveInto(to)
        remaining = remaining - n
        if remaining == 0 then return true end
    end
end

local function activate(obj, actor)
    if not player or actor ~= player or types.Actor.isDead(obj) then return end
    local id = obj.recordId
    if quest.stage == 22 and id ~= draId and cave.prisoner(obj) then
        if cave.free(obj) then say('ready', obj)
        elseif inv:countOf(key) == 0 then say('noKey', obj)
        else say(id == 'baadargo' and 'baadargo' or 'bound', obj) end
    elseif id == draId then
        -- Native Greeting 0 keeps the boots, emeralds and escort offer in one window.
        if quest.stage >= 30 and quest.stage <= 34 then
            dra, state.companion = obj, obj
            return
        end
        -- Leave his topics accessible in Ebonheart. Retry the fare via Domiah.
        if quest.stage >= 35 then return end
        speakDra(obj)
    elseif id == shipmaster and atPort() then
        if crossing.stage == 10 then
            state.shipmaster = obj
            say('board', obj)
        else offerPassage() end
    elseif id == 'agning' and types.Player.quests(player)['vashai418_cake'].stage == 10
        and types.Actor.inventory(obj):countOf(cake) > 0 then
        say(inv:countOf('gold_001') >= 2 and 'agning' or 'poor', obj)
    elseif khajiit(obj) then return -- normal dialogue, including The Prince of Rats
    elseif obj.type == types.NPC and types.NPC.record(obj).class:lower() == 'dreamers' then
        state.dreamer = (state.dreamer or 0) % 6 + 1
        say('dreamer' .. state.dreamer, obj)
    elseif obj.type == types.NPC then
        state.stray = state.stray % 6 + 1
        say('stray' .. state.stray, obj)
    end
    return false
end

local function board()
    globals.ak_board = 0
    local obj = state.shipmaster
    state.shipmaster = nil
    if crossing.stage ~= 10 or not atPort() or not obj or not obj:isValid()
        or obj.recordId ~= shipmaster or types.Actor.isDead(obj) then return end
    if not pay(types.Actor.inventory(dra), types.Actor.inventory(obj)) then return end
    crossing:addJournalEntry(20)
    -- Domiah's first TR travel destination, with room beside Miri for her escort.
    player:teleport('', v(60856, -144968, 418))
    dra:teleport('', v(60792, -144968, 418))
    tell("Dra'Vashai pays Domiah. You arrive at Old Ebonheart. Speak to him about the city.")
end

-- Only loose, owned, unscripted objects below five drakes qualify. Handle
-- these before a bounty is created; never erase an unrelated crime.
local function pocket(obj, actor)
    if not player or actor ~= player or not (obj.owner.recordId or obj.owner.factionId) then return end
    local record = obj.type.record(obj)
    if record.mwscript or not record.value or record.value * obj.count >= 5 then return end
    state.treat = {roll=obj.recordId == 't_ingfood_sweetroll_01', seconds=45}
    obj.owner.recordId = nil
    obj.owner.factionId = nil
    obj:moveInto(inv)
    return false
end

local function guardNotice(dt)
    if not state.treat or globals.ak_greeting ~= 0 then return end
    state.treat.seconds = state.treat.seconds - dt
    if state.treat.seconds <= 0 then state.treat = nil; return end
    for _, obj in ipairs(world.activeActors) do
        if obj.type == types.NPC and obj.cell == player.cell and not types.Actor.isDead(obj)
            and (obj.position - player.position):length() < 420
            and types.NPC.record(obj).class:lower():find('guard', 1, true) then
            say(state.treat.roll and 'guardRoll' or 'guard', obj)
            state.treat = nil
            return
        end
    end
end

local function fetchBoots(dt)
    if not dra or not dra:isValid() or types.Actor.isDead(dra) or not cave.inside(dra) then return end
    local pack = types.Actor.inventory(dra)
    local pair = state.bootsId or boots
    if pack:countOf(pair) > 0 then
        dra:sendEvent('RemoveAIPackages', 'Travel')
        dra:sendEvent('AlfiqDress', {boots=pair})
        state.fetchTime = nil
        advance(31, "Dra'Vashai has his boots. Speak to him.")
        return
    end
    local item = inv:find(boots)
    if item then return end
    if not item then
        for _, obj in ipairs(dra.cell:getAll(types.Armor)) do
            if obj.recordId == boots and obj.enabled then item = obj; break end
        end
    end
    local dest = item and (item.cell and item.position or player.position) or v(-1549,3835,-592)
    local elapsed = state.fetchTime or 0
    state.fetchTime = elapsed + dt
    if elapsed == 0 or math.floor(elapsed/6) ~= math.floor(state.fetchTime/6) then
        dra:sendEvent('StartAIPackage', {type='Travel', destPosition=dest})
    end
    -- Allow a moment to search even if the fight ended beside the boots.
    if elapsed >= 4 and ((dra.position - dest):length() < 155 or elapsed >= 35) then
        -- A stashed or sold quest pair may still exist outside the cave.
        -- Use ordinary fur boots for recovery rather than cloning it.
        if not item then
            state.bootsId = 'fur_boots'
            if pack:countOf(state.bootsId) > 0 then return end
            item = world.createObject(state.bootsId)
        end
        item:moveInto(pack)
    end
end

local function atTradehouse()
    if not dra or not dra:isValid() or types.Actor.isDead(dra) or dra.cell ~= player.cell
        or player.cell.name:lower() ~= tradehouse then return false end
    if quest.stage == 32 then
        dra:sendEvent('StartAIPackage', {type='Wander', distance=0})
        if shoes.stage < 30 then shoes:addJournalEntry(30) end
        state.shopUntil = world.getGameTime() + 2*60*60
        advance(33, "Dra'Vashai is bargaining with Arrille. Return in two hours.")
    elseif quest.stage == 33 and world.getGameTime() >= state.shopUntil then
        local pack = types.Actor.inventory(dra)
        if pack:countOf(shirt) == 0 then
            world.createObject(shirt):moveInto(pack)
        else
            dra:sendEvent('AlfiqDress', {boots=state.bootsId or boots, shirt=shirt})
            -- No player loan: skip the native repayment and its 120-drake award.
            if money.stage == 0 then money.stage = 30 end
            state.shopUntil = nil
            advance(34, "Dra'Vashai is ready. Speak to him at Arrille's Tradehouse.")
        end
    end
    return true
end

local function escort(dt)
    -- If Miri flew instead, return the unused fare on arrival.
    if crossing.stage == 10 and (oldTown() or salvation.stage == 40)
        and dra and dra:isValid() and pay(types.Actor.inventory(dra), inv) then
        crossing:addJournalEntry(20)
        tell("Dra'Vashai returns the ten drakes you saved by flying.")
    end
    if quest.stage == 35 and salvation.stage == 40 then
        advance(40, "Dra'Vashai is safe. Speak to him again, then ask Prince Ji'Morashu-ri about S'Khar-ra.")
        return
    end
    if salvation.stage >= 100 or not dra or not dra:isValid() or types.Actor.isDead(dra) then return end
    followTimer = followTimer - dt
    if followTimer > 0 then return end
    followTimer = 1
    -- Respect the companion plugin's own wait / resume dialogue.
    if world.mwscript.getGlobalVariables(player).vashai418followglobal ~= 1 then return end
    if not state.offeredPassage and globals.ak_greeting == 0 and atPort() then offerPassage() end
    if (dra.cell ~= player.cell and not (dra.cell.isExterior and player.cell.isExterior))
        or (dra.position - player.position):length() > 1300 then
        dra:teleport(player.cell, player.position + v(0,0,12))
        return
    end
    local buffs = types.Actor.activeSpells(dra)
    if types.Actor.activeSpells(player):isSpellActive('ak_moonstep') and not buffs:isSpellActive('ak_moonstep') then
        buffs:add({id='ak_moonstep', effects={0}, caster=player})
    end
end

local function update(dt)
    if not player then return end
    -- Simulation pauses during dialogue. Recover if a target disappears
    -- before its greeting opens or the engine interrupts a conversation.
    if globals.ak_greeting ~= 0 then
        cueTimeout = cueTimeout - dt
        if cueTimeout <= 0 then globals.ak_greeting = 0 end
    end
    if globals.ak_board == 1 then board(); return end
    timer = timer + dt
    if timer < 0.25 then return end
    dt, timer = timer, 0
    guardNotice(dt)
    if quest.stage == 10 and player.cell.isExterior and (player.position - caveDoor):length() <= 2800 then
        advance(15, "You smell moon sugar coming from Addamasartus cave. Perhaps there is a Khajit there.")
    end
    if (quest.stage == 22 or quest.stage == 25) and cave.inside(player) then
        cave.update(player.cell, quest.stage, advance)
    elseif quest.stage == 30 and cave.inside(player) then fetchBoots(dt)
    elseif quest.stage == 32 then
        if not atTradehouse() then escort(dt) end
    elseif quest.stage == 33 then atTradehouse()
    elseif quest.stage == 35 then escort(dt) end
    if quest.stage == 40 and types.Player.quests(player)['tr_m3_oe_abductedambassador'].stage == 110 then
        advance(100, "S'Khar-ra is safe. Tonight, two Alfiq curl up by the fire.\nThis is the end of the demo until Elsweyr is added.")
    end
end

for _, kind in ipairs({types.NPC, types.Creature}) do I.Activation.addHandlerForType(kind, activate) end
for _, kind in ipairs({types.Weapon, types.Armor, types.Clothing, types.Light, types.Lockpick, types.Probe}) do
    I.ItemUsage.addHandlerForType(kind, function(_, actor)
        if player and actor == player then return false end
    end)
end
for _, kind in ipairs({types.Ingredient, types.Miscellaneous, types.Potion, types.Book,
    types.Clothing, types.Armor, types.Weapon, types.Lockpick, types.Probe, types.Repair, types.Apparatus}) do
    I.Activation.addHandlerForType(kind, pocket)
end
return {
    engineHandlers = {
        onPlayerAdded=onPlayerAdded, onObjectActive=actorActive, onUpdate=update,
        onSave=function() return state end,
        onLoad=function(data) state=data or {stray=0} end,
    },
}
