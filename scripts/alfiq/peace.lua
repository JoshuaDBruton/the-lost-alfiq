local self = require('openmw.self')
local types = require('openmw.types')
local I = require('openmw.interfaces')
local ai = types.Actor.stats.ai
local peaceful, provoked = false, false
local uprising, rallyTime

local function isPlayer(obj)
    return obj and types.Player.objectIsInstance(obj)
end

local function ignorePlayer(package)
    return (package.type ~= 'Combat' and package.type ~= 'Pursue') or not isPlayer(package.target)
end

local function calm(canTalk)
    if provoked then return end
    peaceful = true
    ai.fight(self).base = 0
    ai.alarm(self).base = 0
    if not canTalk then ai.hello(self).base = 0 end
    I.AI.filterPackages(ignorePlayer)
end

I.Combat.addOnHitHandler(function(hit)
    if uprising and self.cell.name:lower() == 'addamasartus' and hit.attacker and not isPlayer(hit.attacker) then
        if uprising.prisoner then
            -- Keep the freed group alive for the companion quest.
            if hit.damage then
                hit.damage.health = math.min(hit.damage.health or 0, 2)
                hit.damage.fatigue = 0
            end
        elseif hit.successful and hit.damage and uprising.allies[hit.attacker.recordId] then
            -- Unarmed prisoners normally deal fatigue alone.
            hit.damage.health = math.max(hit.damage.health or 0, 12)
        end
    end
    if not peaceful or not isPlayer(hit.attacker) then return end
    peaceful, provoked = false, true
    ai.fight(self).base = 100
    I.AI.startPackage({type = 'Combat', target = hit.attacker})
end)

local function fight(data)
    if not data.target:isValid() or self.cell ~= data.target.cell or types.Actor.isDead(data.target) then return end
    uprising = data
    rallyTime = 1
    if I.AI.getActiveTarget('Combat') ~= data.target then
        I.AI.startPackage({type='Combat', target=data.target, cancelOther=false})
    end
end

local function dress(data)
    if self.recordId ~= 'dra-vashai418' then return end
    local actor = types.Actor
    local worn = actor.getEquipment(self)
    worn[actor.EQUIPMENT_SLOT.Boots] = data.boots
    if data.shirt then
        worn[actor.EQUIPMENT_SLOT.Shirt] = data.shirt
        local speed = actor.stats.attributes.speed(self)
        speed.base = math.max(speed.base, 50)
    end
    actor.setEquipment(self, worn)
end

return {
    eventHandlers = { AlfiqPeace = calm, AlfiqFight = fight, AlfiqDress = dress,
        AlfiqStandDown = function() uprising=nil end },
    engineHandlers = {
        onUpdate = function(dt)
            if uprising then
                rallyTime = rallyTime - dt
                if rallyTime <= 0 or self.cell.name:lower() ~= 'addamasartus' then
                    uprising = nil
                elseif uprising.prisoner and not types.Actor.isDead(self) then
                    -- Spell damage bypasses onHit. A captive death also
                    -- closes the native companion quest, so rally in combat.
                    local health = types.Actor.stats.dynamic.health(self)
                    local floor = math.min(36, health.base + health.modifier)
                    if health.current < floor then health.current = floor end
                end
            end
            if not peaceful then return end
            local package = I.AI.getActivePackage()
            if package and not ignorePlayer(package) then I.AI.filterPackages(ignorePlayer) end
        end,
        onSave = function() return {peaceful, provoked} end,
        onLoad = function(data)
            if data then peaceful, provoked = data[1], data[2] end
        end,
    },
}
