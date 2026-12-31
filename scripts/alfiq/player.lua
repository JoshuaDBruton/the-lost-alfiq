local self = require('openmw.self')
local anim = require('openmw.animation')
local camera = require('openmw.camera')
local ui = require('openmw.ui')
local types = require('openmw.types')
local I = require('openmw.interfaces')
local active, satchelOnly, bag

-- The third-person skeleton can arrive after the inventory on load.
local attached = false
local function updateMesh(carrying)
    local visible = carrying and camera.getMode() ~= camera.MODE.FirstPerson
        and anim.hasBone(self, 'bone04')
    if attached == visible then return end
    if visible then
        anim.addVfx(self, 'meshes/alfiq/satchel.nif', {
            vfxId='ak_satchel', loop=true, boneName='bone04', useAmbientLight=false,
        })
    else
        anim.removeVfx(self, 'ak_satchel')
    end
    attached = visible
end

local function updateBag()
    local carrying = types.Actor.inventory(self):countOf('ak_satchel') > 0
    if satchelOnly then
        if carrying == bag then return end
        bag = carrying
        local spells = types.Actor.spells(self)
        if carrying and not spells['ak_satchel_feather'] then
            spells:add('ak_satchel_feather')
        elseif not carrying and spells['ak_satchel_feather'] then
            spells:remove('ak_satchel_feather')
        end
        return
    end
    updateMesh(carrying)
    if carrying == bag then return end
    if bag ~= nil and carrying then
        ui.showMessage("The satchel fits! You can now carry 20 instead of 10.")
    end
    bag=carrying
    types.Actor.stats.attributes.strength(self).base = bag and 4 or 2
end

-- One-time migration: replace the old preset, leaving trained skills alone.
local function training(data)
    local function adjust(stats, values)
        for id, pair in pairs(values) do
            local stat = stats[id](self)
            if stat.base == pair[1] or (data.legacy and stat.base < pair[2]) then
                stat.base = pair[2]
            end
        end
    end
    if data.magic then
        adjust(types.NPC.stats.skills, {destruction={90,34}, alteration={90,35}, illusion={85,30},
            conjuration={85,30}, mysticism={90,34}, restoration={85,33}})
        adjust(types.Actor.stats.attributes, {intelligence={100,60}, willpower={95,60}})
    end
    if not data.balanced then
        adjust(types.NPC.stats.skills, {athletics={70,40}, acrobatics={70,40},
            speechcraft={70,45}, handtohand={70,25}})
        adjust(types.Actor.stats.attributes, {agility={100,60}, personality={65,40}, luck={50,40}})
    end
    adjust(types.Actor.stats.attributes, {speed={data.balanced and 60 or 125,80}, endurance={40,30}})
    -- OpenMW recalculates fatigue from attributes, but not starting health.
    local health = types.Actor.stats.dynamic.health(self)
    local oldHealth = data.balanced and 21 or 45
    if health.base == oldHealth and health.current > 0 then
        health.current = math.max(1, health.current * 16 / oldHealth)
        health.base = 16
    end
end

local function start()
    active=true
    updateBag()
end

return {
    eventHandlers={
        AlfiqStart=start, AlfiqTraining=training,
        AlfiqSatchelOnly=function() satchelOnly=true end,
        AlfiqText=function(text) ui.showMessage(text,{showInDialogue=false}) end,
        UiModeChanged=function(data)
            if not active then return end
            if data.newMode == 'Travel' then
                I.UI.removeMode('Travel')
                ui.showMessage("No fare. Four paws and a little moonlight will have to do.")
            end
        end,
    },
    engineHandlers={
        onUpdate=function()
            if active or satchelOnly then updateBag() end
        end,
    },
}
