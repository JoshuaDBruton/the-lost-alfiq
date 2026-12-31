local self = require('openmw.self')
local anim = require('openmw.animation')
local async = require('openmw.async')
local camera = require('openmw.camera')
local core = require('openmw.core')
local I = require('openmw.interfaces')
local input = require('openmw.input')
local nearby = require('openmw.nearby')
local types = require('openmw.types')
local ui = require('openmw.ui')
local util = require('openmw.util')
local Actor, Player = types.Actor, types.Player
local enabled, magic, pending, scratching = false, false, false, false
local cooldown = 0

local function ready()
    return enabled and not core.isWorldPaused() and not I.UI.getMode()
        and Player.getControlSwitch(self, Player.CONTROL_SWITCH.Controls)
        and not Actor.isDead(self)
end

local function selectMode(spell)
    if not ready() or scratching then return end
    local switch = spell and Player.CONTROL_SWITCH.Magic or Player.CONTROL_SWITCH.Fighting
    if not Player.getControlSwitch(self, switch) then return end
    pending, magic = false, spell
    if spell and not Actor.getSelectedSpell(self) then
        Actor.setSelectedSpell(self, core.magic.spells.records.ak_moonstep)
    end
    -- Scratch is a feline clip, not a readied weapon. Keep the normal
    -- spell pipeline for targeting, costs, duration and magic effects.
    Actor.setStance(self, spell and Actor.STANCE.Spell or Actor.STANCE.Nothing)
    ui.showMessage(spell and 'Magic' or 'Claws')
end

input.registerTriggerHandler('ToggleWeapon', async:callback(function() selectMode(false) end))
input.registerTriggerHandler('ToggleSpell', async:callback(function() selectMode(true) end))
input.registerActionHandler('Use', async:callback(function(pressed)
    if pressed and ready() and cooldown <= 0 then pending=true end
end))

local function scratchHit()
    if not ready() or not scratching then return end
    scratching=false
    -- Choose the nearest actor in the paw arc, then check line of sight.
    -- Small creatures can stand below a fixed-height attack ray.
    local from = self.position + util.vector3(0,0,22)
    local forward = util.transform.rotateZ(self.rotation:getYaw()) * util.vector3(0,1,0)
    local target, point, distance = nil, nil, 90
    for _, actor in ipairs(nearby.actors) do
        local delta = actor.position - self.position
        local range = delta:length()
        if actor ~= self.object and range < distance and delta:dot(forward) > range*.68
            and math.abs(delta.z)<46 and not Actor.isDead(actor) then
            local to = actor.position + util.vector3(0,0,16)
            local ray = nearby.castRay(from,to,{ignore=self})
            if not ray.hit or ray.hitObject == actor then
                target,point,distance = actor,ray.hitPos or to,range
            end
        end
    end
    if target then
        target:sendEvent('Hit', {attacker=self.object, successful=true, strength=1,
            type=I.Combat.ATTACK_TYPES.Slash, sourceType=I.Combat.ATTACK_SOURCE_TYPES.Melee,
            damage={health=6}, hitPos=point})
    end
end

I.AnimationController.addTextKeyHandler('attack1', function(_, key)
    if key == 'hit' then scratchHit() end
end)

local function start()
    enabled=true
    I.Controls.overrideCombatControls(true)
    if not Actor.getSelectedSpell(self) then
        Actor.setSelectedSpell(self, core.magic.spells.records.ak_moonstep)
    end
    magic = Actor.getStance(self) == Actor.STANCE.Spell
    if not magic then Actor.setStance(self, Actor.STANCE.Nothing) end
    I.Camera.disableStandingPreview('Alfiq')
    I.Camera.disableThirdPersonOffsetControl('Alfiq')
    I.Camera.setBaseThirdPersonDistance(135)
    camera.setMode(camera.MODE.ThirdPerson)
end

local function frame(dt)
    if not enabled then return end
    self.controls.use=self.ATTACK_TYPE.NoAttack
    if not ready() then pending=false; return end
    if camera.getMode() == camera.MODE.ThirdPerson then
        camera.setFocalPreferredOffset(util.vector2(0,-11))
        camera.showCrosshair(true)
    end
    cooldown=math.max(0, cooldown-dt)
    if cooldown == 0 then scratching=false end
    if not pending then return end
    pending=false
    if magic then
        if Player.getControlSwitch(self, Player.CONTROL_SWITCH.Magic) then
            self.controls.use=self.ATTACK_TYPE.Any
        end
    elseif Player.getControlSwitch(self, Player.CONTROL_SWITCH.Fighting) then
        scratching=true
        cooldown=.57
        if camera.getMode() == camera.MODE.FirstPerson then
            scratchHit()
        else
            anim.playBlended(self, 'attack1', {priority=anim.PRIORITY.Weapon,
                blendMask=anim.BLEND_MASK.All, speed=1.85})
        end
    end
end

return {
    eventHandlers={AlfiqStart=start},
    engineHandlers={
        onFrame=frame,
        onUpdate=function()
            -- Also cover hotkeys and scripted equipment changes.
            if enabled and next(Actor.getEquipment(self)) then Actor.setEquipment(self,{}) end
        end,
    },
}
