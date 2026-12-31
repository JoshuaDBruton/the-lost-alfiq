local world = require('openmw.world')
local types = require('openmw.types')
local util = require('openmw.util')
local M = {}
local prisoners = {['dra-vashai418']=true, baadargo=true, okaw=true, banalz=true}
local captors = {['dra-vashai418_captor']=true, ['tanisie verethi']=true,
                 ['melar baram']=true, ['mulvisie othril']=true}

function M.inside(obj)
    return obj.cell and obj.cell.name:lower() == 'addamasartus'
end

function M.prisoner(obj)
    return prisoners[obj.recordId] and M.inside(obj)
end

function M.free(obj)
    local script = world.mwscript.getLocalScript(obj)
    return script and script.variables.slavestatus == 3
end

local function nearest(origin, actors)
    local best, distance
    for _, actor in ipairs(actors) do
        local d = (actor.position - origin.position):length()
        if not distance or d < distance then best, distance = actor, d end
    end
    return best
end

local function openCell(cell)
    for _, door in ipairs(cell:getAll(types.Door)) do
        if door.recordId == 'door_cavern_doors00'
            and (door.position - util.vector3(-93,549,476)):length() < 80 then
            if types.Lockable.isLocked(door) then types.Lockable.unlock(door) end
            if types.Door.isClosed(door) then types.Door.activateDoor(door, true) end
        end
    end
end

-- Rebuild the group from the cell and native slave scripts, including after a reload.
function M.update(cell, stage, advance)
    local allies, enemies, leader = {}, {}, nil
    for _, actor in ipairs(cell:getAll(types.NPC)) do
        local id = actor.recordId
        if (prisoners[id] or captors[id]) and actor.enabled and not types.Actor.isDead(actor) then
            if prisoners[id] then
                if not M.free(actor) then return end
                allies[#allies+1] = actor
                if id == 'dra-vashai418' then leader = actor end
            else
                local script = id == 'dra-vashai418_captor' and world.mwscript.getLocalScript(actor)
                if not script or script.variables.captorstatus == 0 then enemies[#enemies+1] = actor end
            end
        end
    end
    if not leader then return end
    if #enemies == 0 then
        for _, ally in ipairs(allies) do ally:sendEvent('AlfiqStandDown') end
        advance(30, "The cave is clear. Dra'Vashai is fetching his boots.")
        return
    end
    if stage < 25 then
        openCell(cell)
        advance(25, "The prisoners are free. They're taking on the guards!")
    end
    local target = nearest(leader, enemies)
    for _, ally in ipairs(allies) do
        ally:sendEvent('AlfiqFight', {target=target, prisoner=true})
    end
    target:sendEvent('AlfiqFight', {target=nearest(target, allies), allies=prisoners})
end

return M
